import asyncio
import pytest
from app.dag_engine import CycleDetectedError, compute_execution_layers, execute_workflow_stream


def test_parallel_layer_grouping():
    nodes = [{"id": "a"}, {"id": "b"}, {"id": "c"}, {"id": "d"}]
    edges = [
        {"source": "a", "target": "b"},
        {"source": "a", "target": "c"},
        {"source": "b", "target": "d"},
        {"source": "c", "target": "d"},
    ]
    layers = compute_execution_layers(nodes, edges)
    assert layers == [["a"], ["b", "c"], ["d"]]


def test_cycle_detection():
    nodes = [{"id": "a"}, {"id": "b"}]
    edges = [{"source": "a", "target": "b"}, {"source": "b", "target": "a"}]
    with pytest.raises(CycleDetectedError):
        compute_execution_layers(nodes, edges)


def test_conditional_branch_skipping():
    nodes = [
        {"id": "t", "data": {"nodeType": "trigger"}},
        {"id": "c", "data": {"nodeType": "condition", "config": {"expression": "score >= 80"}}},
        {"id": "yes", "data": {"nodeType": "output"}},
        {"id": "no", "data": {"nodeType": "output"}},
    ]
    edges = [
        {"source": "t", "target": "c"},
        {"source": "c", "target": "yes", "label": "true"},
        {"source": "c", "target": "no", "label": "false"},
    ]

    async def collect():
        events = []
        async for e in execute_workflow_stream(nodes, edges, {"score": 92}):
            events.append(e)
        return events

    events = asyncio.run(collect())
    skipped = [e["nodeId"] for e in events if e["event"] == "node_skipped"]
    completed = [e["nodeId"] for e in events if e["event"] == "node_completed"]
    assert skipped == ["no"]
    assert "yes" in completed
