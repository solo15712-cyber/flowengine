'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
  ReactFlow,
  ReactFlowProvider,
  Background,
  BackgroundVariant,
  addEdge,
  useNodesState,
  useEdgesState,
  useReactFlow,
  Handle,
  Position,
  Connection,
  Edge,
  Node,
  NodeProps,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import {
  Play,
  Save,
  Sparkles,
  GitBranch,
  Globe,
  Cpu,
  Send,
  Zap,
  Loader2,
  ExternalLink,
  History,
  Maximize2,
  Workflow,
} from 'lucide-react';

type ExecStatus = 'idle' | 'running' | 'completed' | 'skipped';

interface WorkflowNodeData extends Record<string, unknown> {
  label: string;
  nodeType: string;
  config?: Record<string, unknown>;
  status?: ExecStatus;
  durationMs?: number;
}

interface WorkflowDef {
  slug: string;
  name: string;
  description: string;
  graph: {
    nodes: Node<WorkflowNodeData>[];
    edges: Edge[];
  };
}

interface RunRecord {
  id: string;
  status: string;
  durationMs: number;
  totalTokens: number;
  outputs?: Record<string, Record<string, unknown>>;
  createdAt: string;
}

function WorkflowNode({ data }: NodeProps<Node<WorkflowNodeData>>) {
  const status: ExecStatus = data.status || 'idle';
  const ntype = data.nodeType || 'transform';

  const statusBorder =
    status === 'running'
      ? 'border-[#ff5a1f] shadow-[0_0_20px_rgba(255,90,31,0.3)]'
      : status === 'completed'
      ? 'border-emerald-500/80 shadow-[0_0_14px_rgba(16,185,129,0.18)]'
      : status === 'skipped'
      ? 'border-zinc-800 opacity-45'
      : 'border-[#2c303a] hover:border-zinc-500';

  const ledColor =
    status === 'running'
      ? 'bg-[#ff5a1f] animate-ping'
      : status === 'completed'
      ? 'bg-emerald-400'
      : status === 'skipped'
      ? 'bg-zinc-600'
      : 'bg-zinc-700';

  const icon =
    ntype === 'trigger' ? (
      <Zap className="h-3.5 w-3.5 text-amber-400" />
    ) : ntype === 'http_fetch' ? (
      <Globe className="h-3.5 w-3.5 text-sky-400" />
    ) : ntype === 'ai_agent' ? (
      <Sparkles className="h-3.5 w-3.5 text-[#ff5a1f]" />
    ) : ntype === 'condition' ? (
      <GitBranch className="h-3.5 w-3.5 text-amber-300" />
    ) : ntype === 'output' ? (
      <Send className="h-3.5 w-3.5 text-emerald-400" />
    ) : (
      <Cpu className="h-3.5 w-3.5 text-zinc-300" />
    );

  return (
    <div className={`w-52 overflow-hidden rounded-lg border bg-[#181a1f] transition-all ${statusBorder}`}>
      <Handle type="target" position={Position.Left} className="!h-2.5 !w-2.5 !rounded-sm !border-0 !bg-[#ff5a1f]" />
      <div className="flex items-center justify-between border-b border-[#262a33] bg-[#14161a] px-3 py-1.5">
        <div className="flex items-center gap-1.5">
          {icon}
          <span className="font-mono text-[10px] font-semibold uppercase tracking-widest text-zinc-400">
            {ntype}
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          {status === 'running' ? (
            <Loader2 className="h-3 w-3 animate-spin text-[#ff5a1f]" />
          ) : (
            <span className={`h-2 w-2 rounded-full ${ledColor}`} />
          )}
        </div>
      </div>
      <div className="px-3 py-2.5">
        <div className="text-xs font-semibold leading-snug text-zinc-100">{data.label}</div>
        <div className="mt-1.5 flex items-center justify-between font-mono text-[10px]">
          <span className="text-zinc-500">
            {status === 'completed' ? 'OK' : status === 'skipped' ? 'SKIPPED' : status === 'running' ? 'EXEC' : 'READY'}
          </span>
          {typeof data.durationMs === 'number' && status === 'completed' && (
            <span className="font-semibold text-emerald-400">{data.durationMs} ms</span>
          )}
        </div>
      </div>
      <Handle type="source" position={Position.Right} className="!h-2.5 !w-2.5 !rounded-sm !border-0 !bg-[#ff5a1f]" />
    </div>
  );
}

