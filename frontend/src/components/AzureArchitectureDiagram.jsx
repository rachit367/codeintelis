import React, { useState, useCallback, useRef, useMemo, useEffect } from 'react';
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  Handle,
  Position,
  MarkerType,
  Panel,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { toPng } from 'html-to-image';
import dagre from 'dagre';
import { buildDynamicArchitecture, CATEGORIES, LAYER_COLORS } from './architectureData';




function LayerGroupNode({ data }) {
  const color = LAYER_COLORS[data.layer] || LAYER_COLORS.user;
  return (
    <div
      style={{
        width: data.width,
        height: data.height,
        background: color.bg,
        border: `1.5px solid ${color.border}`,
        borderRadius: 16,
        position: 'relative',
        backdropFilter: 'blur(6px)',
        WebkitBackdropFilter: 'blur(6px)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        paddingTop: 10,
      }}
    >
      <div style={{
        display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
        gap: 5, flexWrap: 'wrap', textAlign: 'center',
        background: `${color.label}16`,
        border: `1px solid ${color.border}`,
        borderRadius: 20,
        padding: '4px 10px',
        fontSize: 9.5,
        fontWeight: 700,
        letterSpacing: '0.05em',
        textTransform: 'uppercase',
        color: color.label,
        maxWidth: '90%',
        lineHeight: 1.4,
      }}>
        {data.label}
      </div>
    </div>
  );
}




const STATUS_COLOR = {
  active:   '#16dbaa',
  warning:  '#ffbb38',
  inactive: '#64748b',
  error:    '#fe5c73',
};




function ServiceNode({ data, selected }) {
  const [hovered, setHovered] = useState(false);
  const color = LAYER_COLORS[data.layer] || LAYER_COLORS.user;
  const statusColor = STATUS_COLOR[data.status] || STATUS_COLOR.active;

  return (
    <div
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        minWidth: 130,
        maxWidth: 130,
        background: 'var(--bg-card, #111827)',
        border: selected
          ? `2px solid ${color.label}`
          : hovered
          ? `1.5px solid ${color.border}`
          : '1px solid rgba(255,255,255,0.08)',
        borderRadius: 12,
        padding: '10px 12px',
        cursor: 'pointer',
        transition: 'all 0.2s cubic-bezier(0.4,0,0.2,1)',
        boxShadow: selected
          ? `0 0 20px ${color.label}55, 0 8px 30px rgba(0,0,0,0.5)`
          : hovered
          ? `0 0 14px ${color.border}66, 0 6px 20px rgba(0,0,0,0.4)`
          : '0 4px 14px rgba(0,0,0,0.35)',
        transform: hovered || selected ? 'translateY(-2px) scale(1.02)' : 'none',
        position: 'relative',
        userSelect: 'none',
      }}
    >
      <div style={{
        position: 'absolute', top: 0, left: 12, right: 12, height: 2,
        background: `linear-gradient(90deg, ${color.label}00, ${color.label}, ${color.label}00)`,
        borderRadius: 2, opacity: hovered || selected ? 1 : 0,
        transition: 'opacity 0.2s',
      }} />

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
        <span style={{ fontSize: 22 }}>{data.icon}</span>
        <div style={{
          width: 8, height: 8, borderRadius: '50%',
          background: statusColor,
          boxShadow: `0 0 6px ${statusColor}`,
        }} />
      </div>

      <div style={{
        fontSize: 11, fontWeight: 700, color: 'var(--text-heading, #f1f5f9)',
        lineHeight: 1.3, marginBottom: 4,
      }}>
        {data.label}
      </div>

      <div style={{
        display: 'inline-block', fontSize: 9, fontWeight: 600,
        padding: '2px 7px', borderRadius: 20,
        background: `${color.label}18`,
        color: color.label, letterSpacing: '0.05em',
        border: `1px solid ${color.border}`,
        textTransform: 'uppercase',
      }}>
        {data.layer}
      </div>

      {hovered && (
        <div style={{
          position: 'absolute', bottom: 'calc(100% + 10px)', left: '50%',
          transform: 'translateX(-50%)',
          width: 240, zIndex: 9999,
          background: 'rgba(11,15,25,0.97)',
          border: `1px solid ${color.border}`,
          borderRadius: 12, padding: 14,
          boxShadow: `0 8px 32px rgba(0,0,0,0.6), 0 0 20px ${color.label}22`,
          backdropFilter: 'blur(12px)',
          pointerEvents: 'none',
        }}>
          <div style={{ fontSize: 11, fontWeight: 800, color: color.label, marginBottom: 8, letterSpacing: '0.05em' }}>
            {data.icon} {data.label}
          </div>
          <p style={{ fontSize: 11, color: '#94a3b8', lineHeight: 1.6, margin: '0 0 10px' }}>
            {data.description}
          </p>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginBottom: 8 }}>
            {data.techStack?.map(t => (
              <span key={t} style={{
                fontSize: 9, padding: '2px 7px', borderRadius: 20,
                background: `${color.label}18`, color: color.label,
                border: `1px solid ${color.border}`, fontWeight: 600,
              }}>{t}</span>
            ))}
          </div>
          {data.inputs?.[0] && (
            <div style={{ fontSize: 10, color: '#64748b' }}>
              <span style={{ color: '#22d3ee', fontWeight: 700 }}>IN: </span>{data.inputs[0]}
            </div>
          )}
          {data.outputs?.[0] && (
            <div style={{ fontSize: 10, color: '#64748b', marginTop: 2 }}>
              <span style={{ color: '#16dbaa', fontWeight: 700 }}>OUT: </span>{data.outputs[0]}
            </div>
          )}
        </div>
      )}

      <Handle id="left" type="target" position={Position.Left}   style={{ background: color.label, width: 8, height: 8, border: '2px solid var(--bg-card, #111827)' }} />
      <Handle id="right" type="source" position={Position.Right}  style={{ background: color.label, width: 8, height: 8, border: '2px solid var(--bg-card, #111827)' }} />
      <Handle id="top" type="target" position={Position.Top}    style={{ background: color.label, width: 6, height: 6, border: '2px solid var(--bg-card, #111827)' }} />
      <Handle id="bottom" type="source" position={Position.Bottom} style={{ background: color.label, width: 6, height: 6, border: '2px solid var(--bg-card, #111827)' }} />
    </div>
  );
}

