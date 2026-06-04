
import React, { useState, useCallback, useMemo } from 'react';
import ReactFlow, {
  Background, Controls, MiniMap, Handle, Position, MarkerType, Panel,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { LAYER_COLORS } from './architectureData';




const EC = {
  http:   '#396aff',
  async:  '#ffbb38',
  db:     '#16dbaa',
  blob:   '#22d3ee',
  ai:     '#fc68b3',
  deploy: '#8b5cf6',
};




const COL_W = 190;
const NODE_W = 148;
const CX = (COL_W - NODE_W) / 2;
const COL_GAP = 50;

function mkEdge(id, source, target, label, type = 'http', animated = false) {
  const color = EC[type];
  const dashed = type === 'async';
  return {
    id, source, target, label,
    type: 'default',
    sourceHandle: 'right',
    targetHandle: 'left',
    animated,
    style: { stroke: color, strokeWidth: 2, ...(dashed ? { strokeDasharray: '6,4' } : {}) },
    labelStyle: { fontSize: 9, fontWeight: 700, fill: color },
    labelBgStyle: { fill: '#111827', fillOpacity: 0.9, stroke: `${color}44`, strokeWidth: 1 },
    labelBgPadding: [6, 4], labelBgBorderRadius: 4,
    markerEnd: { type: MarkerType.ArrowClosed, width: 14, height: 14, color },
  };
}




function buildFlowData(reportData) {
  const services = reportData
    ? (reportData.service_decomposition ||
       reportData.report_data?.services ||
       reportData.report_data?.backend_plan?.services ||
       reportData.report_data?.modules ||
       reportData.services || [])
    : [];

  const infra = reportData
    ? (reportData.report_data?.infrastructure || reportData.infrastructure || {})
    : {};

  const nodes = [];
  const edges = [];
  let stepNum = 1;
  let curX = 0;

  function addColumn(id, label, layer, width = COL_W) {
    nodes.push({
      id, type: 'swimlane',
      position: { x: curX, y: 0 },
      data: { label, layer, width, height: 580 },
      style: { zIndex: -1, pointerEvents: 'none' },
    });
    const x = curX;
    curX += width + COL_GAP;
    return x;
  }

  function addFlowStep(id, relX, relY, parentNode, label, icon, layer, sublabel) {
    nodes.push({
      id, type: 'flowStep',
      extent: 'parent', parentNode,
      position: { x: relX, y: relY },
      data: { label, icon, layer, step: stepNum++, sublabel },
    });
  }


  addColumn('col-user', '👤  User & Client', 'user');
  addFlowStep('f-user', CX, 90, 'col-user', 'End User', '👤', 'user', 'Browser');


  addColumn('col-entry', '🚪  Edge & Gateway', 'entry');
  const gwLabel = infra.api_gateway || 'API Gateway';
  addFlowStep('f-gw', CX, 90, 'col-entry', gwLabel, '🚪', 'entry', 'Rate limit · CORS');
  addFlowStep('f-authval', CX, 250, 'col-entry', 'Auth Validate', '🔐', 'entry', 'JWT / OIDC');


  const visibleSvcs = services.slice(0, 8);
  const svcCols = Math.min(Math.max(visibleSvcs.length, 1), 3);
  const appColW = svcCols * (NODE_W + 30) + 10;
  addColumn('col-app', '⚙️  Application Services', 'application', appColW);

  const svcNodeIds = [];
  if (visibleSvcs.length === 0) {

    addFlowStep('f-svc-0', 20, 90, 'col-app', 'Core Service', '⚙️', 'application', 'Microservice');
    svcNodeIds.push('f-svc-0');
  } else {
    visibleSvcs.forEach((svc, i) => {
      const name = svc.service_name || svc.module_name || `Service ${i + 1}`;
      const id = `f-svc-${i}`;
      svcNodeIds.push(id);

      const col = i % svcCols;
      const row = Math.floor(i / svcCols);
      const startX = 20 + col * (NODE_W + 30);
      const startY = 80 + row * 180 + col * 20;

      addFlowStep(
        id, startX, startY, 'col-app', name, svcIcon(svc), 'application',
        svc.tech_stack?.framework || svc.tech_stack?.language || 'Microservice'
      );
    });
  }


  addColumn('col-integration', '📨  Async Integration', 'integration');
  const brokerLabel = infra.message_broker || 'Message Broker';
  addFlowStep('f-bus', CX, 190, 'col-integration', brokerLabel, '📨', 'integration', 'Async Queue');


  addColumn('col-data', '🗄️  Data & Storage', 'data');
  const dbTypes = new Set();
  services.forEach(s => { if (s.database?.type && s.database.type !== 'None') dbTypes.add(s.database.type); });
  if (dbTypes.size === 0) dbTypes.add('Database');

  const dbTypeArr = [...dbTypes].slice(0, 3);
  const dbNodeIds = dbTypeArr.map((dbType, i) => {
    const id = `f-db-${i}`;
    addFlowStep(id, CX, 70 + i * 160, 'col-data', dbType, '🗄️', 'data', 'Persist');
    return id;
  });

  const blobLabel = infra.blob_storage || infra.storage || 'Object Storage';
  addFlowStep('f-blob', CX, 70 + dbTypeArr.length * 160, 'col-data', blobLabel, '💾', 'data', 'Binary uploads');


  edges.push(mkEdge('ef-user-gw', 'f-user', 'f-gw', 'HTTPS', 'http', true));
  edges.push(mkEdge('ef-gw-authval', 'f-gw', 'f-authval', 'Validate', 'http'));

  svcNodeIds.forEach((id, i) => {
    const svc = visibleSvcs[i];
    const method = svc?.apis?.[0]?.method || 'HTTP';
    edges.push(mkEdge(`ef-gw-${id}`, 'f-gw', id, method, 'http', true));
  });

  svcNodeIds.forEach((id, i) => {
    const svc = visibleSvcs[i];
    if (svc?.communication?.async?.length > 0 || i % 2 === 0) {
      edges.push(mkEdge(`ef-${id}-bus`, id, 'f-bus', 'Queue Job', 'async', true));
      edges.push(mkEdge(`ef-bus-${id}`, 'f-bus', id, 'Dequeue', 'async', false));
    }
  });

  svcNodeIds.forEach((id, i) => {
    const svc = visibleSvcs[i];
    const dbIdx = dbTypeArr.findIndex(t => t === svc?.database?.type);
    const targetDb = dbIdx !== -1 ? `f-db-${dbIdx}` : 'f-db-0';
    edges.push(mkEdge(`ef-${id}-db`, id, targetDb, 'DB Query', 'db'));
  });

  if (svcNodeIds.length > 0) {
    edges.push(mkEdge('ef-svc0-blob', svcNodeIds[0], 'f-blob', 'Upload', 'blob'));
  }


  if (dbNodeIds.length > 0) {

    edges.push({
      ...mkEdge('ef-db-user', dbNodeIds[0], 'f-user', 'Response', 'http'),
      sourceHandle: 'bottom', targetHandle: 'bottom',
    });
  }

  return { nodes, edges };
}

function svcIcon(svc) {
  const n = (svc.service_name || svc.module_name || '').toLowerCase();
  if (/auth|identity|login|user/.test(n)) return '🔑';
  if (/project|upload|ingest/.test(n))   return '📁';
  if (/analys/.test(n))                   return '🔬';
  if (/migrat/.test(n))                   return '🚀';
  if (/report|pdf/.test(n))              return '📄';
  if (/frontend|ui|web/.test(n))         return '🌐';
  return '⚙️';
}




function FlowStepNode({ data, selected }) {
  const [hovered, setHovered] = useState(false);
  const col = LAYER_COLORS[data.layer] || LAYER_COLORS.application;
  return (
    <div
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        minWidth: NODE_W, maxWidth: NODE_W,
        background: selected ? col.bg : 'var(--bg-card, #111827)',
        border: selected ? `2px solid ${col.label}` : hovered ? `1.5px solid ${col.border}` : '1px solid rgba(255,255,255,0.08)',
        borderRadius: 12, padding: '10px 12px',
        cursor: 'pointer', userSelect: 'none',
        transition: 'all 0.18s',
        boxShadow: selected ? `0 0 20px ${col.label}44` : '0 4px 14px rgba(0,0,0,.35)',
        transform: hovered || selected ? 'translateY(-2px)' : 'none',
        position: 'relative',
      }}
    >
      <div style={{ position: 'absolute', top: 0, left: 12, right: 12, height: 2, background: `linear-gradient(90deg, ${col.label}00, ${col.label}, ${col.label}00)`, opacity: hovered || selected ? 1 : 0 }} />
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
        <span style={{ fontSize: 20 }}>{data.icon}</span>
        {data.step && <span style={{ fontSize: 9, fontWeight: 800, padding: '2px 6px', borderRadius: 12, background: `${col.label}22`, color: col.label, border: `1px solid ${col.border}` }}>STEP {data.step}</span>}
      </div>
      <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--text-heading, #f1f5f9)', lineHeight: 1.35, marginBottom: 4 }}>{data.label}</div>
      {data.sublabel && <div style={{ fontSize: 9, color: 'var(--text-muted, #64748b)', fontFamily: 'monospace', lineHeight: 1.4, marginBottom: 4 }}>{data.sublabel}</div>}
      <div style={{ display: 'inline-block', fontSize: 9, fontWeight: 600, padding: '2px 7px', borderRadius: 20, background: `${col.label}14`, color: col.label, border: `1px solid ${col.border}`, textTransform: 'uppercase' }}>{data.layer}</div>

      <Handle id="left" type="target" position={Position.Left}   style={{ background: col.label, width: 7, height: 7, border: '2px solid #111827' }} />
      <Handle id="right" type="source" position={Position.Right}  style={{ background: col.label, width: 7, height: 7, border: '2px solid #111827' }} />
      <Handle id="top" type="target" position={Position.Top}    style={{ background: col.label, width: 6, height: 6, border: '2px solid #111827' }} />
      <Handle id="bottom" type="source" position={Position.Bottom} style={{ background: col.label, width: 6, height: 6, border: '2px solid #111827' }} />
    </div>
  );
}