const nodeTypes = { workflowNode: WorkflowNode };

function styleEdges(rawEdges: Edge[]): Edge[] {
  return rawEdges.map((e) => ({
    ...e,
    style: { stroke: e.label === 'true' ? '#10b981' : e.label === 'false' ? '#f59e0b' : '#94a3b8', strokeWidth: 3 },
    labelStyle: { fill: '#ffffff', fontSize: 12, fontWeight: 700, fontFamily: 'ui-monospace, monospace' },
    labelBgStyle: { fill: '#181a1f', fillOpacity: 1, stroke: '#3f3f46', strokeWidth: 1 },
    labelBgPadding: [8, 4] as [number, number],
    labelBgBorderRadius: 6,
  }));
}

function AutoFitHelper({ triggerKey }: { triggerKey: string }) {
  const { fitView, zoomIn, zoomOut, getNodes, getEdges } = useReactFlow();
  useEffect(() => {
    const t = setTimeout(() => {
      void fitView({ padding: 0.12, duration: 200, minZoom: 0.2, maxZoom: 1.6 });
    }, 80);
    return () => clearTimeout(t);
  }, [triggerKey, fitView]);
  return null;
}

function FlowEngineInner() {
  const { fitView, zoomIn, zoomOut, getNodes, getEdges } = useReactFlow();
  const [workflows, setWorkflows] = useState<WorkflowDef[]>([]);
  const [selectedSlug, setSelectedSlug] = useState('lead-enrichment-ai');
  const [nodes, setNodes, onNodesChange] = useNodesState<Node<WorkflowNodeData>>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);

  const [intentScore, setIntentScore] = useState(91);
  const [severity, setSeverity] = useState<'high' | 'low'>('high');
  const [running, setRunning] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loadingRuns, setLoadingRuns] = useState(true);
  const [streamedAiText, setStreamedAiText] = useState('');
  const [traceLogs, setTraceLogs] = useState<string[]>([]);
  const [runHistory, setRunHistory] = useState<RunRecord[]>([]);
  const [selectedRun, setSelectedRun] = useState<RunRecord | null>(null);
  const [lastStats, setLastStats] = useState<{ durationMs: number; totalTokens: number } | null>(null);

  const loadRuns = useCallback(async (slug: string) => {
    setLoadingRuns(true);
    try {
      const res = await fetch(`/api/v1/workflows/${slug}/runs`, { cache: 'no-store' });
      if (res.ok) setRunHistory(await res.json());
    } finally {
      setLoadingRuns(false);
    }
  }, []);

  useEffect(() => {
    async function init() {
      const res = await fetch('/api/v1/workflows', { cache: 'no-store' });
      if (!res.ok) return;
      const list: WorkflowDef[] = await res.json();
      setWorkflows(list);
      const first = list.find((w) => w.slug === 'lead-enrichment-ai') || list[0];
      if (first) {
        setSelectedSlug(first.slug);
        setNodes(first.graph.nodes);
        setEdges(styleEdges(first.graph.edges));
        void loadRuns(first.slug);
      }
    }
    void init();
  }, [setNodes, setEdges, loadRuns]);

  function selectWorkflow(slug: string) {
    setSelectedSlug(slug);
    setSelectedRun(null);
    const wf = workflows.find((w) => w.slug === slug);
    if (wf) {
      setNodes(wf.graph.nodes);
      setEdges(styleEdges(wf.graph.edges));
      setTraceLogs([]);
      setStreamedAiText('');
      setLastStats(null);
      void loadRuns(slug);
    }
  }

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge({ ...params, animated: true }, eds)),
    [setEdges],
  );

  async function saveGraph() {
    const wf = workflows.find((w) => w.slug === selectedSlug);
    if (!wf) return;
    setSaving(true);
    try {
      const liveNodes = getNodes();
      const liveEdges = getEdges();
      const savedGraph = {
        nodes: liveNodes.map((n) => ({
          id: n.id,
          type: n.type || 'workflowNode',
          position: { x: Math.round(n.position.x), y: Math.round(n.position.y) },
          data: { label: n.data.label, nodeType: n.data.nodeType, config: n.data.config || {} },
        })),
        edges: liveEdges.map((e) => ({
          id: e.id,
          source: e.source,
          target: e.target,
          label: e.label,
          animated: e.animated,
        })),
      };
      const res = await fetch(`/api/v1/workflows/${selectedSlug}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: wf.name,
          description: wf.description,
          graph: savedGraph,
        }),
      });
      if (res.ok) {
        setWorkflows((prev) =>
          prev.map((item) => (item.slug === selectedSlug ? { ...item, graph: savedGraph as any } : item)),
        );
        setTraceLogs((prev) => [`[SAVED] Workflow "${wf.name}" persisted to PostgreSQL.`, ...prev]);
      }
    } finally {
      setSaving(false);
    }
  }

  async function runWorkflow() {
    setRunning(true);
    setSelectedRun(null);
    setStreamedAiText('');
    setLastStats(null);
    setTraceLogs([`[START] Launching parallel DAG execution (score=${intentScore}, severity=${severity})...`]);

    setNodes((nds) =>
      nds.map((n) => ({
        ...n,
        data: { ...n.data, status: 'idle', durationMs: undefined },
      })),
    );

    try {
      const cleanNodes = nodes.map((n) => ({
        ...n,
        data: { label: n.data.label, nodeType: n.data.nodeType, config: n.data.config || {} },
      }));

      const res = await fetch(`/api/v1/workflows/${selectedSlug}/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          graph: { nodes: cleanNodes, edges },
          inputPayload: { intentScore, severity, companySize: 220, region: 'Global' },
        }),
      });

      if (!res.body) throw new Error('No SSE stream body');
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split('\n\n');
        buffer = parts.pop() || '';

        for (const chunk of parts) {
          const line = chunk.trim();
          if (!line.startsWith('data:')) continue;
          const evt = JSON.parse(line.replace(/^data:\s*/, ''));

          if (evt.event === 'node_started') {
            setNodes((nds) =>
              nds.map((n) => (n.id === evt.nodeId ? { ...n, data: { ...n.data, status: 'running' } } : n)),
            );
            setTraceLogs((prev) => [...prev, `[LAYER ${evt.layer}] Running ${evt.nodeId} (${evt.nodeType})...`]);
          } else if (evt.event === 'node_token') {
            setStreamedAiText((t) => t + evt.token);
          } else if (evt.event === 'node_completed') {
            setNodes((nds) =>
              nds.map((n) =>
                n.id === evt.nodeId
                  ? { ...n, data: { ...n.data, status: 'completed', durationMs: evt.durationMs } }
                  : n,
              ),
            );
            setTraceLogs((prev) => [...prev, `[DONE] ${evt.nodeId} finished in ${evt.durationMs}ms`]);
          } else if (evt.event === 'node_skipped') {
            setNodes((nds) =>
              nds.map((n) => (n.id === evt.nodeId ? { ...n, data: { ...n.data, status: 'skipped' } } : n)),
            );
            setTraceLogs((prev) => [...prev, `[SKIP] ${evt.nodeId} — ${evt.reason}`]);
          } else if (evt.event === 'run_completed') {
            setLastStats({ durationMs: evt.durationMs, totalTokens: evt.totalTokens });
            setTraceLogs((prev) => [
              ...prev,
              `[COMPLETE] Run ${evt.runId} finished in ${evt.durationMs}ms (${evt.totalTokens} tokens).`,
            ]);
          }
        }
      }
      void loadRuns(selectedSlug);
    } catch (e: any) {
      setTraceLogs((prev) => [...prev, `[ERROR] ${e?.message || 'Execution failed'}`]);
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#111214] text-zinc-100 lg:h-screen">
      {/* Industrial Hardware Header */}
      <header className="flex flex-wrap items-center justify-between gap-2.5 border-b border-[#262a33] bg-[#16181d] px-4 py-2.5">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-md bg-[#ff5a1f] text-black">
              <Workflow className="h-4 w-4" />
            </span>
            <span className="text-sm font-bold tracking-tight text-white">FlowEngine</span>
            <span className="hidden rounded border border-zinc-700 bg-zinc-900 px-1.5 py-0.5 font-mono text-[10px] text-zinc-400 sm:inline">
              DAG v1.4
            </span>
          </div>
          <select
            value={selectedSlug}
            onChange={(e) => selectWorkflow(e.target.value)}
            className="max-w-[230px] truncate rounded-md border border-[#2c303a] bg-[#111214] px-2.5 py-1.5 text-xs font-medium text-zinc-200 focus:border-[#ff5a1f] focus:outline-none sm:max-w-xs"
          >
            {workflows.map((w) => (
              <option key={w.slug} value={w.slug}>
                {w.name}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 rounded-md border border-[#2c303a] bg-[#111214] px-2.5 py-1 font-mono text-xs">
            <span className="text-zinc-500">SCORE</span>
            <input
              type="number"
              value={intentScore}
              onChange={(e) => setIntentScore(Number(e.target.value))}
              className="w-11 bg-transparent font-bold text-[#ff5a1f] outline-none"
            />
            <span className="text-zinc-700">|</span>
            <span className="text-zinc-500">SEV</span>
            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value as 'high' | 'low')}
              className="bg-transparent font-bold text-amber-400 outline-none"
            >
              <option value="high" className="bg-[#181a1f]">high</option>
              <option value="low" className="bg-[#181a1f]">low</option>
            </select>
          </div>

          <div className="inline-flex items-center overflow-hidden rounded-md border border-[#2c303a] bg-[#181a1f]">
            <button
              onClick={() => void zoomOut({ duration: 150 })}
              className="px-2 py-1.5 font-mono text-xs font-bold text-zinc-300 hover:bg-zinc-800 hover:text-white"
              title="Zoom Out"
            >
              −
            </button>
            <button
              onClick={() => void fitView({ padding: 0.12, duration: 220, minZoom: 0.2, maxZoom: 1.6 })}
              className="inline-flex items-center gap-1 border-x border-[#2c303a] px-2.5 py-1.5 text-xs font-medium text-zinc-200 hover:bg-zinc-800 hover:text-white"
              title="Fit Graph"
            >
              <Maximize2 className="h-3.5 w-3.5" /> Fit Graph
            </button>
            <button
              onClick={() => void zoomIn({ duration: 150 })}
              className="px-2 py-1.5 font-mono text-xs font-bold text-zinc-300 hover:bg-zinc-800 hover:text-white"
              title="Zoom In"
            >
              +
            </button>
          </div>

          <button
            onClick={saveGraph}
            disabled={saving}
            className="inline-flex items-center gap-1.5 rounded-md border border-[#2c303a] bg-[#181a1f] px-3 py-1.5 text-xs font-medium text-zinc-200 hover:border-zinc-500"
          >
            <Save className="h-3.5 w-3.5" /> {saving ? 'Saving...' : 'Save DAG'}
          </button>

          <button
            onClick={runWorkflow}
            disabled={running}
            className="inline-flex items-center gap-1.5 rounded-md bg-[#ff5a1f] px-4 py-1.5 text-xs font-bold text-black transition hover:bg-[#ff703d] disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5 fill-current" /> {running ? 'Streaming...' : 'Run Workflow (Live SSE)'}
          </button>

          <a
            href="/api/docs"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 rounded-md border border-[#2c303a] bg-[#181a1f] px-2.5 py-1.5 text-xs text-zinc-300 hover:text-white"
          >
            API <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      </header>

      {/* Main Split: Compact-Height Canvas on Mobile/Tablet + Full Height on Desktop */}
      <div className="grid flex-1 grid-cols-1 overflow-hidden lg:grid-cols-12">
        <div className="relative h-[200px] sm:h-[240px] border-b border-[#262a33] lg:col-span-8 lg:h-full lg:border-b-0">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            nodeTypes={nodeTypes}
            minZoom={0.2}
            maxZoom={2.0}
            fitView
            fitViewOptions={{ padding: 0.12, minZoom: 0.2, maxZoom: 1.6 }}
            colorMode="dark"
            proOptions={{ hideAttribution: true }}
            defaultEdgeOptions={{ style: { stroke: "#71717a", strokeWidth: 2 }, labelStyle: { fill: "#f4f4f5", fontSize: 11, fontWeight: 700 }, labelBgStyle: { fill: "#181a1f", fillOpacity: 0.95 } }}
          >
            <AutoFitHelper triggerKey={`${selectedSlug}-${nodes.length}`} />
            <Background variant={BackgroundVariant.Lines} color="#1c1f26" gap={28} />
          </ReactFlow>
        </div>

        <aside className="flex flex-col overflow-y-auto bg-[#16181d] p-4 lg:col-span-4 lg:border-l lg:border-[#262a33]">
          <div className="flex items-center justify-between">
            <h2 className="font-mono text-[11px] font-semibold uppercase tracking-widest text-zinc-400">
              Live SSE Stream
            </h2>
            {lastStats && (
              <span className="whitespace-nowrap rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 font-mono text-[11px] font-semibold text-emerald-400">
                {lastStats.durationMs}ms · {lastStats.totalTokens} tok
              </span>
            )}
          </div>

          <div className="mt-3 rounded-lg border border-[#ff5a1f]/30 bg-[#111214] p-3">
            <div className="flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-[#ff5a1f]">
              <Sparkles className="h-3.5 w-3.5" /> AI Node Token Stream
            </div>
            <p className="mt-1.5 min-h-[52px] font-mono text-xs leading-relaxed text-zinc-200">
              {streamedAiText || 'Click "Run Workflow (Live SSE)" to stream parallel DAG layers and AI reasoning.'}
            </p>
          </div>

          <div className="mt-4">
            <div className="font-mono text-[10px] font-semibold uppercase tracking-widest text-zinc-500">
              Execution Trace
            </div>
            <div className="mt-1.5 max-h-44 space-y-1 overflow-y-auto rounded-lg border border-[#262a33] bg-[#111214] p-2.5 font-mono text-[11px] text-zinc-300">
              {traceLogs.length === 0 ? (
                <div className="text-zinc-500">Ready. Try changing SCORE &lt; 80 to see conditional branch skipping.</div>
              ) : (
                traceLogs.map((l, idx) => (
                  <div key={idx} className="leading-snug">{l}</div>
                ))
              )}
            </div>
          </div>

          <div className="mt-4 flex-1">
            <div className="flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase tracking-widest text-zinc-500">
              <History className="h-3.5 w-3.5" />
              {loadingRuns ? 'Loading Persisted Runs...' : `Persisted Run History (${runHistory.length})`}
            </div>
            <div className="mt-1.5 space-y-1.5">
              {loadingRuns ? (
                <div className="rounded-lg border border-[#262a33] bg-[#111214] p-3 font-mono text-xs text-zinc-500">
                  Fetching runs from PostgreSQL...
                </div>
              ) : runHistory.length === 0 ? (
                <div className="rounded-lg border border-[#262a33] bg-[#111214] p-3 font-mono text-xs text-zinc-500">
                  No runs recorded yet.
                </div>
              ) : (
                runHistory.map((r) => (
                  <button
                    key={r.id}
                    onClick={() => setSelectedRun(selectedRun?.id === r.id ? null : r)}
                    className={`flex w-full items-center justify-between rounded-md border px-2.5 py-2 font-mono text-[11px] transition ${
                      selectedRun?.id === r.id
                        ? 'border-[#ff5a1f] bg-[#ff5a1f]/10 text-white'
                        : 'border-[#262a33] bg-[#111214] hover:border-zinc-600'
                    }`}
                  >
                    <span className="text-zinc-200">{r.id}</span>
                    <span className="text-emerald-400">{r.durationMs}ms</span>
                    <span className="text-zinc-400">{r.totalTokens} tok</span>
                  </button>
                ))
              )}
            </div>

            {selectedRun && selectedRun.outputs && (
              <div className="mt-3 rounded-lg border border-[#ff5a1f]/40 bg-[#111214] p-2.5">
                <div className="mb-1 font-mono text-[10px] font-semibold uppercase text-[#ff5a1f]">
                  Persisted Output ({selectedRun.id})
                </div>
                <pre className="max-h-40 overflow-auto whitespace-pre-wrap break-words font-mono text-[10px] text-zinc-300">
                  {JSON.stringify(selectedRun.outputs, null, 2)}
                </pre>
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

export default function FlowEnginePage() {
  return (
    <ReactFlowProvider>
      <FlowEngineInner />
    </ReactFlowProvider>
  );
}
