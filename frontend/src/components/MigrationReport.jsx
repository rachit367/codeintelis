import React, { useState, useEffect } from 'react';
import mermaid from 'mermaid';
import html2pdf from 'html2pdf.js';
import { marked } from 'marked';
import { TransformWrapper, TransformComponent } from 'react-zoom-pan-pinch';
import { toast } from 'sonner';
import {
  FileText,
  Plug,
  CheckCircle2,
  AlertTriangle,
  Newspaper,
  Cloud,
  Cog,
  Layers,
  Boxes,
  RefreshCw,
  Map as MapIcon,
  Palette,
  Building2,
  Wrench,
  Network,
  Link2,
  FolderOpen,
  File as FileIcon,
  Database,
  Radio,
  Sprout,
  Globe,
  Shuffle,
  ShieldCheck,
  Lock,
  BarChart3,
  Rocket,
  Hammer,
  Zap,
  Lightbulb,
  Clock,
  Search,
  X,
  Settings2,
  Download,
  Loader2,
} from 'lucide-react';

import { getMigrationReport, generatePdfReport } from '../services/api';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import StatusBadge from '@/components/ui/status-badge';
import { Separator } from '@/components/ui/separator';
import Spinner from '@/components/ui/spinner';
import { cn } from '@/lib/utils';

const AzureArchitectureDiagram = React.lazy(() => import('./AzureArchitectureDiagram'));
const DataFlowDiagram = React.lazy(() => import('./DataFlowDiagram'));

const METHOD_VARIANT = {
  GET: 'secondary',
  POST: 'default',
  PUT: 'outline',
  DELETE: 'destructive',
  PATCH: 'outline',
};

function MethodBadge({ method }) {
  const m = method?.toUpperCase() || 'GET';
  const variant = METHOD_VARIANT[m] || 'outline';
  return (
    <Badge variant={variant} className="mr-1.5 shrink-0 font-mono text-[11px] tracking-wide">
      {m}
    </Badge>
  );
}

function InfoRow({ label, value, mono }) {
  if (!value && value !== 0) return null;
  return (
    <div className="flex items-start gap-3 border-b border-border py-1.5">
      <span className="min-w-40 pt-0.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground">{label}</span>
      <span className={cn('text-[13px] leading-relaxed text-foreground', mono && 'font-mono')}>{value}</span>
    </div>
  );
}

function SectionTitle({ icon: Icon, children }) {
  return (
    <h4 className="mb-2.5 mt-6 flex items-center gap-2 text-[11px] font-extrabold uppercase tracking-widest text-primary">
      <span className="h-3 w-1 rounded-sm bg-primary" />
      {Icon && <Icon className="size-3.5" />}
      {children}
    </h4>
  );
}

function Tag({ children, className }) {
  return (
    <span className={cn('inline-flex items-center gap-1 rounded-md border border-border bg-muted px-2 py-0.5 text-[11px] font-medium text-foreground', className)}>
      {children}
    </span>
  );
}

