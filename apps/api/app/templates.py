SEED_WORKFLOWS = [
    {
        "slug": "lead-enrichment-ai",
        "name": "AI Lead Scoring & Conditional Routing",
        "description": "Parallel enrichment + streaming AI scoring + conditional priority routing",
        "graph": {
            "nodes": [
                {
                    "id": "n1",
                    "type": "workflowNode",
                    "position": {"x": 40, "y": 160},
                    "data": {
                        "label": "Inbound Lead Webhook",
                        "nodeType": "trigger",
                        "config": {"method": "POST", "path": "/hooks/lead"},
                    },
                },
                {
                    "id": "n2",
                    "type": "workflowNode",
                    "position": {"x": 260, "y": 70},
                    "data": {
                        "label": "Company Enrichment API",
                        "nodeType": "http_fetch",
                        "config": {"url": "https://api.clearbit.demo/v2/enrich"},
                    },
                },
                {
                    "id": "n3",
                    "type": "workflowNode",
                    "position": {"x": 260, "y": 245},
                    "data": {
                        "label": "Normalize & Score JSON",
                        "nodeType": "transform",
                        "config": {"fields": "intentScore,companySize,region"},
                    },
                },
                {
                    "id": "n4",
                    "type": "workflowNode",
                    "position": {"x": 500, "y": 160},
                    "data": {
                        "label": "AI Intent Classifier (SSE)",
                        "nodeType": "ai_agent",
                        "config": {"prompt": "Score enterprise buying intent and summarize next step"},
                    },
                },
                {
                    "id": "n5",
                    "type": "workflowNode",
                    "position": {"x": 740, "y": 160},
                    "data": {
                        "label": "Router: score >= 80",
                        "nodeType": "condition",
                        "config": {"expression": "score >= 80"},
                    },
                },
                {
                    "id": "n6",
                    "type": "workflowNode",
                    "position": {"x": 560, "y": 180},
                    "data": {
                        "label": "VIP Sales Slack Alert",
                        "nodeType": "output",
                        "config": {"channel": "#vip-enterprise"},
                    },
                },
                {
                    "id": "n7",
                    "type": "workflowNode",
                    "position": {"x": 980, "y": 250},
                    "data": {
                        "label": "Nurture Email Sequence",
                        "nodeType": "output",
                        "config": {"campaign": "drip-v2"},
                    },
                },
            ],
            "edges": [
                {"id": "e1-2", "source": "n1", "target": "n2", "animated": True},
                {"id": "e1-3", "source": "n1", "target": "n3", "animated": True},
                {"id": "e2-4", "source": "n2", "target": "n4"},
                {"id": "e3-4", "source": "n3", "target": "n4"},
                {"id": "e4-5", "source": "n4", "target": "n5"},
                {"id": "e5-6", "source": "n5", "target": "n6", "label": "true"},
                {"id": "e5-7", "source": "n5", "target": "n7", "label": "false"},
            ],
        },
    },
    {
        "slug": "incident-triage-dag",
        "name": "DevOps Incident Triage & Root-Cause AI",
        "description": "Parses production alerts, synthesizes root cause via AI, and routes by severity",
        "graph": {
            "nodes": [
                {
                    "id": "i1",
                    "type": "workflowNode",
                    "position": {"x": 40, "y": 50},
                    "data": {
                        "label": "Prometheus Alert Trigger",
                        "nodeType": "trigger",
                        "config": {"source": "alertmanager"},
                    },
                },
                {
                    "id": "i2",
                    "type": "workflowNode",
                    "position": {"x": 300, "y": 50},
                    "data": {
                        "label": "Extract Stack & Metrics",
                        "nodeType": "transform",
                        "config": {"parser": "json-log-v2"},
                    },
                },
                {
                    "id": "i3",
                    "type": "workflowNode",
                    "position": {"x": 560, "y": 50},
                    "data": {
                        "label": "AI Root-Cause Analyst",
                        "nodeType": "ai_agent",
                        "config": {"prompt": "Diagnose latency spike and recommend rollback"},
                    },
                },
                {
                    "id": "i4",
                    "type": "workflowNode",
                    "position": {"x": 300, "y": 210},
                    "data": {
                        "label": "Check: severity == high",
                        "nodeType": "condition",
                        "config": {"expression": "severity == high"},
                    },
                },
                {
                    "id": "i5",
                    "type": "workflowNode",
                    "position": {"x": 560, "y": 180},
                    "data": {
                        "label": "Page On-Call Engineer",
                        "nodeType": "output",
                        "config": {"target": "pagerduty"},
                    },
                },
                {
                    "id": "i6",
                    "type": "workflowNode",
                    "position": {"x": 560, "y": 300},
                    "data": {
                        "label": "Log Ticket in Jira",
                        "nodeType": "output",
                        "config": {"project": "OPS"},
                    },
                },
            ],
            "edges": [
                {"id": "ei1-2", "source": "i1", "target": "i2", "animated": True},
                {"id": "ei2-3", "source": "i2", "target": "i3"},
                {"id": "ei3-4", "source": "i3", "target": "i4"},
                {"id": "ei4-5", "source": "i4", "target": "i5", "label": "true"},
                {"id": "ei4-6", "source": "i4", "target": "i6", "label": "false"},
            ],
        },
    },
]