const NODE_TYPES = {
  serviceNode: ServiceNode,
  layerGroup:  LayerGroupNode,
};




function DetailPanel({ node, onClose }) {
  if (!node) return null;
  const color = LAYER_COLORS[node.data.layer] || LAYER_COLORS.user;
  const statusColor = STATUS_COLOR[node.data.status] || STATUS_COLOR.active;

  return (
    <>
      <div onClick={onClose} style={{
        position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.4)',
        zIndex: 200, backdropFilter: 'blur(2px)',
      }} />

      <div style={{
        position: 'fixed', top: 0, right: 0, bottom: 0,
        width: 380, zIndex: 201,
        background: 'var(--bg-secondary, #111827)',
        borderLeft: `1px solid ${color.border}`,
        boxShadow: `-20px 0 60px rgba(0,0,0,0.6), 0 0 40px ${color.label}11`,
        display: 'flex', flexDirection: 'column',
        animation: 'slideInRight 0.25s cubic-bezier(0.4,0,0.2,1)',
      }}>
        <style>{`@keyframes slideInRight { from { transform: translateX(100%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }`}</style>

        <div style={{
          padding: '20px 24px 16px',
          borderBottom: `1px solid ${color.border}`,
          background: `linear-gradient(135deg, ${color.bg} 0%, transparent 100%)`,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <span style={{ fontSize: 28 }}>{node.data.icon}</span>
              <div>
                <div style={{ fontSize: 15, fontWeight: 800, color: 'var(--text-heading, #f1f5f9)' }}>{node.data.label}</div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginTop: 3 }}>
                  <div style={{ width: 7, height: 7, borderRadius: '50%', background: statusColor, boxShadow: `0 0 6px ${statusColor}` }} />
                  <span style={{ fontSize: 10, color: statusColor, fontWeight: 700, textTransform: 'uppercase' }}>{node.data.status}</span>
                </div>
              </div>
            </div>
            <button onClick={onClose} style={{
              background: 'var(--bg-glass, rgba(255,255,255,0.04))',
              border: '1px solid var(--border-primary, rgba(255,255,255,0.06))',
              color: 'var(--text-muted, #64748b)', borderRadius: 8,
              width: 32, height: 32, cursor: 'pointer', fontSize: 14,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>✕</button>
          </div>
          <span style={{
            fontSize: 10, padding: '3px 10px', borderRadius: 20, fontWeight: 700,
            background: `${color.label}18`, color: color.label,
            border: `1px solid ${color.border}`, textTransform: 'uppercase', letterSpacing: '0.06em',
          }}>{node.data.layer} layer</span>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', padding: 24, display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div>
            <div style={{ fontSize: 10, fontWeight: 800, color: color.label, letterSpacing: '0.08em', textTransform: 'uppercase', marginBottom: 8 }}>Description</div>
            <p style={{ fontSize: 13, color: 'var(--text-secondary, #94a3b8)', lineHeight: 1.7, margin: 0 }}>{node.data.description}</p>
          </div>

          {node.data.techStack?.length > 0 && (
            <div>
              <div style={{ fontSize: 10, fontWeight: 800, color: color.label, letterSpacing: '0.08em', textTransform: 'uppercase', marginBottom: 8 }}>Tech Stack</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {node.data.techStack.map(t => (
                  <span key={t} style={{
                    fontSize: 11, padding: '4px 10px', borderRadius: 20, fontWeight: 600,
                    background: 'var(--bg-input, #1e293b)', border: `1px solid ${color.border}`, color: color.label,
                  }}>{t}</span>
                ))}
              </div>
            </div>
          )}

          {node.data.inputs?.length > 0 && (
            <div>
              <div style={{ fontSize: 10, fontWeight: 800, color: '#22d3ee', letterSpacing: '0.08em', textTransform: 'uppercase', marginBottom: 8 }}>📥 Inputs</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {node.data.inputs.map((inp, i) => (
                  <div key={i} style={{
                    display: 'flex', alignItems: 'flex-start', gap: 8,
                    background: 'rgba(34,211,238,0.05)', border: '1px solid rgba(34,211,238,0.15)',
                    borderRadius: 8, padding: '7px 10px',
                  }}>
                    <span style={{ color: '#22d3ee', fontSize: 12, marginTop: 1 }}>→</span>
                    <span style={{ fontSize: 12, color: 'var(--text-secondary, #94a3b8)', lineHeight: 1.5 }}>{inp}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {node.data.outputs?.length > 0 && (
            <div>
              <div style={{ fontSize: 10, fontWeight: 800, color: '#16dbaa', letterSpacing: '0.08em', textTransform: 'uppercase', marginBottom: 8 }}>📤 Outputs</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {node.data.outputs.map((out, i) => (
                  <div key={i} style={{
                    display: 'flex', alignItems: 'flex-start', gap: 8,
                    background: 'rgba(22,219,170,0.05)', border: '1px solid rgba(22,219,170,0.15)',
                    borderRadius: 8, padding: '7px 10px',
                  }}>
                    <span style={{ color: '#16dbaa', fontSize: 12, marginTop: 1 }}>←</span>
                    <span style={{ fontSize: 12, color: 'var(--text-secondary, #94a3b8)', lineHeight: 1.5 }}>{out}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {node.data.apiDetails && (
            <div>
              <div style={{ fontSize: 10, fontWeight: 800, color: '#8b5cf6', letterSpacing: '0.08em', textTransform: 'uppercase', marginBottom: 8 }}>⚙️ Configuration</div>
              <div style={{
                background: 'rgba(139,92,246,0.07)', border: '1px solid rgba(139,92,246,0.2)',
                borderRadius: 8, padding: 12, fontSize: 12,
                color: 'var(--text-secondary, #94a3b8)', lineHeight: 1.6, fontFamily: 'monospace',
              }}>
                {node.data.apiDetails}
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}




export default function AzureArchitectureDiagram({ reportData }) {
  const reactFlowWrapper = useRef(null);
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [selectedNode, setSelectedNode] = useState(null);
  const [activeFilter, setActiveFilter] = useState('all');
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    if (!reportData) return;
    const { nodes: rawNodes, edges: rawEdges } = buildDynamicArchitecture(reportData);


    const styledEdges = rawEdges.map(e => ({
      ...e,
      markerEnd: { type: MarkerType.ArrowClosed, width: 14, height: 14, color: e.style?.stroke || '#396aff' },
    }));

    setNodes(rawNodes);
    setEdges(styledEdges);
  }, [reportData, setNodes, setEdges]);

  const filteredNodes = useMemo(() => {
    if (activeFilter === 'all') return nodes;
    return nodes.map(n => ({
      ...n,
      hidden: n.type === 'serviceNode' && n.data.category !== activeFilter,
    }));
  }, [nodes, activeFilter]);

  const filteredEdges = useMemo(() => {
    if (activeFilter === 'all') return edges;
    const visible = new Set(filteredNodes.filter(n => !n.hidden).map(n => n.id));
    return edges.map(e => ({
      ...e,
      hidden: !visible.has(e.source) || !visible.has(e.target),
    }));
  }, [edges, filteredNodes, activeFilter]);

  const onNodeClick = useCallback((_, node) => {
    if (node.type === 'layerGroup') return;
    setSelectedNode(node);
  }, []);

  const onPaneClick = useCallback(() => setSelectedNode(null), []);

  const exportPng = useCallback(async () => {
    if (!reactFlowWrapper.current) return;
    setExporting(true);
    try {
      const url = await toPng(reactFlowWrapper.current, {
        backgroundColor: '#0b0f19', quality: 1, pixelRatio: 2,
        filter: n => !n.classList?.contains('react-flow__minimap'),
      });
      const a = document.createElement('a');
      a.download = 'azure-architecture-diagram.png';
      a.href = url;
      a.click();
    } catch (err) {
      console.error('Export failed:', err);
    } finally {
      setExporting(false);
    }
  }, []);

  return (
    <div style={{ display: 'flex', flexDirection: 'column' }}>
      <div style={{
        display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap',
        padding: '12px 16px',
        background: 'var(--bg-card, #111827)',
        borderBottom: '1px solid var(--border-primary, rgba(255,255,255,0.06))',
        borderRadius: '12px 12px 0 0',
      }}>
        <span style={{ fontSize: 11, fontWeight: 700, color: 'var(--text-muted, #64748b)', textTransform: 'uppercase', letterSpacing: '0.07em', marginRight: 4 }}>
          Filter:
        </span>
        {CATEGORIES.map(cat => (
          <button key={cat.id} onClick={() => setActiveFilter(cat.id)} style={{
            display: 'inline-flex', alignItems: 'center', gap: 5,
            padding: '5px 12px', borderRadius: 20, cursor: 'pointer',
            fontSize: 11, fontWeight: 600, border: 'none',
            background: activeFilter === cat.id ? 'var(--accent-blue, #396aff)' : 'var(--bg-input, #1e293b)',
            color: activeFilter === cat.id ? '#fff' : 'var(--text-secondary, #94a3b8)',
            transition: 'all 0.15s',
            boxShadow: activeFilter === cat.id ? '0 2px 12px rgba(57,106,255,0.35)' : 'none',
          }}>
            {cat.icon} {cat.label}
          </button>
        ))}
        <div style={{ marginLeft: 'auto' }}>
          <button onClick={exportPng} disabled={exporting} style={{
            display: 'inline-flex', alignItems: 'center', gap: 6,
            padding: '6px 14px', borderRadius: 20, cursor: exporting ? 'not-allowed' : 'pointer',
            fontSize: 11, fontWeight: 700,
            border: '1px solid rgba(255,255,255,0.1)',
            background: 'var(--bg-glass, rgba(255,255,255,0.04))',
            color: 'var(--text-secondary, #94a3b8)',
            opacity: exporting ? 0.6 : 1,
          }}>
            {exporting ? '⏳ Exporting…' : '📸 Export PNG'}
          </button>
        </div>
      </div>

      <div style={{
        display: 'flex', alignItems: 'center', gap: 16, flexWrap: 'wrap',
        padding: '8px 16px',
        background: 'var(--bg-card, #111827)',
        borderBottom: '1px solid var(--border-primary, rgba(255,255,255,0.06))',
        fontSize: 10, color: 'var(--text-muted, #64748b)',
      }}>
        <span style={{ fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase' }}>Legend:</span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <svg width="24" height="4"><line x1="0" y1="2" x2="24" y2="2" stroke="#396aff" strokeWidth="2"/></svg>
          Sync / HTTP Flow
        </span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <svg width="28" height="4"><line x1="0" y1="2" x2="28" y2="2" stroke="#ffbb38" strokeWidth="2" strokeDasharray="4,3"/></svg>
          Async / Event Flow
        </span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#16dbaa', boxShadow: '0 0 6px #16dbaa' }}/>Active
        </span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#ffbb38', boxShadow: '0 0 6px #ffbb38' }}/>Warning
        </span>
        <span style={{ marginLeft: 'auto' }}>💡 Hover nodes for quick info • Click for full details • Scroll to zoom</span>
      </div>

      <div ref={reactFlowWrapper} style={{ width: '100%', height: 700 }}>
        <ReactFlow
          nodes={filteredNodes}
          edges={filteredEdges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onNodeClick={onNodeClick}
          onPaneClick={onPaneClick}
          nodeTypes={NODE_TYPES}
          fitView
          fitViewOptions={{ padding: 0.12 }}
          minZoom={0.12}
          maxZoom={2.5}
          proOptions={{ hideAttribution: true }}
          style={{ background: 'var(--bg-primary, #0b0f19)' }}
        >
          <Background color="rgba(255,255,255,0.04)" gap={24} size={1} variant="dots" />
          <Controls style={{
            background: 'var(--bg-card, #111827)',
            border: '1px solid var(--border-primary, rgba(255,255,255,0.06))',
            borderRadius: 10,
          }} />
          <MiniMap
            style={{
              background: 'var(--bg-secondary, #111827)',
              border: '1px solid var(--border-primary, rgba(255,255,255,0.06))',
              borderRadius: 8,
            }}
            nodeColor={n => {
              if (n.type === 'layerGroup') return 'rgba(255,255,255,0.03)';
              return LAYER_COLORS[n.data?.layer]?.label || '#396aff';
            }}
            maskColor="rgba(0,0,0,0.5)"
          />
          <Panel position="top-right">
            <div style={{
              background: 'var(--bg-card, #111827)',
              border: '1px solid var(--border-primary, rgba(255,255,255,0.06))',
              borderRadius: 10, padding: '10px 14px',
              display: 'flex', flexDirection: 'column', gap: 4, minWidth: 140,
            }}>
              <div style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted, #64748b)', textTransform: 'uppercase', letterSpacing: '0.07em', marginBottom: 4 }}>
                📊 Diagram Stats
              </div>
              {[
                { label: 'Services',    value: nodes.filter(n => n.type === 'serviceNode' && n.data?.category === 'compute').length, color: '#396aff' },
                { label: 'Connections', value: edges.length,  color: '#22d3ee' },
                { label: 'Data Stores', value: nodes.filter(n => n.data?.category === 'data').length, color: '#16dbaa' },
                { label: 'Total Nodes', value: nodes.length,  color: '#8b5cf6' },
              ].map(s => (
                <div key={s.label} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16 }}>
                  <span style={{ fontSize: 11, color: 'var(--text-secondary, #94a3b8)' }}>{s.label}</span>
                  <span style={{ fontSize: 13, fontWeight: 800, color: s.color }}>{s.value}</span>
                </div>
              ))}
            </div>
          </Panel>
        </ReactFlow>
      </div>

      {selectedNode && <DetailPanel node={selectedNode} onClose={() => setSelectedNode(null)} />}
    </div>
  );
}