function sanitizeMermaidChart(raw) {
  let s = (raw || '').trim();
  if (s.startsWith('```')) {
    s = s.replace(/^```(?:mermaid)?\s*\n?/, '').replace(/\n?```\s*$/, '');
  }
  s = s.replace(/^(graph\s+(?:LR|TD|TB|RL|BT))/m, (m) => m.replace('graph', 'flowchart'));
  const lines = s.split('\n');
  return lines.map((line) => {
    if (/^\s*(flowchart|graph|subgraph|end|classDef|class |style |%%)/i.test(line)) return line;
    line = line.replace(/(\w+)\[([^\]"]+)\]/g, (_, id, label) => {
      if (/[(){}|<>&/#]/.test(label)) return `${id}["${label.replace(/"/g, '#quot;')}"]`;
      return `${id}[${label}]`;
    });
    line = line.replace(/(\w+)\(([^)"]+)\)/g, (_, id, label) => {
      if (/[[\]{}|<>&/#]/.test(label)) return `${id}("${label.replace(/"/g, '#quot;')}")`;
      return `${id}(${label})`;
    });
    return line;
  }).join('\n');
}

function MermaidInline({ chart, id }) {
  const ref = React.useRef(null);
  useEffect(() => {
    if (!chart || !ref.current) return;
    const sanitized = sanitizeMermaidChart(chart);
    mermaid.initialize({
      startOnLoad: false,
      theme: 'neutral',
      themeVariables: {
        primaryColor: '#f8fafc',
        primaryTextColor: '#1a1a1a',
        primaryBorderColor: '#e31b23',
        lineColor: '#e31b23',
        fontFamily: 'Inter, system-ui, sans-serif',
        tertiaryColor: '#ffffff'
      }
    });
    mermaid.render(`mermaid-${id}-${Date.now()}`, sanitized).then(({ svg }) => {
      if (ref.current) ref.current.innerHTML = svg;
    }).catch((e) => {
      console.warn('MermaidInline render failed:', e);
      if (ref.current) ref.current.innerHTML = `<pre style="font-size:11px;color:#64748b;white-space:pre-wrap">${chart}</pre>`;
    });
  }, [chart, id]);
  return <div ref={ref} style={{ width: '100%', overflowX: 'auto', background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: 8, padding: '12px' }} />;
}

const TABS = [
  { id: 'overview', label: 'Overview', icon: FileText },
  { id: 'apis', label: 'APIs & Flow', icon: Plug },
  { id: 'benefits', label: 'Benefits', icon: CheckCircle2 },
  { id: 'risks', label: 'Risks & Steps', icon: AlertTriangle },
];

function ServiceDetailModal({ service: svc, onClose }) {
  const [activeTab, setActiveTab] = useState('overview');
  const hasApis = svc.apis?.length > 0;
  const hasFlow = !!svc.data_flow_diagram;
  const hasBenefits = svc.benefits?.length > 0;
  const hasRisks = svc.risks?.length > 0 || svc.implementation_steps?.length > 0;

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 z-1000 flex items-center justify-center bg-background/80 p-6 backdrop-blur-sm"
    >
      <div
        onClick={e => e.stopPropagation()}
        style={{ background: '#ffffff', color: '#1a1a1a' }}
        className="flex max-h-[90vh] w-full max-w-[880px] flex-col overflow-y-auto rounded-2xl border border-primary shadow-2xl"
      >
        <div
          style={{ borderBottom: '1px solid #e2e8f0', background: 'rgba(227, 27, 35, 0.03)' }}
          className="flex shrink-0 items-start justify-between px-7 pb-4 pt-5"
        >
          <div>
            <div className="mb-1.5 flex flex-wrap items-center gap-2.5">
              <span style={{ color: '#1a1a1a' }} className="font-mono text-xl font-bold">
                {svc.service_name || svc.module_name}
              </span>
              {svc.migration_order && (
                <span style={{ background: 'rgba(227, 27, 35, 0.1)', color: '#e31b23' }} className="rounded-full px-2 py-0.5 text-[11px] font-semibold">
                  Migration Order #{svc.migration_order}
                </span>
              )}
              {svc.bounded_context && (
                <span style={{ background: 'rgba(0, 120, 255, 0.08)', color: '#0078ff' }} className="rounded-full px-2 py-0.5 text-[11px] font-semibold">
                  {svc.bounded_context}
                </span>
              )}
              {hasBenefits && (
                <span style={{ background: 'rgba(0, 200, 100, 0.08)', color: '#00c864' }} className="rounded-full px-2 py-0.5 text-[11px] font-semibold">
                  {svc.benefits.length} Benefits
                </span>
              )}
            </div>
            <p style={{ color: '#4a5568' }} className="m-0 text-[13px] leading-relaxed">
              {svc.responsibility}
            </p>
          </div>
          <button
            onClick={onClose}
            style={{ background: '#f1f5f9', border: '1px solid #e2e8f0', color: '#64748b' }}
            className="ml-3 flex size-[34px] shrink-0 cursor-pointer items-center justify-center rounded-lg"
          >
            <X className="size-4" />
          </button>
        </div>

        <div style={{ borderBottom: '1px solid #e2e8f0' }} className="flex shrink-0 gap-0.5 px-7 pt-2.5">
          {TABS.map(tab => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                style={{
                  borderBottom: active ? '2px solid #e31b23' : '2px solid transparent',
                  color: active ? '#e31b23' : '#64748b',
                }}
                className="flex cursor-pointer items-center gap-1.5 rounded-t-md border-none bg-transparent px-4 py-1.5 text-xs font-semibold"
              >
                <Icon className="size-3.5" />{tab.label}
              </button>
            );
          })}
        </div>

        <div className="overflow-y-auto px-7 pb-7 pt-5">

          {activeTab === 'overview' && (
            <>
              {svc.tech_stack && (
                <>
                  <SectionTitle icon={Settings2}>Tech Stack</SectionTitle>
                  <div className="mb-2.5 flex flex-wrap gap-2">
                    {svc.tech_stack.language && <Tag><Wrench className="size-3" /> {svc.tech_stack.language}</Tag>}
                    {svc.tech_stack.framework && <Tag><Boxes className="size-3" /> {svc.tech_stack.framework}</Tag>}
                    {svc.tech_stack.database && <Tag><Database className="size-3" /> {svc.tech_stack.database}</Tag>}
                    {svc.tech_stack.build_tool && <Tag><Zap className="size-3" /> {svc.tech_stack.build_tool}</Tag>}
                    {svc.tech_stack.styling && <Tag><Palette className="size-3" /> {svc.tech_stack.styling}</Tag>}
                  </div>
                  {svc.tech_stack.justification && (
                    <p className="mb-2.5 mt-0 text-[13px] leading-relaxed text-muted-foreground">{svc.tech_stack.justification}</p>
                  )}
                </>
              )}

              {svc.database?.type && svc.database.type !== 'None' && (
                <>
                  <SectionTitle icon={Database}>Database</SectionTitle>
                  <InfoRow label="Type" value={svc.database.type} />
                  <InfoRow label="Strategy" value={svc.database.strategy} />
                  <InfoRow label="Migration Notes" value={svc.database.migration_notes} />
                  {(svc.database.tables_or_collections || svc.database.tables)?.length > 0 && (
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {(svc.database.tables_or_collections || svc.database.tables).map((t, i) => (
                        <Tag key={i}>{t}</Tag>
                      ))}
                    </div>
                  )}
                </>
              )}

              {(svc.communication?.sync?.length > 0 || svc.communication?.async?.length > 0) && (
                <>
                  <SectionTitle icon={Radio}>Communication</SectionTitle>
                  {svc.communication.sync?.length > 0 && (
                    <div className="mb-3">
                      <span className="mb-1.5 block text-[10px] uppercase tracking-wide text-muted-foreground">Synchronous</span>
                      <div className="flex flex-wrap gap-1.5">{svc.communication.sync.map((s, i) => <Tag key={i}>{s}</Tag>)}</div>
                    </div>
                  )}
                  {svc.communication.async?.length > 0 && (
                    <div>
                      <span className="mb-1.5 block text-[10px] uppercase tracking-wide text-muted-foreground">Asynchronous</span>
                      <div className="flex flex-wrap gap-1.5">{svc.communication.async.map((a, i) => <Tag key={i} className="border-primary/20 bg-primary/10 text-primary">{a}</Tag>)}</div>
                    </div>
                  )}
                </>
              )}

              {svc.dependencies?.length > 0 && (
                <>
                  <SectionTitle icon={Link2}>Service Dependencies</SectionTitle>
                  <div className="flex flex-wrap gap-1.5">
                    {svc.dependencies.map((d, i) => <Tag key={i}>{d}</Tag>)}
                  </div>
                </>
              )}

              {svc.source_files?.length > 0 && (
                <>
                  <SectionTitle icon={FolderOpen}>Source Files</SectionTitle>
                  <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0' }} className="max-h-[150px] overflow-y-auto rounded-lg px-4 py-3">
                    {svc.source_files.map((f, i) => (
                      <div key={i} style={{ color: '#475569', borderBottom: i < svc.source_files.length - 1 ? '1px solid #f1f5f9' : 'none' }} className="flex items-center gap-2 py-1 font-mono text-xs">
                        <FileIcon style={{ color: '#e31b23' }} className="size-3 shrink-0" /> {f}
                      </div>
                    ))}
                  </div>
                </>
              )}

              {svc.refactoring_required?.length > 0 && (
                <>
                  <SectionTitle icon={Hammer}>Refactoring Required</SectionTitle>
                  <ul className="m-0 list-disc pl-[18px]">
                    {svc.refactoring_required.map((r, i) => <li key={i} className="py-0.5 text-[13px] leading-relaxed text-foreground">{r}</li>)}
                  </ul>
                </>
              )}

              {svc.tight_coupling_issues?.length > 0 && (
                <>
                  <SectionTitle icon={AlertTriangle}>Tight Coupling Issues</SectionTitle>
                  <ul className="m-0 list-disc pl-[18px]">
                    {svc.tight_coupling_issues.map((t, i) => <li key={i} className="py-0.5 text-[13px] leading-relaxed text-foreground">{t}</li>)}
                  </ul>
                </>
              )}

              {svc.strangler_fig_strategy && (
                <>
                  <SectionTitle icon={Sprout}>Strangler Fig Strategy</SectionTitle>
                  <div className="rounded-lg border border-border bg-muted px-4 py-3 text-[13px] leading-relaxed text-foreground">
                    {svc.strangler_fig_strategy}
                  </div>
                </>
              )}
            </>
          )}

          {activeTab === 'apis' && (
            <>
              {hasApis ? (
                <>
                  <SectionTitle icon={Plug}>API Endpoint Index</SectionTitle>
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-xs">
                      <thead>
                        <tr className="border-b border-border">
                          {['Method', 'Path', 'Description', 'Input', 'Output'].map(h => (
                            <th key={h} className="whitespace-nowrap px-2.5 py-1.5 text-left text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">{h}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {svc.apis.map((api, i) => (
                          <tr key={i} className="border-b border-border">
                            <td className="whitespace-nowrap px-2.5 py-2"><MethodBadge method={api.method} /></td>
                            <td className="whitespace-nowrap px-2.5 py-2 font-mono text-xs text-primary">{api.path || api.endpoint}</td>
                            <td className="px-2.5 py-2 leading-snug text-foreground">{api.description || '—'}</td>
                            <td className="px-2.5 py-2 font-mono text-[11px] text-muted-foreground">{api.input || '—'}</td>
                            <td className="px-2.5 py-2 font-mono text-[11px] text-muted-foreground">{api.output || '—'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              ) : (
                <div className="py-6 text-center text-[13px] text-muted-foreground">No API endpoints defined for this service.</div>
              )}

              {hasFlow && (
                <>
                  <SectionTitle icon={BarChart3}>Data Flow Diagram</SectionTitle>
                  <MermaidInline chart={svc.data_flow_diagram} id={`svc-${svc.service_name?.replace(/\s/g, '') || 'modal'}`} />
                </>
              )}

              {!hasApis && !hasFlow && (
                <div className="py-8 text-center text-[13px] text-muted-foreground">
                  No API or flow diagram available for this service.
                </div>
              )}
            </>
          )}

          {activeTab === 'benefits' && (
            <>
              {hasBenefits ? (
                <>
                  <SectionTitle icon={CheckCircle2}>Key Benefits</SectionTitle>
                  <div className="flex flex-col gap-2.5">
                    {svc.benefits.map((b, i) => (
                      <div key={i} className="flex items-start gap-3 rounded-lg border border-border bg-muted px-4 py-3">
                        <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-chart-2" />
                        <span className="text-[13px] leading-relaxed text-foreground">{b}</span>
                      </div>
                    ))}
                  </div>
                </>
              ) : (
                <div className="py-8 text-center text-[13px] text-muted-foreground">Benefits will appear after re-generating the migration plan.</div>
              )}

              {svc.pages?.length > 0 && (
                <>
                  <SectionTitle icon={FileText}>Pages Migrated</SectionTitle>
                  <div className="flex flex-col gap-1.5">
                    {svc.pages.map((pg, i) => (
                      <div key={i} className="flex items-start gap-2.5 rounded-lg border border-border bg-muted px-3 py-2">
                        <span className="min-w-[140px] font-mono text-xs text-primary">{pg.route}</span>
                        <span className="text-xs text-muted-foreground">← {pg.replaces}</span>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </>
          )}

          {activeTab === 'risks' && (
            <>
              {hasRisks ? (
                <>
                  {svc.risks?.length > 0 && (
                    <>
                      <SectionTitle icon={AlertTriangle}>Risks & Mitigations</SectionTitle>
                      <div className="flex flex-col gap-2">
                        {svc.risks.map((r, i) => {
                          const risk = typeof r === 'string' ? { risk: r, mitigation: null } : r;
                          return (
                            <div key={i} className="rounded-lg border border-destructive/20 bg-destructive/5 px-4 py-3">
                              <div className={cn('flex items-center gap-1.5 text-[13px] font-semibold text-destructive', risk.mitigation && 'mb-1.5')}><Zap className="size-3.5" /> {risk.risk}</div>
                              {risk.mitigation && <div className="flex items-center gap-1.5 text-xs text-chart-2"><Lightbulb className="size-3.5" /> {risk.mitigation}</div>}
                            </div>
                          );
                        })}
                      </div>
                    </>
                  )}

                  {svc.implementation_steps?.length > 0 && (
                    <>
                      <SectionTitle icon={MapIcon}>Implementation Steps</SectionTitle>
                      <div className="flex flex-col gap-2">
                        {svc.implementation_steps.map((step, i) => (
                          <div key={i} className="flex items-start gap-3.5 rounded-lg border border-border bg-muted px-3.5 py-2.5">
                            <span className="flex size-[22px] shrink-0 items-center justify-center rounded-full bg-primary/15 text-xs font-bold text-primary">{i + 1}</span>
                            <span className="text-[13px] leading-relaxed text-foreground">{step}</span>
                          </div>
                        ))}
                      </div>
                    </>
                  )}
                </>
              ) : (
                <div className="py-8 text-center text-[13px] text-muted-foreground">Risk and implementation data will appear after re-generating.</div>
              )}
            </>
          )}

        </div>
      </div>
    </div>
  );
}

export default function MigrationReport({ projectId }) {

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [pdfLoading, setPdfLoading] = useState(false);
  const [selectedService, setSelectedService] = useState(null);
  const [activeTab, setActiveTab] = useState('all');

  useEffect(() => {
    loadReport();
  }, [projectId]);

  const loadReport = async () => {
    try {
      const data = await getMigrationReport(projectId);
      setReport(data);
      setError('');

      if (data.status === 'generating') {
        setTimeout(loadReport, 5000);
      }
    } catch (err) {
      if (err.message && (err.message.includes('No migration report found') || err.message.includes('not found'))) {
        setReport({ status: 'generating', strategy_type: 'unknown' });
        setError('');
        setTimeout(loadReport, 5000);
      } else {
        setError(err.message);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (report && report.architecture_diagram) {
      mermaid.initialize({
        startOnLoad: true,
        theme: 'neutral',
        themeVariables: {
          primaryColor: '#f8fafc',
          primaryTextColor: '#1a1a1a',
          primaryBorderColor: '#e31b23',
          lineColor: '#e31b23',
          secondaryColor: '#ffffff',
          tertiaryColor: '#f1f5f9',
          fontFamily: 'Inter, system-ui, sans-serif'
        }
      });
      mermaid.contentLoaded();
    }
  }, [report]);

  if (loading) {
    return (
      <div id="migration-loading" className="py-16">
        <Spinner size="lg" text="Loading migration report..." />
      </div>
    );
  }

  if (error) {
    return (
      <Card className="border-destructive/40">
        <CardContent className="text-destructive flex items-center gap-2 text-sm">
          <AlertTriangle className="size-4 shrink-0" />
          <span>{error}</span>
        </CardContent>
      </Card>
    );
  }
  if (!report) {
    return (
      <Card className="border-destructive/40">
        <CardContent className="text-destructive flex items-center gap-2 text-sm">
          <AlertTriangle className="size-4 shrink-0" />
          <span>No migration report found</span>
        </CardContent>
      </Card>
    );
  }

  const isGenerating = report.status === 'generating';

  const downloadPDF = async () => {
    setPdfLoading(true);
    try {
      const res = await generatePdfReport(projectId, 'migration');
      const htmlContent = marked.parse(res.markdown);

      const container = document.createElement('div');
      container.id = 'pdf-render-container';
      container.innerHTML = `
        <div style="font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #1a1a2e; padding: 40px; line-height: 1.7; max-width: 210mm;">
          <div style="border-bottom: 3px solid #396aff; padding-bottom: 20px; margin-bottom: 30px;">
            <h1 style="font-size: 28px; font-weight: 800; color: #1a1a2e; margin: 0;">Cloud Migration Strategy Report</h1>
            <p style="color: #64748b; margin-top: 8px; font-size: 14px;">
              Project: <strong>${res.project_name}</strong> | Strategy: ${report.strategy_type === 'lift_shift' ? 'Lift & Shift' : 'Microservices'} | Generated: ${new Date().toLocaleDateString()} | CodeIntelis
            </p>
          </div>
          <div class="pdf-markdown-body">${htmlContent}</div>
          <div style="border-top: 2px solid #e2e8f0; margin-top: 40px; padding-top: 16px; font-size: 11px; color: #94a3b8; text-align: center;">
            Confidential — Generated by CodeIntelis | Principal Cloud Architect Report
          </div>
        </div>
      `;

      const style = document.createElement('style');
      style.textContent = `
        #pdf-render-container h2 { font-size: 20px; font-weight: 700; color: #1a1a2e; margin-top: 32px; margin-bottom: 12px; border-bottom: 1px solid #e2e8f0; padding-bottom: 8px; }
        #pdf-render-container h3 { font-size: 16px; font-weight: 600; color: #343c6a; margin-top: 24px; margin-bottom: 8px; }
        #pdf-render-container table { width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 12px; }
        #pdf-render-container th { background: #f1f5f9; padding: 10px 12px; text-align: left; font-weight: 600; color: #343c6a; border: 1px solid #e2e8f0; }
        #pdf-render-container td { padding: 8px 12px; border: 1px solid #e2e8f0; color: #475569; }
        #pdf-render-container tr:nth-child(even) { background: #f8fafc; }
        #pdf-render-container ul, #pdf-render-container ol { margin: 8px 0 8px 20px; }
        #pdf-render-container li { margin: 4px 0; font-size: 13px; color: #475569; }
        #pdf-render-container p { margin: 8px 0; font-size: 13px; color: #334155; }
        #pdf-render-container code { background: #f1f5f9; padding: 2px 6px; border-radius: 4px; font-size: 12px; font-family: monospace; }
        #pdf-render-container pre { background: #1e293b; color: #e2e8f0; padding: 16px; border-radius: 8px; overflow-x: auto; margin: 16px 0; font-size: 12px; }
        #pdf-render-container pre code { background: none; color: inherit; padding: 0; }
        #pdf-render-container strong { color: #1a1a2e; }
        #pdf-render-container blockquote { border-left: 4px solid #396aff; padding: 8px 16px; margin: 12px 0; background: #f8fafc; color: #475569; }
      `;
      container.appendChild(style);
      document.body.appendChild(container);

      const mermaidBlocks = container.querySelectorAll('code.language-mermaid, pre code.language-mermaid');
      for (let idx = 0; idx < mermaidBlocks.length; idx++) {
        const el = mermaidBlocks[idx];
        const definition = sanitizeMermaidChart(el.textContent);
        const wrappingPre = el.closest('pre') || el;
        try {
          const svgId = `mermaid-pdf-${idx}-${Date.now()}`;
          const { svg } = await mermaid.render(svgId, definition);
          const svgWrapper = document.createElement('div');
          svgWrapper.style.cssText = 'width:100%;overflow:hidden;margin:16px 0;background:#f8fafc;border-radius:8px;padding:16px;';
          svgWrapper.innerHTML = svg;
          const svgEl = svgWrapper.querySelector('svg');
          if (svgEl) {
            svgEl.style.maxWidth = '100%';
            svgEl.style.height = 'auto';
          }
          wrappingPre.replaceWith(svgWrapper);
        } catch (mermaidErr) {
          const placeholder = document.createElement('div');
          placeholder.style.cssText = 'padding:12px;background:#fff3cd;border-radius:6px;font-size:12px;color:#856404;margin:16px 0;';
          placeholder.textContent = '[Architecture Diagram — rendered in interactive view]';
          wrappingPre.replaceWith(placeholder);
        }
      }

      const opt = {
        margin: 10,
        filename: `Migration_Report_${res.project_name || projectId}.pdf`,
        image: { type: 'jpeg', quality: 0.98 },
        html2canvas: { scale: 2, useCORS: true, scrollY: 0 },
        jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' },
        pagebreak: { mode: ['avoid-all', 'css', 'legacy'] }
      };

      await html2pdf().set(opt).from(container).save();
      document.body.removeChild(container);
    } catch (err) {
      toast.error('PDF generation failed: ' + err.message);
    } finally {
      setPdfLoading(false);
    }
  };

  const availableTabs = [{ id: 'all', label: 'Full Report', icon: FileText }];
  if (report && !isGenerating && !error) {
    if (report.strategy_type === 'microservices') availableTabs.push({ id: 'cloud-diagram', label: 'Architecture', icon: Cloud });
    if (report.report_data?.layer_boundaries || report.report_data?.frontend_service) availableTabs.push({ id: 'mvc', label: 'MVC Boundaries', icon: Building2 });
    if (report.report_data?.backend_plan?.services || report.service_decomposition || report.report_data?.frontend_plan?.modules || report.report_data?.modules) availableTabs.push({ id: 'services', label: 'Services', icon: Boxes });
    if (report.report_data?.integration_strategy || report.report_data?.refactoring_plan) availableTabs.push({ id: 'refactor', label: 'Refactoring', icon: RefreshCw });
    if (report.strategy_type === 'lift_shift') availableTabs.push({ id: 'infrastructure', label: 'Infrastructure', icon: Cloud });
    if (report.migration_phases || report.risks) availableTabs.push({ id: 'plan', label: 'Phases & Risks', icon: MapIcon });
  }

  return (
    <div id="migration-report-view">
      <div className="pdf-cover-page">
        <h1 className="pdf-cover-title">Confidential Infrastructure Audit & Migration Strategy</h1>
        <div className="pdf-cover-subtitle">
          Project: {report.project_name || 'Enterprise'} | Strategy: {report.strategy_type === 'lift_shift' ? 'Lift & Shift' : 'Microservices'}
        </div>
        <div className="pdf-cover-meta">
          <strong>Prepared by:</strong> Principal Cloud Architect<br />
          <strong>Date Generated:</strong> {new Date().toLocaleDateString()}<br />
          <strong>CodeIntelis Enterprise Platform</strong>
        </div>
      </div>

      <div className="flex items-center justify-between border-b border-border pb-4">
        <div>
          <h1 className="m-0 flex items-center gap-2 text-2xl font-bold text-foreground">
            {report.strategy_type === 'lift_shift' ? <Cloud className="size-6 text-primary" /> : <Boxes className="size-6 text-primary" />}
            {report.strategy_type === 'lift_shift' ? 'Lift & Shift' : 'Microservices'} Migration Plan
          </h1>
          <StatusBadge
            status={report.status === 'completed' ? 'completed' : report.status === 'generating' ? 'analyzing' : 'failed'}
            label={report.status.toUpperCase()}
            className="mt-2"
          />
        </div>

        {report.status === 'completed' && (
          <Button
            data-html2canvas-ignore="true"
            onClick={downloadPDF}
            disabled={pdfLoading}
          >
            {pdfLoading ? <Loader2 className="size-4 animate-spin" /> : <Download className="size-4" />}
            {pdfLoading ? 'Generating Report...' : 'Download PDF'}
          </Button>
        )}
      </div>

      {isGenerating && (
        <Card className="mt-4">
          <CardContent className="py-10 text-center">
            <Spinner size="lg" text="Generating your migration plan... This may take a minute." />
          </CardContent>
        </Card>
      )}

      {report.report_data?.overview && (
        <Card className="mb-4 mt-4 border-l-4 border-l-primary">
          <CardContent>
            <div className="mb-3 flex items-center gap-2.5">
              <Newspaper className="size-6 text-primary" />
              <h2 className="m-0 text-xl font-semibold text-foreground">Executive Summary</h2>
            </div>
            <div
              className="text-[15px] leading-loose text-foreground [&_p]:my-2 [&_strong]:text-foreground"
              dangerouslySetInnerHTML={{ __html: marked(report.report_data.overview) }}
            />
          </CardContent>
        </Card>
      )}

      {report.report_data?.arch_classification && (() => {
        const cls = report.report_data.arch_classification;
        const typeMeta = {
          backend_only: { Icon: Cog, label: 'Backend-Only Application' },
          frontend_only: { Icon: Palette, label: 'Frontend-Only Application' },
          mvc: { Icon: Building2, label: 'MVC Full-Stack Monolith' },
        };
        const t = typeMeta[cls.classification] || typeMeta.backend_only;
        const Icon = t.Icon;
        return (
          <Card className="mb-2 mt-4 border-primary/30 bg-primary/5">
            <CardContent className="flex flex-wrap items-start gap-4">
              <div className="flex-1">
                <div className="mb-1.5 flex flex-wrap items-center gap-2.5">
                  <Icon className="size-5 text-primary" />
                  <span className="text-base font-bold text-primary">{t.label}</span>
                  <Badge variant="secondary">{cls.confidence?.toUpperCase() || 'HIGH'} CONFIDENCE</Badge>
                  <Badge variant="outline">Complexity: {cls.migration_complexity || '—'}</Badge>
                </div>
                <p className="m-0 text-[13px] leading-relaxed text-foreground">{cls.reasoning}</p>
                {cls.key_challenges?.length > 0 && (
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {cls.key_challenges.map((c, i) => (
                      <Badge key={i} variant="outline" className="gap-1"><Zap className="size-3" /> {c}</Badge>
                    ))}
                  </div>
                )}
              </div>
              <div className="flex gap-3">
                {cls.primary_language && <div className="text-center"><div className="text-lg font-bold text-primary">{cls.primary_language}</div><div className="text-[10px] uppercase text-muted-foreground">Language</div></div>}
                {cls.primary_framework && <div className="text-center"><div className="text-lg font-bold text-primary">{cls.primary_framework}</div><div className="text-[10px] uppercase text-muted-foreground">Framework</div></div>}
              </div>
            </CardContent>
          </Card>
        );
      })()}

      {report.report_data?.arch_classification?.is_legacy_tech && (() => {
        const cls = report.report_data.arch_classification;
        const upg = report.report_data?.tech_stack_upgrade;
        return (
          <Card className="mb-2 border-amber-500/30 bg-amber-500/5">
            <CardContent className="flex flex-wrap items-start gap-4">
              <div className="flex-[1_1_300px]">
                <div className="mb-1.5 flex items-center gap-2">
                  <AlertTriangle className="size-[18px] text-amber-500" />
                  <span className="text-sm font-bold text-amber-500">Legacy Technology Detected — Upgrade Recommended</span>
                </div>
                {cls.legacy_indicators?.length > 0 && (
                  <div className="mb-2 flex flex-wrap gap-1.5">
                    {cls.legacy_indicators.map((l, i) => (
                      <Badge key={i} variant="outline" className="gap-1 border-amber-500/25 text-amber-600 dark:text-amber-400">{l}</Badge>
                    ))}
                  </div>
                )}
                {upg?.reason && <p className="m-0 text-[13px] leading-relaxed text-muted-foreground">{upg.reason}</p>}
              </div>
              {upg && (
                <div className="flex flex-wrap items-center gap-3">
                  <div className="rounded-lg border border-border bg-muted px-3.5 py-2.5">
                    <div className="mb-1 text-[10px] uppercase tracking-wide text-muted-foreground">Current Stack</div>
                    <div className="font-mono text-[13px] text-amber-600 dark:text-amber-400">{upg.current || upg.current_backend}</div>
                    {upg.current_frontend && <div className="font-mono text-[13px] text-amber-600 dark:text-amber-400">{upg.current_frontend}</div>}
                  </div>
                  <div className="text-lg text-muted-foreground">→</div>
                  <div className="rounded-lg border border-chart-2/20 bg-chart-2/5 px-3.5 py-2.5">
                    <div className="mb-1 text-[10px] uppercase tracking-wide text-chart-2">Recommended</div>
                    <div className="font-mono text-[13px] text-chart-2">{upg.recommended || upg.recommended_backend}</div>
                    {upg.recommended_frontend && <div className="font-mono text-[13px] text-chart-2">{upg.recommended_frontend}</div>}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        );
      })()}

      <div className="mt-2 flex items-start gap-4">
        <div className="hide-in-pdf sticky top-[90px] flex w-[220px] shrink-0 flex-col gap-1.5">
          <div className="mb-2 pl-3 text-[11px] font-bold uppercase tracking-widest text-muted-foreground">Report Sections</div>
          {availableTabs.map(tab => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <Button
                key={tab.id}
                variant={active ? 'secondary' : 'ghost'}
                onClick={() => setActiveTab(tab.id)}
                className="justify-start"
              >
                <Icon className="size-4" />
                <span className="text-[13px]">{tab.label}</span>
              </Button>
            );
          })}
        </div>

        <div className="flex min-w-0 flex-1 flex-col gap-4">

          {(activeTab === 'all' || activeTab === 'arch') && report.report_data?.overall_data_flow_diagram && (
            <>
              <div className="flex items-center gap-2">
                <Globe className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Overall Architecture & Data Flow</h2>
              </div>
              <Card>
                <CardContent>
                  <MermaidInline chart={report.report_data.overall_data_flow_diagram} id="overall-flow" />
                </CardContent>
              </Card>
            </>
          )}

          {(activeTab === 'all' || activeTab === 'cloud-diagram') && report.strategy_type === 'microservices' && report.report_data && (
            <>
              <div className="flex items-center gap-2">
                <Cloud className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Enterprise Cloud Architecture</h2>
              </div>
              <div className="diagram-container overflow-hidden rounded-xl border border-border" style={{ background: '#0b0f19' }}>
                <React.Suspense fallback={
                  <div className="flex h-[400px] items-center justify-center text-muted-foreground">
                    <Loader2 className="mr-3 size-5 animate-spin" />
                    <span>Generating Dynamic Infrastructure Blueprint...</span>
                  </div>
                }>
                  <AzureArchitectureDiagram reportData={report} />
                </React.Suspense>
              </div>

              <div className="mt-6 flex items-center gap-2">
                <Shuffle className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">End-to-End Data Flow</h2>
              </div>
              <div className="diagram-container overflow-hidden rounded-xl border border-border" style={{ background: '#0b0f19' }}>
                <React.Suspense fallback={
                  <div className="flex h-[300px] items-center justify-center text-muted-foreground">
                    <Loader2 className="mr-3 size-5 animate-spin" />
                    <span>Building Data Flow Diagram...</span>
                  </div>
                }>
                  <DataFlowDiagram reportData={report} />
                </React.Suspense>
              </div>
            </>
          )}

          {(activeTab === 'all' || activeTab === 'mvc') && report.report_data?.arch_classification?.classification === 'mvc' && report.report_data?.layer_boundaries && (() => {
            const lb = report.report_data.layer_boundaries;
            const layers = [
              { key: 'presentation_layer', Icon: Palette, label: 'Presentation Layer' },
              { key: 'business_logic_layer', Icon: Cog, label: 'Business Logic Layer' },
              { key: 'data_layer', Icon: Database, label: 'Data Layer' },
            ];
            return (
              <>
                <div className="flex items-center gap-2">
                  <Building2 className="size-5 text-primary" />
                  <h2 className="m-0 text-xl font-semibold text-foreground">Layer Boundaries</h2>
                </div>
                <div className="grid grid-cols-[repeat(auto-fit,minmax(240px,1fr))] gap-4">
                  {layers.map(({ key, Icon, label }) => {
                    const layer = lb[key];
                    if (!layer) return null;
                    return (
                      <Card key={key}>
                        <CardContent>
                          <div className="mb-2.5 flex items-center gap-2">
                            <Icon className="size-[18px] text-primary" />
                            <span className="text-sm font-bold text-foreground">{label}</span>
                          </div>
                          <p className="mb-2 mt-0 text-xs leading-relaxed text-muted-foreground">{layer.separation_approach}</p>
                          {layer.current_files?.length > 0 && (
                            <div className="max-h-20 overflow-y-auto rounded-md bg-muted px-2 py-1.5 font-mono text-[11px] text-muted-foreground">
                              {layer.current_files.slice(0, 6).map((f, i) => <div key={i} className="flex items-center gap-1"><FileIcon className="size-3" /> {f}</div>)}
                              {layer.current_files.length > 6 && <div className="opacity-60">+{layer.current_files.length - 6} more</div>}
                            </div>
                          )}
                        </CardContent>
                      </Card>
                    );
                  })}
                </div>
              </>
            );
          })()}

          {(activeTab === 'all' || activeTab === 'mvc') && report.report_data?.arch_classification?.classification === 'mvc' && report.report_data?.frontend_service && (() => {
            const fe = report.report_data.frontend_service;
            const feAsService = {
              service_name: 'frontend-spa',
              responsibility: fe.overview,
              tech_stack: { language: 'TypeScript', framework: fe.framework, build_tool: fe.build_tool, styling: 'CSS Modules / Tailwind', justification: 'Single React SPA replacing all server-rendered views' },
              database: null,
              communication: { sync: ['REST via API Gateway'], async: [] },
              dependencies: [],
              source_files: fe.source_files || [],
              pages: fe.pages || [],
              implementation_steps: fe.implementation_steps || [],
              benefits: fe.benefits || [],
              risks: fe.risks || [],
              migration_order: fe.migration_order || 2,
            };
            return (
              <>
                <div className="flex items-center gap-2">
                  <Palette className="size-5 text-primary" />
                  <h2 className="m-0 text-xl font-semibold text-foreground">Frontend Service (React SPA)</h2>
                </div>
                <Card
                  onClick={() => setSelectedService(feAsService)}
                  className="cursor-pointer transition-all hover:-translate-y-0.5 hover:border-primary/50 hover:shadow-md"
                >
                  <CardContent>
                    <div className="mb-3 flex items-center justify-between">
                      <span className="flex items-center gap-1.5 font-semibold text-foreground"><Palette className="size-4" /> frontend-spa</span>
                      <Badge variant="secondary">Order #{fe.migration_order || 2}</Badge>
                    </div>
                    <p className="mb-3 text-[13px] leading-relaxed text-muted-foreground">{fe.overview}</p>
                    <div className="mb-2.5 flex flex-wrap gap-1.5">
                      {fe.framework && <Tag><Boxes className="size-3" /> {fe.framework}</Tag>}
                      {fe.build_tool && <Tag><Zap className="size-3" /> {fe.build_tool}</Tag>}
                      {fe.deployment_target && <Tag><Cloud className="size-3" /> {fe.deployment_target}</Tag>}
                    </div>
                    {fe.benefits?.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {fe.benefits.slice(0, 2).map((b, i) => <span key={i} className="flex items-center gap-1 text-[11px] text-chart-2"><CheckCircle2 className="size-3" /> {b}</span>)}
                      </div>
                    )}
                    <div className="mt-2.5 flex items-center gap-1 text-[11px] text-muted-foreground"><Search className="size-3" /> Click for full details</div>
                  </CardContent>
                </Card>
              </>
            );
          })()}

          {(activeTab === 'all' || activeTab === 'services') && (() => {
            const archType = report.report_data?.arch_classification?.classification;
            const mvcServices = archType === 'mvc' ? report.report_data?.backend_plan?.services : null;
            const services = mvcServices || report.service_decomposition;
            if (!services?.length) return null;
            const HeadIcon = archType === 'mvc' ? Cog : Boxes;
            return (
              <>
                <div className="flex items-center gap-2">
                  <HeadIcon className="size-5 text-primary" />
                  <h2 className="m-0 text-xl font-semibold text-foreground">{archType === 'mvc' ? 'Backend Microservices' : 'Service Decomposition'} ({services.length} services)</h2>
                </div>
                {report.report_data?.backend_plan?.overview && (
                  <Card>
                    <CardContent>
                      <p className="m-0 text-[13px] leading-relaxed text-foreground">
                        {report.report_data.backend_plan.overview}
                      </p>
                    </CardContent>
                  </Card>
                )}
                <div className="grid grid-cols-[repeat(auto-fill,minmax(280px,1fr))] gap-4">
                  {services.map((svc, i) => (
                    <Card key={i}
                      onClick={() => setSelectedService(svc)}
                      className="cursor-pointer transition-all hover:-translate-y-0.5 hover:border-primary/50 hover:shadow-md"
                    >
                      <CardContent>
                        <div className="mb-3 flex items-center justify-between">
                          <span className="font-semibold text-foreground">{svc.service_name}</span>
                          <Badge variant="secondary">#{svc.migration_order || i + 1}</Badge>
                        </div>
                        <p className="mb-3 text-[13px] leading-relaxed text-muted-foreground">{svc.responsibility}</p>
                        {svc.tech_stack && (
                          <div className="mb-2 flex flex-wrap gap-1.5">
                            {svc.tech_stack.language && <Tag><Wrench className="size-3" /> {svc.tech_stack.language}</Tag>}
                            {svc.tech_stack.framework && <Tag><Boxes className="size-3" /> {svc.tech_stack.framework}</Tag>}
                          </div>
                        )}
                        {svc.apis?.length > 0 && (
                          <div className="flex flex-wrap gap-1.5">
                            {svc.apis.slice(0, 3).map((api, j) => <Tag key={j}>{api.method} {api.path || api.endpoint}</Tag>)}
                            {svc.apis.length > 3 && <Tag className="opacity-60">+{svc.apis.length - 3} more</Tag>}
                          </div>
                        )}
                        {svc.database?.type && <div className="mt-2 text-[11px] uppercase text-muted-foreground">DB: {svc.database.type}</div>}
                        {svc.benefits?.length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-1">
                            {svc.benefits.slice(0, 2).map((b, i) => <span key={i} className="flex items-center gap-1 text-[11px] text-chart-2"><CheckCircle2 className="size-3" /> {b}</span>)}
                          </div>
                        )}
                        <div className="mt-2.5 flex items-center gap-1 text-[11px] text-muted-foreground"><Search className="size-3" /> Click for full details</div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              </>
            );
          })()}

          {(activeTab === 'all' || activeTab === 'services') && (() => {
            const archType = report.report_data?.arch_classification?.classification;
            const mods = archType === 'mvc'
              ? report.report_data?.frontend_plan?.modules
              : report.report_data?.modules;
            if (!mods?.length) return null;
            const fePlan = archType === 'mvc' ? report.report_data?.frontend_plan : report.report_data;
            return (
              <>
                <div className="flex items-center gap-2">
                  <Palette className="size-5 text-primary" />
                  <h2 className="m-0 text-xl font-semibold text-foreground">Frontend {archType === 'mvc' ? 'Micro-Frontend' : 'Module'} Plan ({mods.length} modules)</h2>
                </div>
                {fePlan?.overview && (
                  <Card>
                    <CardContent>
                      <p className="m-0 text-[13px] leading-relaxed text-foreground">{fePlan.overview}</p>
                    </CardContent>
                  </Card>
                )}
                {(fePlan?.modularization_strategy || fePlan?.integration_approach) && (
                  <div className="flex flex-wrap gap-2">
                    {fePlan.modularization_strategy && <Tag>Strategy: {fePlan.modularization_strategy}</Tag>}
                    {fePlan.integration_approach && <Tag>{fePlan.integration_approach}</Tag>}
                  </div>
                )}
                <div className="grid grid-cols-[repeat(auto-fill,minmax(280px,1fr))] gap-4">
                  {mods.map((mod, i) => (
                    <Card key={i}
                      onClick={() => setSelectedService({ ...mod, service_name: mod.module_name, responsibility: mod.responsibility, apis: mod.api_contracts?.map(a => ({ method: 'GET', path: a.endpoint, description: a.description })), source_files: mod.source_files || [] })}
                      className="cursor-pointer transition-all hover:-translate-y-0.5 hover:border-primary/50 hover:shadow-md"
                    >
                      <CardContent>
                        <div className="mb-3 flex items-center justify-between">
                          <span className="font-semibold text-foreground">{mod.module_name}</span>
                          <Badge variant="secondary">Module</Badge>
                        </div>
                        <p className="mb-3 text-[13px] leading-relaxed text-muted-foreground">{mod.responsibility}</p>
                        {mod.tech_stack && (
                          <div className="mb-2 flex flex-wrap gap-1.5">
                            {mod.tech_stack.framework && <Tag><Palette className="size-3" /> {mod.tech_stack.framework}</Tag>}
                            {mod.tech_stack.build_tool && <Tag><Zap className="size-3" /> {mod.tech_stack.build_tool}</Tag>}
                            {mod.tech_stack.styling && <Tag><Palette className="size-3" /> {mod.tech_stack.styling}</Tag>}
                          </div>
                        )}
                        {mod.routes?.length > 0 && <div className="flex flex-wrap gap-1.5">{mod.routes.map((r, j) => <Tag key={j} className="font-mono">{r}</Tag>)}</div>}
                        {mod.state_management && mod.state_management !== 'None' && <div className="mt-2 text-[11px] uppercase text-muted-foreground">State: {mod.state_management}</div>}
                        {mod.deployment_target && <div className="mt-1 text-[11px] uppercase text-muted-foreground">Deploy: {mod.deployment_target}</div>}
                        <div className="mt-2.5 flex items-center gap-1 text-[11px] text-muted-foreground"><Search className="size-3" /> Click for full details</div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              </>
            );
          })()}

          {selectedService && (
            <ServiceDetailModal service={selectedService} onClose={() => setSelectedService(null)} />
          )}

          {(activeTab === 'all' || activeTab === 'refactor') && report.report_data?.integration_strategy && (
            <>
              <div className="flex items-center gap-2">
                <RefreshCw className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Integration Strategy</h2>
              </div>
              <Card>
                <CardContent>
                  {Object.entries(report.report_data.integration_strategy).map(([key, val]) => (
                    <div key={key} className="flex items-start gap-4 border-b border-border py-2">
                      <span className="min-w-[200px] pt-0.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                        {key.replace(/_/g, ' ')}
                      </span>
                      <span className="text-[13px] leading-relaxed text-foreground">{val}</span>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </>
          )}

          {(activeTab === 'all' || activeTab === 'infrastructure') && report.strategy_type === 'lift_shift' && report.report_data?.compute_recommendation && (
            <>
              <div className="flex items-center gap-2">
                <Cloud className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Compute & Infrastructure</h2>
              </div>
              <div className="grid grid-cols-[repeat(auto-fit,minmax(300px,1fr))] gap-4">
                <Card>
                  <CardContent>
                    <div className="mb-2 text-[13px] uppercase tracking-wide text-primary">Primary Target</div>
                    <div className="mb-1 text-lg font-bold text-foreground">{report.report_data.compute_recommendation.primary}</div>
                    <div className="mb-3 text-xs text-muted-foreground">SKU: {report.report_data.compute_recommendation.sku}</div>
                    <p className="m-0 text-[13px] leading-relaxed text-foreground">{report.report_data.compute_recommendation.justification}</p>
                  </CardContent>
                </Card>

                {report.report_data?.containerization && (
                  <Card>
                    <CardContent>
                      <div className="mb-2 text-[13px] uppercase tracking-wide text-primary">Containerization</div>
                      <div className="mb-1 text-lg font-bold text-foreground">{report.report_data.containerization.strategy}</div>
                      <div className="mb-3 font-mono text-xs text-muted-foreground">Base: {report.report_data.containerization.base_image}</div>
                      {report.report_data.containerization.required_changes?.length > 0 && (
                        <ul className="m-0 list-disc pl-4">
                          {report.report_data.containerization.required_changes.map((c, i) => (
                            <li key={i} className="py-0.5 text-xs text-foreground">{c}</li>
                          ))}
                        </ul>
                      )}
                    </CardContent>
                  </Card>
                )}

                {report.report_data?.database_migration && (
                  <Card>
                    <CardContent>
                      <div className="mb-2 text-[13px] uppercase tracking-wide text-chart-2">Database Migration</div>
                      <div className="mb-1 text-lg font-bold text-foreground">{report.report_data.database_migration.target}</div>
                      <div className="mb-2 text-xs text-muted-foreground">Tool: {report.report_data.database_migration.migration_tool}</div>
                      <div className="flex items-center gap-2">
                        <Badge variant="secondary">{report.report_data.database_migration.strategy}</Badge>
                        <span className="flex items-center gap-1 text-xs text-muted-foreground"><Clock className="size-3" /> {report.report_data.database_migration.estimated_downtime}</span>
                      </div>
                    </CardContent>
                  </Card>
                )}

                {report.report_data?.networking && (
                  <Card>
                    <CardContent>
                      <div className="mb-2 text-[13px] uppercase tracking-wide text-amber-500">Networking</div>
                      <div className="mb-1 text-lg font-bold text-foreground">{report.report_data.networking.load_balancer}</div>
                      <div className="text-xs text-muted-foreground">VNet Required: {report.report_data.networking.vnet_required ? 'Yes' : 'No'}</div>
                      <div className="text-xs text-muted-foreground">DNS: {report.report_data.networking.dns}</div>
                      <div className="text-xs text-muted-foreground">SSL: {report.report_data.networking.ssl}</div>
                    </CardContent>
                  </Card>
                )}
              </div>
            </>
          )}

          {(activeTab === 'all' || activeTab === 'infrastructure') && report.strategy_type === 'lift_shift' && report.deployment_plan?.length > 0 && (
            <>
              <div className="flex items-center gap-2">
                <Rocket className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Deployment Plan</h2>
              </div>
              <Card>
                <CardContent>
                  {report.deployment_plan.map((step, i) => (
                    <div key={i} className={cn('flex gap-4 py-4', i !== report.deployment_plan.length - 1 && 'border-b border-border')}>
                      <div className="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary/10 font-bold text-primary">
                        {step.order || i + 1}
                      </div>
                      <div className="flex-1">
                        <div className="mb-1.5 flex justify-between">
                          <h3 className="m-0 text-[15px] font-semibold text-foreground">{step.phase}</h3>
                          {step.duration && <span className="flex items-center gap-1 rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground"><Clock className="size-3" /> {step.duration}</span>}
                        </div>
                        {step.tasks?.length > 0 && (
                          <ul className="m-0 mb-2 list-disc pl-[18px]">
                            {step.tasks.map((task, j) => (
                              <li key={j} className="py-0.5 text-[13px] text-foreground">{task}</li>
                            ))}
                          </ul>
                        )}
                        {step.dependencies?.length > 0 && (
                          <div className="flex items-center gap-1 text-xs text-amber-500"><AlertTriangle className="size-3" /> Requires: {step.dependencies.join(', ')}</div>
                        )}
                      </div>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </>
          )}

          {(activeTab === 'all' || activeTab === 'infrastructure') && report.strategy_type === 'microservices' && report.report_data?.infrastructure && (
            <>
              <div className="flex items-center gap-2">
                <Wrench className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Target Infrastructure Specifications</h2>
              </div>
              <Card>
                <CardContent className="grid grid-cols-[repeat(auto-fit,minmax(300px,1fr))] gap-4">
                  {Object.entries(report.report_data.infrastructure).map(([key, val]) => (
                    <div key={key} className="rounded-lg border border-border bg-muted p-3.5">
                      <div className="mb-1 text-[10px] uppercase tracking-wide text-muted-foreground">{key.replace(/_/g, ' ')}</div>
                      <div className="text-[13px] font-bold text-foreground">{val}</div>
                    </div>
                  ))}
                  {report.report_data?.deployment?.aks_config && (
                    <div className="col-span-full rounded-lg border border-primary/20 bg-primary/5 p-3.5">
                      <div className="mb-1 text-[10px] uppercase tracking-wide text-primary">AKS Configuration</div>
                      <div className="flex flex-wrap gap-4">
                        {Object.entries(report.report_data.deployment.aks_config).map(([k, v]) => (
                          <div key={k} className="text-xs text-foreground">
                            <strong>{k.replace(/_/g, ' ')}:</strong> {Array.isArray(v) ? v.join(', ') : v}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            </>
          )}

          {(activeTab === 'all' || activeTab === 'plan') && (report.report_data?.security || report.report_data?.monitoring) && (
            <>
              <div className="flex items-center gap-2">
                <ShieldCheck className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Security & Observability Architecture</h2>
              </div>
              <div className="grid grid-cols-2 gap-4">
                {report.report_data?.security && (
                  <Card>
                    <CardContent>
                      <h3 className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-destructive"><Lock className="size-4" /> Security Model</h3>
                      {Object.entries(report.report_data.security).map(([k, v]) => (
                        <div key={k} className="mb-2.5">
                          <div className="text-[10px] uppercase text-muted-foreground">{k.replace(/_/g, ' ')}</div>
                          <div className="text-xs text-foreground">{Array.isArray(v) ? v.join(', ') : v}</div>
                        </div>
                      ))}
                    </CardContent>
                  </Card>
                )}
                {report.report_data?.monitoring && (
                  <Card>
                    <CardContent>
                      <h3 className="mb-3 flex items-center gap-1.5 text-sm font-semibold text-primary"><BarChart3 className="size-4" /> Monitoring & Observability</h3>
                      {Object.entries(report.report_data.monitoring).map(([k, v]) => (
                        <div key={k} className="mb-2.5">
                          <div className="text-[10px] uppercase text-muted-foreground">{k.replace(/_/g, ' ')}</div>
                          <div className="text-xs text-foreground">{Array.isArray(v) ? v.join(', ') : v}</div>
                        </div>
                      ))}
                    </CardContent>
                  </Card>
                )}
              </div>
            </>
          )}

          {(activeTab === 'all' || activeTab === 'refactor') && report.report_data?.refactoring_plan?.length > 0 && (
            <>
              <div className="flex items-center gap-2">
                <Hammer className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Refactoring Plan</h2>
              </div>
              <Card>
                <CardContent className="overflow-x-auto">
                  <table className="w-full border-collapse text-[13px]">
                    <thead>
                      <tr className="border-b border-border">
                        {['Component', 'Layer', 'Issue', 'Recommended Change', 'Effort', 'Priority'].map(h => (
                          <th key={h} className="whitespace-nowrap px-3 py-2 text-left text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {report.report_data.refactoring_plan.map((item, i) => {
                        const priorityVariant = { critical: 'destructive', high: 'secondary', medium: 'secondary', low: 'outline' };
                        const effortVariant = { high: 'secondary', medium: 'secondary', low: 'outline' };
                        return (
                          <tr key={i} className="border-b border-border align-top">
                            <td className="px-3 py-2.5 font-mono text-xs text-primary">{item.component || item.component_or_file || '—'}</td>
                            <td className="px-3 py-2.5 text-[11px] text-muted-foreground">{item.layer || '—'}</td>
                            <td className="px-3 py-2.5 leading-relaxed text-foreground">{item.issue}</td>
                            <td className="px-3 py-2.5 leading-relaxed text-foreground">{item.recommended_change || item.change}</td>
                            <td className="px-3 py-2.5">
                              {item.effort ? <Badge variant={effortVariant[item.effort.toLowerCase()] || 'outline'}>{item.effort.toUpperCase()}</Badge> : '—'}
                            </td>
                            <td className="px-3 py-2.5">
                              {item.priority ? <Badge variant={priorityVariant[item.priority.toLowerCase()] || 'outline'}>{item.priority.toUpperCase()}</Badge> : '—'}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </CardContent>
              </Card>
            </>
          )}

          {(activeTab === 'all' || activeTab === 'infrastructure') && report.strategy_type === 'lift_shift' && report.report_data?.code_changes?.length > 0 && (
            <>
              <div className="flex items-center gap-2">
                <Wrench className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Required Code Changes</h2>
              </div>
              <Card>
                <CardContent className="overflow-x-auto">
                  <table className="w-full border-collapse text-[13px]">
                    <thead>
                      <tr className="border-b border-border">
                        <th className="px-3 py-2 text-left text-muted-foreground">Priority</th>
                        <th className="px-3 py-2 text-left text-muted-foreground">Target File</th>
                        <th className="px-3 py-2 text-left text-muted-foreground">Required Change</th>
                      </tr>
                    </thead>
                    <tbody>
                      {report.report_data.code_changes.map((item, i) => {
                        const priorityVariant = { required: 'destructive', recommended: 'secondary', optional: 'outline' };
                        return (
                          <tr key={i} className="border-b border-border align-top">
                            <td className="px-3 py-2.5">
                              <Badge variant={priorityVariant[item.priority?.toLowerCase()] || 'outline'}>
                                {item.priority?.toUpperCase()}
                              </Badge>
                            </td>
                            <td className="px-3 py-2.5 font-mono text-xs text-primary">{item.file}</td>
                            <td className="px-3 py-2.5 leading-relaxed text-foreground">{item.change}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </CardContent>
              </Card>
            </>
          )}

          {(activeTab === 'all' || activeTab === 'plan') && report.migration_phases?.length > 0 && (
            <>
              <div className="flex items-center gap-2">
                <MapIcon className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Migration Phases</h2>
              </div>
              <Card>
                <CardContent>
                  {report.migration_phases.map((phase, i) => (
                    <div key={i} className="border-b border-border py-4">
                      <div className="mb-2.5 flex items-center justify-between">
                        <strong className="text-[15px] text-foreground">Phase {phase.phase || i + 1}: {phase.name}</strong>
                        <div className="flex gap-1.5">
                          {phase.focus && <Badge variant="secondary">{phase.focus}</Badge>}
                        </div>
                      </div>
                      {phase.deliverables?.length > 0 && (
                        <div className="mb-2">
                          <div className="mb-1 text-[11px] uppercase text-muted-foreground">Deliverables</div>
                          <ul className="m-0 list-disc pl-[18px]">
                            {phase.deliverables.map((d, j) => <li key={j} className="py-0.5 text-[13px] text-foreground">{d}</li>)}
                          </ul>
                        </div>
                      )}
                      {(phase.services_to_extract || phase.modules_to_extract)?.length > 0 && (
                        <div className="mb-2 flex flex-wrap gap-1.5">
                          {(phase.services_to_extract || phase.modules_to_extract).map((s, j) => <Tag key={j}>{s}</Tag>)}
                        </div>
                      )}
                      {phase.milestones?.length > 0 && (
                        <ul className="m-0 list-disc pl-[18px]">
                          {phase.milestones.map((m, j) => <li key={j} className="py-0.5 text-[13px] text-foreground">{m}</li>)}
                        </ul>
                      )}
                      {phase.risks?.length > 0 && (
                        <div className="mt-2">
                          {phase.risks.map((r, j) => <div key={j} className="flex items-center gap-1 py-0.5 text-xs text-amber-500"><Zap className="size-3" /> {r}</div>)}
                        </div>
                      )}
                      {phase.rollback_strategy && (
                        <div className="mt-1.5 flex items-center gap-1 text-xs text-chart-2"><ShieldCheck className="size-3" /> Rollback: {phase.rollback_strategy}</div>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>
            </>
          )}

          {(activeTab === 'all' || activeTab === 'plan') && report.risks?.length > 0 && (
            <>
              <div className="flex items-center gap-2">
                <AlertTriangle className="size-5 text-primary" />
                <h2 className="m-0 text-xl font-semibold text-foreground">Risks &amp; Mitigations</h2>
              </div>
              <Card>
                <CardContent>
                  {report.risks.map((risk, i) => {
                    const isObj = typeof risk === 'object';
                    const probVariant = { low: 'outline', medium: 'secondary', high: 'secondary' };
                    const impVariant = { low: 'outline', medium: 'secondary', high: 'destructive', critical: 'destructive' };
                    return (
                      <div key={i} className="border-b border-border py-3">
                        <div className="flex items-start gap-2.5">
                          <div className="flex-1">
                            <strong className="text-sm text-foreground">
                              {isObj ? (risk.risk || risk.title) : risk}
                            </strong>
                            {isObj && (
                              <div className="mt-1 flex gap-1.5">
                                {risk.probability && <Badge variant={probVariant[risk.probability] || 'outline'}>Prob: {risk.probability}</Badge>}
                                {risk.impact && <Badge variant={impVariant[risk.impact] || 'outline'}>Impact: {risk.impact}</Badge>}
                              </div>
                            )}
                            {isObj && risk.mitigation && (
                              <p className="mb-0 mt-1.5 flex items-center gap-1 text-xs leading-relaxed text-chart-2"><Lightbulb className="size-3" /> {risk.mitigation}</p>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </CardContent>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