function SwimLaneNode({ data }) {
  const col = LAYER_COLORS[data.layer] || LAYER_COLORS.user;
  return (
    <div style={{
      width: data.width, height: data.height,
      background: col.bg, border: `1.5px solid ${col.border}`,
      borderRadius: 16, paddingTop: 10,
      display: 'flex', flexDirection: 'column', alignItems: 'center',
      pointerEvents: 'none'
    }}>
      <div style={{
        display: 'inline-flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center',
        background: `${col.label}16`, border: `1px solid ${col.border}`, borderRadius: 20,
        padding: '4px 10px', fontSize: 9.5, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: col.label,
        maxWidth: '90%'
      }}>
        {data.label}
      </div>
    </div>
  );
}

const NODE_TYPES = { flowStep: FlowStepNode, swimlane: SwimLaneNode };

export default function DataFlowDiagram({ reportData }) {
  const [selectedNode, setSelectedNode] = useState(null);

  const { nodes: rawNodes, edges: rawEdges } = useMemo(
    () => buildFlowData(reportData),
    [reportData],
  );

  const styledEdges = useMemo(() =>
    rawEdges.map(e => ({
      ...e,
      style: {
        ...e.style,
        opacity: selectedNode ? (e.source === selectedNode.id || e.target === selectedNode.id ? 1 : 0.15) : 1,
        strokeWidth: selectedNode && (e.source === selectedNode.id || e.target === selectedNode.id) ? 3 : e.style.strokeWidth,
      },
    })),
    [rawEdges, selectedNode],
  );

  const onNodeClick = useCallback((_, n) => { if (n.type === 'swimlane') return; setSelectedNode(p => p?.id === n.id ? null : n); }, []);
  const onPaneClick = useCallback(() => setSelectedNode(null), []);

  const syncCount = rawEdges.filter(e => !e.style?.strokeDasharray).length;
  const asyncCount = rawEdges.filter(e => !!e.style?.strokeDasharray).length;
  const dbCount = rawEdges.filter(e => e.style?.stroke === EC.db).length;

  return (
    <div style={{ display: 'flex', flexDirection: 'column' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '10px 16px', background: 'var(--bg-card, #111827)', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
        <span style={{ fontSize: 13, fontWeight: 800, color: 'var(--text-heading, #f1f5f9)' }}>End-to-End Data Flow</span>
        <div style={{ marginLeft: 'auto', display: 'flex', gap: 12, fontSize: 10, color: 'var(--text-muted, #64748b)' }}>
          {[['🔵 Sync HTTP', '#396aff'], ['🟡 Queue', '#ffbb38'], ['🟢 DB', '#16dbaa'], ['🩵 Blob', '#22d3ee']].map(([l, c]) => (
            <span key={l} style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
              <svg width="22" height="3"><line x1="0" y1="1.5" x2="22" y2="1.5" stroke={c} strokeWidth="2" /></svg>{l}
            </span>
          ))}
        </div>
      </div>
      <div style={{ width: '100%', height: 700 }}>
        <ReactFlow
          nodes={rawNodes}
          edges={styledEdges}
          nodeTypes={NODE_TYPES}
          onNodeClick={onNodeClick}
          onPaneClick={onPaneClick}
          fitView fitViewOptions={{ padding: 0.1 }}
          minZoom={0.07} maxZoom={2.5}
          proOptions={{ hideAttribution: true }}
          style={{ background: 'var(--bg-primary, #0b0f19)' }}
        >
          <Background color="rgba(255,255,255,0.04)" gap={24} size={1} variant="dots" />
          <Controls style={{ background: 'var(--bg-card, #111827)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 10 }} />
          <MiniMap style={{ background: 'var(--bg-secondary, #111827)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 8 }} />
        </ReactFlow>
      </div>
    </div>
  );
}
