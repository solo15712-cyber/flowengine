# FlowEngine — Visual AI & Automation Workflow DAG Orchestrator

[![Live Demo](https://img.shields.io/badge/Live_Demo-flow.iranmatrixhub.online-10B981?style=for-the-badge)](https://flow.iranmatrixhub.online)
[![API Docs](https://img.shields.io/badge/API_Docs-Swagger_UI-2563EB?style=for-the-badge)](https://flow.iranmatrixhub.online/api/docs)

> **Live Demo:** [https://flow.iranmatrixhub.online](https://flow.iranmatrixhub.online) | **API Docs:** [https://flow.iranmatrixhub.online/api/docs](https://flow.iranmatrixhub.online/api/docs)

Lightweight, self-hosted visual workflow engine (inspired by n8n / LangFlow) built with **FastAPI (Python Async DAG Engine)**, **Next.js 15**, **React Flow**, **Server-Sent Events (SSE)**, and **PostgreSQL**.

## Core Engineering Highlights
- **True Topological DAG Scheduler:** Uses Kahn's algorithm for cycle detection and groups independent nodes into parallel execution layers (`asyncio.gather`).
- **Real-Time SSE Streaming:** Streams live node state transitions (`running`, `completed`, `skipped`), token-by-token AI output, and per-node latency directly to the React Flow canvas.
- **Conditional Branching:** Dynamically evaluates routing conditions and marks untaken downstream branches as `skipped`.
- **Zero-Cost Hybrid AI Node:** Works out of the box with a built-in deterministic streaming analyzer (zero API keys or paid quota needed), plus optional BYOK support.
- **PostgreSQL Persistence & Run History:** Stores editable workflows and full execution traces with per-node JSON payloads.

## Quick Start (Docker)
```bash
cp .env.example .env
docker compose up --build -d
```
- **Visual Studio UI:** `http://localhost:3022`
- **FastAPI OpenAPI Docs:** `http://localhost:4022/api/docs`
