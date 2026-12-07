import asyncio
import random
import time
from collections import defaultdict, deque
from typing import Any, AsyncGenerator, Dict, List, Set, Tuple


class CycleDetectedError(ValueError):
    pass


def compute_execution_layers(
    nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]
) -> List[List[str]]:
    """Kahn's algorithm grouped into parallel execution layers."""
    node_ids: Set[str] = {str(n["id"]) for n in nodes}
    in_degree: Dict[str, int] = {nid: 0 for nid in node_ids}
    adj: Dict[str, List[str]] = defaultdict(list)

    for e in edges:
        src = str(e["source"])
        dst = str(e["target"])
        if src in node_ids and dst in node_ids:
            adj[src].append(dst)
            in_degree[dst] += 1

    queue = deque(sorted([nid for nid, deg in in_degree.items() if deg == 0]))
    layers: List[List[str]] = []
    visited = 0

    while queue:
        layer_size = len(queue)
        current_layer: List[str] = []
        for _ in range(layer_size):
            nid = queue.popleft()
            current_layer.append(nid)
            visited += 1
            for nxt in sorted(adj[nid]):
                in_degree[nxt] -= 1
                if in_degree[nxt] == 0:
                    queue.append(nxt)
        layers.append(current_layer)

    if visited != len(node_ids):
        raise CycleDetectedError("Workflow graph contains a cycle and is not a valid DAG.")

    return layers


def evaluate_condition(expr: str, context: Dict[str, Any]) -> bool:
    """Safe deterministic condition evaluator (no eval)."""
    cleaned = (expr or "").strip()
    if "score >= 80" in cleaned:
        return int(context.get("score", 0)) >= 80
    if "severity == high" in cleaned:
        return str(context.get("severity", "")).lower() in ("high", "critical")
    if "status == ok" in cleaned:
        return str(context.get("status", "ok")).lower() == "ok"
    return bool(context.get("score", 85) >= 75)


