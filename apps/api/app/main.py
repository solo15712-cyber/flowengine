import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.openapi.docs import get_swagger_ui_html
from pydantic import BaseModel
from sqlalchemy import text
from app.db import SessionLocal, WorkflowModel, WorkflowRunModel, init_db
from app.dag_engine import CycleDetectedError, compute_execution_layers, execute_workflow_stream
from app.templates import SEED_WORKFLOWS

app = FastAPI(
    title="FlowEngine DAG & AI Orchestrator API",
    version="1.0.0",
    docs_url=None,
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SaveWorkflowRequest(BaseModel):
    name: str
    description: Optional[str] = ""
    graph: Dict[str, Any]


class ExecuteWorkflowRequest(BaseModel):
    graph: Optional[Dict[str, Any]] = None
    inputPayload: Dict[str, Any] = {"intentScore": 91, "severity": "high", "lead": "Acme Corp"}


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.query(WorkflowModel).count() == 0:
            for wf in SEED_WORKFLOWS:
                db.add(
                    WorkflowModel(
                        slug=wf["slug"],
                        name=wf["name"],
                        description=wf["description"],
                        graph_json=json.dumps(wf["graph"]),
                    )
                )
            db.commit()
    finally:
        db.close()


@app.get("/api/health")
def health() -> Dict[str, Any]:
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
    finally:
        db.close()
    return {
        "status": "ok",
        "service": "flowengine-api",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/workflows")
def list_workflows() -> List[Dict[str, Any]]:
    db = SessionLocal()
    try:
        rows = db.query(WorkflowModel).order_by(WorkflowModel.slug.asc()).all()
        return [
            {
                "slug": r.slug,
                "name": r.name,
                "description": r.description,
                "graph": json.loads(r.graph_json),
                "updatedAt": r.updated_at.isoformat() if r.updated_at else None,
            }
            for r in rows
        ]
    finally:
        db.close()


@app.put("/api/v1/workflows/{slug}")
def save_workflow(slug: str, body: SaveWorkflowRequest) -> Dict[str, Any]:
    nodes = body.graph.get("nodes", [])
    edges = body.graph.get("edges", [])
    try:
        layers = compute_execution_layers(nodes, edges)
    except CycleDetectedError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    db = SessionLocal()
    try:
        row = db.query(WorkflowModel).filter(WorkflowModel.slug == slug).first()
        if row:
            row.name = body.name
            row.description = body.description or ""
            row.graph_json = json.dumps(body.graph)
            row.updated_at = datetime.now(timezone.utc)
        else:
            row = WorkflowModel(
                slug=slug,
                name=body.name,
                description=body.description or "",
                graph_json=json.dumps(body.graph),
            )
            db.add(row)
        db.commit()
        return {"ok": True, "slug": slug, "layers": layers}
    finally:
        db.close()


@app.get("/api/v1/workflows/{slug}/runs")
def list_runs(slug: str) -> List[Dict[str, Any]]:
    db = SessionLocal()
    try:
        rows = (
            db.query(WorkflowRunModel)
            .filter(WorkflowRunModel.workflow_slug == slug)
            .order_by(WorkflowRunModel.created_at.desc())
            .limit(15)
            .all()
        )
        return [
            {
                "id": r.id,
                "workflowSlug": r.workflow_slug,
                "status": r.status,
                "durationMs": r.duration_ms,
                "totalTokens": r.total_tokens,
                "outputs": json.loads(r.trace_json) if r.trace_json else {},
                "createdAt": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    finally:
        db.close()


@app.post("/api/v1/workflows/{slug}/execute")
async def execute_workflow_sse(slug: str, body: ExecuteWorkflowRequest) -> StreamingResponse:
    graph = body.graph
    if not graph:
        db = SessionLocal()
        try:
            row = db.query(WorkflowModel).filter(WorkflowModel.slug == slug).first()
            if not row:
                raise HTTPException(status_code=404, detail="Workflow not found")
            graph = json.loads(row.graph_json)
        finally:
            db.close()

    nodes = graph.get("nodes", [])
    edges = graph.get("edges", [])
    try:
        compute_execution_layers(nodes, edges)
    except CycleDetectedError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    run_id = f"run_{uuid.uuid4().hex[:10]}"

    async def event_generator():
        final_summary: Dict[str, Any] = {}
        async for evt in execute_workflow_stream(nodes, edges, body.inputPayload):
            evt["runId"] = run_id
            if evt.get("event") == "run_completed":
                final_summary = evt
            yield f"data: {json.dumps(evt)}\n\n"

        # Persist completed run to PostgreSQL
        db = SessionLocal()
        try:
            db.add(
                WorkflowRunModel(
                    id=run_id,
                    workflow_slug=slug,
                    status=str(final_summary.get("status", "COMPLETED")),
                    duration_ms=int(final_summary.get("durationMs", 0)),
                    total_tokens=int(final_summary.get("totalTokens", 0)),
                    trace_json=json.dumps(final_summary.get("outputs", {})),
                )
            )
            db.commit()
        finally:
            db.close()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/docs", include_in_schema=False)
def branded_swagger_ui() -> HTMLResponse:
    base = get_swagger_ui_html(
        openapi_url="/api/openapi.json",
        title="FlowEngine API — Industrial DAG Engine",
    )
    dark_css = '''<style>
      body, .swagger-ui { background: #111214 !important; color: #f4f4f5 !important; font-family: ui-monospace, monospace !important; }
      .swagger-ui .topbar { background: #16181d !important; border-bottom: 1px solid #262a33 !important; }
      .swagger-ui .topbar .download-url-wrapper, .swagger-ui .topbar-wrapper img { display: none !important; }
      .swagger-ui .info .title, .swagger-ui .opblock-tag, .swagger-ui .opblock-summary-path { color: #f4f4f5 !important; }
      .swagger-ui .opblock { background: #181a1f !important; border-color: #2c303a !important; }
      .swagger-ui .scheme-container { background: #16181d !important; box-shadow: none !important; }
      .swagger-ui .btn.execute { background: #ff5a1f !important; border-color: #ff5a1f !important; color: #000 !important; font-weight: 700 !important; }
    </style></head>'''
    html = base.body.decode("utf-8").replace("</head>", dark_css)
    return HTMLResponse(content=html)