async def execute_workflow_stream(
    nodes: List[Dict[str, Any]],
    edges: List[Dict[str, Any]],
    input_payload: Dict[str, Any],
) -> AsyncGenerator[Dict[str, Any], None]:
    layers = compute_execution_layers(nodes, edges)
    node_map: Dict[str, Dict[str, Any]] = {str(n["id"]): n for n in nodes}
    incoming_edges: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for e in edges:
        incoming_edges[str(e["target"])].append(e)

    run_start = time.perf_counter()
    node_outputs: Dict[str, Dict[str, Any]] = {}
    branch_decisions: Dict[str, str] = {}
    skipped_nodes: Set[str] = set()
    total_tokens = 0

    yield {
        "event": "run_started",
        "layers": layers,
        "nodeCount": len(nodes),
    }

    for layer_idx, layer in enumerate(layers):
        runnable: List[str] = []
        for nid in layer:
            inc = incoming_edges.get(nid, [])
            if inc:
                all_blocked = True
                for e in inc:
                    src = str(e["source"])
                    if src in skipped_nodes:
                        continue
                    cond_label = str(e.get("label") or "").strip().lower()
                    if src in branch_decisions and cond_label in ("true", "false"):
                        if branch_decisions[src] == cond_label:
                            all_blocked = False
                    else:
                        all_blocked = False
                if all_blocked:
                    skipped_nodes.add(nid)
                    yield {
                        "event": "node_skipped",
                        "nodeId": nid,
                        "layer": layer_idx,
                        "reason": "Conditional branch not taken",
                    }
                    continue
            runnable.append(nid)

        if not runnable:
            continue

        for nid in runnable:
            yield {
                "event": "node_started",
                "nodeId": nid,
                "layer": layer_idx,
                "nodeType": node_map[nid].get("data", {}).get("nodeType", "transform"),
            }

        async def run_single(nid: str) -> Tuple[str, Dict[str, Any], float, int, List[str]]:
            t0 = time.perf_counter()
            node = node_map[nid]
            data = node.get("data", {})
            ntype = str(data.get("nodeType", "transform"))
            config = data.get("config", {}) or {}

            merged_ctx: Dict[str, Any] = dict(input_payload)
            for e in incoming_edges.get(nid, []):
                src = str(e["source"])
                if src in node_outputs:
                    merged_ctx.update(node_outputs[src])

            tokens_used = 0
            stream_chunks: List[str] = []
            output: Dict[str, Any] = {}

            if ntype == "trigger":
                await asyncio.sleep(random.uniform(0.11, 0.21))
                output = {
                    "trigger": data.get("label", "Webhook Trigger"),
                    "payload": input_payload,
                    "status": "ok",
                }
            elif ntype == "http_fetch":
                await asyncio.sleep(random.uniform(0.18, 0.34))
                endpoint = str(config.get("url", "https://api.internal/enrich"))
                output = {
                    "fetchedFrom": endpoint,
                    "companySize": input_payload.get("companySize", 140),
                    "region": input_payload.get("region", "EMEA"),
                    "enriched": True,
                    "status": "ok",
                }
            elif ntype == "transform":
                await asyncio.sleep(random.uniform(0.13, 0.25))
                raw_score = int(input_payload.get("intentScore", 88))
                output = {
                    "normalized": True,
                    "score": raw_score,
                    "severity": str(input_payload.get("severity", "high")),
                    "tags": ["enterprise" if raw_score >= 80 else "standard", "dag-processed"],
                }
            elif ntype == "ai_agent":
                prompt_text = str(config.get("prompt", "Analyze payload and classify priority")).strip()
                score_val = int(merged_ctx.get("score", input_payload.get("intentScore", 88)))
                severity_val = str(merged_ctx.get("severity", input_payload.get("severity", "high"))).lower()
                is_incident = "diagnose" in prompt_text.lower() or "rollback" in prompt_text.lower()

                if is_incident:
                    if severity_val in ("high", "critical"):
                        action = "Escalate immediately to On-Call Engineer (PagerDuty) and prepare automated rollback."
                    else:
                        action = "Severity is low; log non-urgent ticket in Jira OPS backlog for next sprint review."
                    summary_text = (
                        f"AI Root-Cause Analysis — Task: {prompt_text}. "
                        f"Observed severity={severity_val.upper()}, score={score_val}/100. "
                        f"Recommendation: {action}"
                    )
                else:
                    if score_val >= 80:
                        action = "High buying intent (>= 80). Route immediately to VIP Sales Fast-Track Queue with SLA < 15m."
                    else:
                        action = "Below fast-track threshold (< 80). Route to Automated Nurture Sequence."
                    summary_text = (
                        f"AI Intent Classification — Task: {prompt_text}. "
                        f"Evaluated score={score_val}/100 (severity={severity_val.upper()}). "
                        f"Recommendation: {action}"
                    )

                stream_chunks = summary_text.split(" ")
                tokens_used = len(stream_chunks) * 3 + len(prompt_text.split(" ")) * 2 + (score_val % 11)
                output = {
                    "aiSummary": summary_text,
                    "confidence": 0.96 if score_val >= 80 else 0.89,
                    "score": score_val,
                    "severity": severity_val,
                    "tokens": tokens_used,
                    "mode": "Built-in Streaming Engine",
                }
            elif ntype == "condition":
                await asyncio.sleep(random.uniform(0.09, 0.17))
                expr = str(config.get("expression", "score >= 80"))
                passed = evaluate_condition(expr, merged_ctx)
                branch_decisions[nid] = "true" if passed else "false"
                output = {
                    "expression": expr,
                    "result": passed,
                    "branchTaken": "true" if passed else "false",
                }
            else:
                await asyncio.sleep(random.uniform(0.12, 0.22))
                output = {
                    "delivered": True,
                    "destination": data.get("label", "Final Output"),
                    "summary": merged_ctx.get("aiSummary", "Pipeline completed cleanly."),
                }

            node_elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
            return nid, output, node_elapsed_ms, tokens_used, stream_chunks

        results = await asyncio.gather(*[run_single(nid) for nid in runnable])

        for nid, output, base_ms, tokens_used, chunks in results:
            stream_t0 = time.perf_counter()
            if chunks:
                for token in chunks:
                    await asyncio.sleep(random.uniform(0.022, 0.042))
                    yield {
                        "event": "node_token",
                        "nodeId": nid,
                        "token": token + " ",
                    }
                elapsed_ms = max(1, int((time.perf_counter() - stream_t0) * 1000)) + base_ms
            else:
                elapsed_ms = base_ms
            node_outputs[nid] = output
            total_tokens += tokens_used
            yield {
                "event": "node_completed",
                "nodeId": nid,
                "layer": layer_idx,
                "durationMs": elapsed_ms,
                "tokens": tokens_used,
                "output": output,
            }

    total_ms = max(1, int((time.perf_counter() - run_start) * 1000))
    yield {
        "event": "run_completed",
        "status": "COMPLETED",
        "durationMs": total_ms,
        "totalTokens": total_tokens,
        "completedNodes": len(node_outputs),
        "skippedNodes": len(skipped_nodes),
        "outputs": node_outputs,
    }
