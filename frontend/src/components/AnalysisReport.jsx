import React, { useState, useEffect, useRef, Suspense } from 'react';
import html2pdf from 'html2pdf.js';
import { marked } from 'marked';
import mermaid from 'mermaid';
import { toast } from 'sonner';
import {
  Rocket,
  BarChart3,
  Download,
  Loader2,
  Folder,
  FolderOpen,
  FileCode,
  FileText,
  LayoutGrid,
  Wrench,
  Building2,
  Package,
  GitBranch,
  Plug,
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  Lightbulb,
  Languages,
  Settings2,
  Plus,
  Minus,
  Sparkles,
  Search,
} from 'lucide-react';
import { getAnalysisReport, generatePdfReport, getFileContent } from '../services/api';
import CodeExplanationModal from './CodeExplanationModal';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import StatusBadge from '@/components/ui/status-badge';
import Spinner from '@/components/ui/spinner';
import { cn } from '@/lib/utils';

const DependencyGalaxyViewer = React.lazy(() => import('./DependencyGalaxy'));

function buildTree(paths) {
  const root = {};
  for (const p of paths) {
    const parts = p.replace(/\\/g, '/').split('/');
    let node = root;
    for (const part of parts) {
      if (!node[part]) node[part] = {};
      node = node[part];
    }
  }
  return root;
}

function TreeItem({ name, children, path, depth = 0, onSelect, activePath }) {
  const hasChildren = children && Object.keys(children).length > 0;
  const [open, setOpen] = useState(depth < 1);
  const isFile = !hasChildren;
  const indent = depth * 12;
  const currentPath = path ? `${path}/${name}` : name;
  const isActive = activePath === currentPath;

  return (
    <div>
      <div
        className={cn(
          'flex items-center gap-2 rounded-md py-1 pr-2 text-sm cursor-pointer transition-colors hover:bg-accent hover:text-accent-foreground',
          isActive
            ? 'bg-accent text-accent-foreground font-medium'
            : 'text-muted-foreground'
        )}
        onClick={() => {
          if (isFile) onSelect(currentPath);
          else setOpen(!open);
        }}
        style={{ paddingLeft: 12 + indent }}
      >
        <span className="shrink-0 text-muted-foreground">
          {isFile ? (
            <FileCode className="size-3.5" />
          ) : open ? (
            <FolderOpen className="size-3.5" />
          ) : (
            <Folder className="size-3.5" />
          )}
        </span>
        <span className="truncate">{name}</span>
      </div>
      {!isFile && open && Object.entries(children).map(([childName, childChildren]) => (
        <TreeItem
          key={childName}
          name={childName}
          children={childChildren}
          path={currentPath}
          depth={depth + 1}
          onSelect={onSelect}
          activePath={activePath}
        />
      ))}
    </div>
  );
}

function ArchitectureFileTree({ files, onSelect, activePath }) {
  const tree = buildTree(files);
  return (
    <div className="flex flex-col gap-0.5">
      {Object.entries(tree).map(([name, children]) => (
        <TreeItem
          key={name}
          name={name}
          children={children}
          depth={0}
          onSelect={onSelect}
          activePath={activePath}
        />
      ))}
    </div>
  );
}

const LANGUAGE_COLORS = {
  Java: '#b07219',
  JavaScript: '#f1e05a',
  TypeScript: '#3178c6',
  Python: '#3572A5',
  HTML: '#e34c26',
  CSS: '#563d7c',
  SCSS: '#c6538c',
  SQL: '#e38c00',
  YAML: '#cb171e',
  XML: '#0060ac',
  JSON: '#292929',
  Markdown: '#083fa1',
  C: '#555555',
  'C++': '#f34b7d',
  'C#': '#178600',
  PHP: '#4F5D95',
  Go: '#00ADD8',
  Rust: '#dea584',
  Swift: '#F05138',
  Kotlin: '#A97BFF',
};

function LanguagePieChart({ languages }) {
  if (!languages) return null;
  const entries = Object.entries(languages).sort((a, b) => b[1] - a[1]);
  const total = entries.reduce((sum, e) => sum + e[1], 0);
  let cumulativePercent = 0;

  function getCoordinatesForPercent(percent) {
    const x = Math.cos(2 * Math.PI * percent);
    const y = Math.sin(2 * Math.PI * percent);
    return [x, y];
  }

  return (
    <div className="relative my-5 flex justify-center">
      <svg viewBox="-1.1 -1.1 2.2 2.2" style={{ width: 160, height: 160, transform: 'rotate(-90deg)' }}>
        {entries.map(([lang, count]) => {
          const percent = count / total;
          if (percent === 0) return null;
          const [startX, startY] = getCoordinatesForPercent(cumulativePercent);
          cumulativePercent += percent;
          const [endX, endY] = getCoordinatesForPercent(cumulativePercent);
          const largeArcFlag = percent > 0.5 ? 1 : 0;
          const color = LANGUAGE_COLORS[lang] || '#666';
          if (percent >= 0.999) return <circle key={lang} cx="0" cy="0" r="1" fill={color} />;
          const pathData = [`M ${startX} ${startY}`, `A 1 1 0 ${largeArcFlag} 1 ${endX} ${endY}`, 'L 0 0'].join(' ');
          return <path key={lang} d={pathData} fill={color} />;
        })}
        <circle cx="0" cy="0" r="0.65" className="fill-card" />
      </svg>
      <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', textAlign: 'center' }}>
      </div>
    </div>
  );
}

function LanguageBarChart({ languages }) {
  if (!languages) return null;
  const entries = Object.entries(languages).sort((a, b) => b[1] - a[1]);
  const totalCount = entries.reduce((sum, e) => sum + e[1], 0);
  const maxCount = Math.max(...entries.map(e => e[1]));

  return (
    <div className="flex flex-col gap-2.5 py-2.5">
      {entries.map(([lang, count]) => {
        const percentage = (count / totalCount) * 100;
        const width = (count / maxCount) * 100;
        const color = LANGUAGE_COLORS[lang] || '#666';
        return (
          <div key={lang} className="flex items-center gap-3">
            <div className="w-[90px] text-right text-xs font-semibold text-muted-foreground">{lang}</div>
            <div className="h-2 flex-1 overflow-hidden rounded bg-muted">
              <div style={{ width: `${width}%`, height: '100%', background: color, borderRadius: 4, boxShadow: `0 0 8px ${color}33` }} />
            </div>
            <div className="w-[100px] text-[11px] text-muted-foreground">{count} files ({Math.round(percentage)}%)</div>
          </div>
        );
      })}
    </div>
  );
}

function sanitizeMermaid(raw) {
  let s = raw.trim();
  if (s.startsWith('```')) {
    s = s.replace(/^```(?:mermaid)?\s*\n?/, '').replace(/\n?```\s*$/, '');
  }
  s = s.replace(/^(graph\s+(?:LR|TD|TB|RL|BT))/m, (match) => match.replace('graph', 'flowchart'));

  const lines = s.split('\n');
  const processed = lines.map((line) => {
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
  });
  return processed.join('\n');
}

function DataFlowDiagram({ diagram }) {
  const ref = useRef(null);
  const [svg, setSvg] = useState('');
  const [err, setErr] = useState(false);

  useEffect(() => {
    if (!diagram || !ref.current) return;
    const id = `dfd-${Math.random().toString(36).slice(2)}`;
    const sanitized = sanitizeMermaid(diagram);
    try {
      mermaid.initialize({ startOnLoad: false, theme: 'dark', securityLevel: 'loose' });
      mermaid.render(id, sanitized).then(({ svg: rendered }) => {
        setSvg(rendered);
      }).catch((e) => {
        console.warn('Mermaid render failed:', e, '\nDiagram:', sanitized);
        setErr(true);
      });
    } catch (e) {
      console.warn('Mermaid init error:', e);
      setErr(true);
    }
  }, [diagram]);

  if (err) {
    return (
      <pre className="overflow-x-auto whitespace-pre-wrap text-xs text-muted-foreground">
        {diagram}
      </pre>
    );
  }
  if (!svg) return <div ref={ref} className="min-h-[60px] text-[13px] text-muted-foreground">Rendering diagram...</div>;
  return (
    <div
      className="overflow-x-auto py-2 text-center"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}

function SectionHeader({ icon: Icon, children }) {
  return (
    <div className="mb-3 flex items-center gap-2">
      {Icon && <Icon className="size-5 text-muted-foreground" />}
      <h2 className="text-lg font-semibold tracking-tight text-foreground">{children}</h2>
    </div>
  );
}

export default function AnalysisReport({ projectId, onSelectMigration, onViewMigration, onCodeMigrate }) {

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [expandedFiles, setExpandedFiles] = useState(new Set());
  const [expandedApiRows, setExpandedApiRows] = useState(new Set());
  const [polling, setPolling] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [explainingEntity, setExplainingEntity] = useState(null);
  const [activeTab, setActiveTab] = useState('all');
  const [selectedFilePath, setSelectedFilePath] = useState(null);
  const [selectedFileContent, setSelectedFileContent] = useState('');
  const [showGalaxy, setShowGalaxy] = useState(false);
  const [fileLoading, setFileLoading] = useState(false);

  useEffect(() => {
    if (selectedFilePath) {
      fetchFileContent(selectedFilePath);
    }
  }, [selectedFilePath]);

  const fetchFileContent = async (path) => {
    setFileLoading(true);
    try {
      const data = await getFileContent(projectId, path);
      setSelectedFileContent(data.content);
    } catch (e) {
      console.error(e);
      setSelectedFileContent('// Failed to load file content');
    } finally {
      setFileLoading(false);
    }
  };

  useEffect(() => {
    loadReport();
  }, [projectId]);

  const loadReport = async () => {
    try {
      const data = await getAnalysisReport(projectId);
      setReport(data);

      if (data.status === 'analyzing') {
        setPolling(true);
        setTimeout(loadReport, 5000);
      } else {
        setPolling(false);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const toggleFile = (idx) => {
    setExpandedFiles((prev) => {
      const next = new Set(prev);
      next.has(idx) ? next.delete(idx) : next.add(idx);
      return next;
    });
  };

  const toggleApiRow = (idx) => {
    setExpandedApiRows((prev) => {
      const next = new Set(prev);
      next.has(idx) ? next.delete(idx) : next.add(idx);
      return next;
    });
  };

  if (loading) {
    return (
      <div id="analysis-loading">
        <Spinner size="lg" text="Loading analysis report..." />
      </div>
    );
  }

  if (error) {
    return (
      <Card className="border-destructive/50">
        <CardContent className="flex items-center gap-2 py-4 text-destructive">
          <AlertTriangle className="size-4 shrink-0" />
          <span className="text-sm">{error}</span>
        </CardContent>
      </Card>
    );
  }
  if (!report) {
    return (
      <Card className="border-destructive/50">
        <CardContent className="flex items-center gap-2 py-4 text-destructive">
          <AlertTriangle className="size-4 shrink-0" />
          <span className="text-sm">No report found</span>
        </CardContent>
      </Card>
    );
  }

  const isAnalyzing = report.status === 'analyzing';

  const downloadPDF = async () => {
    setPdfLoading(true);
    try {
      const res = await generatePdfReport(projectId, 'analysis');
      const htmlContent = marked.parse(res.markdown);

      const container = document.createElement('div');
      container.id = 'pdf-render-container';
      container.innerHTML = `
        <div style="font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #1a1a2e; padding: 40px; line-height: 1.7; max-width: 210mm;">
          <div style="border-bottom: 3px solid #396aff; padding-bottom: 20px; margin-bottom: 30px;">
            <h1 style="font-size: 28px; font-weight: 800; color: #1a1a2e; margin: 0;">Technical Infrastructure Audit Report</h1>
            <p style="color: #64748b; margin-top: 8px; font-size: 14px;">
              Project: <strong>${res.project_name}</strong> | Generated: ${new Date().toLocaleDateString()} | CodeIntelis Enterprise Platform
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

      const opt = {
        margin: 10,
        filename: `Analysis_Report_${res.project_name || projectId}.pdf`,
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

  const navItems = [
    { id: 'all', label: 'Full Report', icon: LayoutGrid, show: true },
    { id: 'tech-stack', label: 'Tech Stack', icon: Wrench, show: !!report.languages },
    { id: 'architecture', label: 'Architecture', icon: Building2, show: !!report.architecture_summary },
    { id: 'dependencies', label: 'Dependencies', icon: Package, show: report.architecture_summary?.third_party_dependencies?.length > 0 },
    { id: 'data-flow', label: 'Data Flow', icon: GitBranch, show: !!report.architecture_summary?.data_flow_diagram },
    { id: 'api', label: 'API Endpoints', icon: Plug, show: report.architecture_summary?.api_endpoints?.length > 0 },
    { id: 'risks', label: 'Risks', icon: ShieldCheck, show: report.risk_assessment?.length > 0 },
    { id: 'files', label: 'File Breakdown', icon: Folder, show: true },
  ];

  return (
    <div id="analysis-report-view">
      <div className="pdf-cover-page">
        <h1 className="pdf-cover-title">Confidential Infrastructure Audit & Analysis</h1>
        <div className="pdf-cover-subtitle">Project: {report.project_name}</div>
        <div className="pdf-cover-meta">
          <strong>Prepared by:</strong> Principal Cloud Architect<br />
          <strong>Date Generated:</strong> {new Date().toLocaleDateString()}<br />
          <strong>CodeIntelis Enterprise Platform</strong>
        </div>
      </div>

      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-2">
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Analysis Report</h1>
          <p className="text-sm text-muted-foreground">
            {report.project_name}
          </p>
          <StatusBadge status={report.status} className="gap-1">
            {isAnalyzing && <Loader2 className="size-3 animate-spin" />}
            {report.status.toUpperCase()}
          </StatusBadge>
        </div>

        {report.status !== 'analyzing' && (
          <div className="flex flex-wrap items-center gap-3">
            {(report.status === 'analyzed' || report.status === 'migrating' || report.status === 'completed') && (
              report.status === 'analyzed' ? (
                <Button
                  id="proceed-to-migration-btn"
                  onClick={() => onSelectMigration && onSelectMigration(projectId)}
                >
                  <Rocket className="size-4" /> Proceed to Migration Planning
                </Button>
              ) : (
                <Button
                  id="view-migration-btn"
                  onClick={() => onViewMigration && onViewMigration(projectId)}
                >
                  <BarChart3 className="size-4" /> View Migration Plan
                </Button>
              )
            )}
            {(report.status === 'analyzed' || report.status === 'completed') && onCodeMigrate && (
              <Button
                variant="outline"
                onClick={() => onCodeMigrate(projectId)}
              >
                Code Migrate
              </Button>
            )}
            <Button
              data-html2canvas-ignore="true"
              variant="outline"
              onClick={downloadPDF}
              disabled={pdfLoading}
            >
              {pdfLoading ? (
                <>
                  <Loader2 className="size-4 animate-spin" /> Generating Report...
                </>
              ) : (
                <>
                  <Download className="size-4" /> Download PDF
                </>
              )}
            </Button>
          </div>
        )}
      </div>

      {isAnalyzing && (
        <Card className="mt-4">
          <CardContent className="py-6">
            <Spinner text="Analysis in progress... This page auto-refreshes every 5 seconds." />
          </CardContent>
        </Card>
      )}

      <div className="mt-2 flex items-start gap-4">

        <div className="sticky top-5 flex w-60 shrink-0 flex-col gap-1.5">
          <div className="mb-2 pl-3 text-[11px] font-extrabold uppercase tracking-[0.08em] text-muted-foreground">
            Report Sections
          </div>

          {navItems.filter((item) => item.show).map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={cn(
                  'flex items-center gap-2.5 rounded-md px-3.5 py-2.5 text-left text-sm transition-colors',
                  active
                    ? 'bg-accent font-medium text-accent-foreground'
                    : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'
                )}
              >
                <Icon className="size-4 shrink-0" /> {item.label}
              </button>
            );
          })}
        </div>

        <div className="flex min-w-0 flex-1 flex-col gap-4">

          {activeTab === 'all' && (() => {
            const totalFunctions = (report.file_analyses || []).reduce((sum, f) => sum + (f.functions?.length || 0), 0);
            const totalClasses = (report.file_analyses || []).reduce((sum, f) => sum + (f.classes?.length || 0), 0);
            const depCount = report.architecture_summary?.third_party_dependencies?.length || 0;
            const apiCount = report.architecture_summary?.api_endpoints?.length || 0;
            const riskCount = report.risk_assessment?.length || 0;
            const criticalRisks = (report.risk_assessment || []).filter(r => r.severity === 'critical' || r.severity === 'high').length;
            const archPattern = report.architecture_summary?.architecture_pattern || null;
            const primaryLang = report.languages
              ? Object.entries(report.languages).sort((a, b) => b[1] - a[1])[0]
              : null;

            const stats = [
              { value: report.file_count, label: 'Files Analyzed' },
              { value: report.languages ? Object.keys(report.languages).length : 0, label: 'Languages' },
              { value: report.frameworks?.detected?.length || 0, label: 'Frameworks' },
              { value: totalFunctions, label: 'Functions' },
              { value: totalClasses, label: 'Classes' },
              { value: depCount, label: 'Dependencies' },
              { value: apiCount, label: 'API Endpoints' },
              { value: riskCount, label: 'Risks Found', danger: criticalRisks > 0 },
            ];

            return (
              <>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {stats.map((s) => (
                    <Card key={s.label} className="gap-1 py-4">
                      <CardContent className="px-4">
                        <div className={cn('text-2xl font-semibold', s.danger ? 'text-destructive' : 'text-foreground')}>
                          {s.value}
                        </div>
                        <div className="mt-1 text-xs text-muted-foreground">{s.label}</div>
                      </CardContent>
                    </Card>
                  ))}
                </div>

                <Card className="border-l-[3px] border-l-primary py-5">
                  <CardContent className="px-6">
                    <div className="mb-3 flex items-center gap-2">
                      <Lightbulb className="size-4 text-primary" />
                      <h3 className="text-[15px] font-bold text-foreground">Key Insights</h3>
                    </div>
                    <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                      {primaryLang && (
                        <div className="flex items-start gap-2.5 rounded-lg bg-muted px-3 py-2.5">
                          <Languages className="size-4 shrink-0 text-primary" />
                          <div>
                            <div className="text-[13px] font-semibold text-foreground">Primary Language: {primaryLang[0]}</div>
                            <div className="mt-0.5 text-xs text-muted-foreground">
                              {primaryLang[1]} files ({Math.round((primaryLang[1] / report.file_count) * 100)}% of codebase)
                            </div>
                          </div>
                        </div>
                      )}
                      {archPattern && (
                        <div className="flex items-start gap-2.5 rounded-lg bg-muted px-3 py-2.5">
                          <Building2 className="size-4 shrink-0 text-primary" />
                          <div>
                            <div className="text-[13px] font-semibold text-foreground">Architecture: {archPattern}</div>
                            <div className="mt-0.5 text-xs text-muted-foreground">
                              {report.architecture_summary?.layers?.length || 0} layers identified
                            </div>
                          </div>
                        </div>
                      )}
                      {depCount > 0 && (
                        <div className="flex items-start gap-2.5 rounded-lg bg-muted px-3 py-2.5">
                          <Package className="size-4 shrink-0 text-primary" />
                          <div>
                            <div className="text-[13px] font-semibold text-foreground">{depCount} External Dependencies</div>
                            <div className="mt-0.5 text-xs text-muted-foreground">
                              {(() => {
                                const categories = {};
                                (report.architecture_summary.third_party_dependencies || []).forEach(d => {
                                  const cat = d.category || 'Other';
                                  categories[cat] = (categories[cat] || 0) + 1;
                                });
                                const top = Object.entries(categories).sort((a, b) => b[1] - a[1]).slice(0, 3);
                                return top.map(([cat, count]) => `${cat} (${count})`).join(', ');
                              })()}
                            </div>
                          </div>
                        </div>
                      )}
                      {riskCount > 0 && (
                        <div className={cn('flex items-start gap-2.5 rounded-lg px-3 py-2.5', criticalRisks > 0 ? 'bg-destructive/10' : 'bg-muted')}>
                          {criticalRisks > 0
                            ? <ShieldAlert className="size-4 shrink-0 text-destructive" />
                            : <ShieldCheck className="size-4 shrink-0 text-primary" />}
                          <div>
                            <div className={cn('text-[13px] font-semibold', criticalRisks > 0 ? 'text-destructive' : 'text-foreground')}>
                              {criticalRisks > 0 ? `${criticalRisks} High/Critical Risk${criticalRisks > 1 ? 's' : ''}` : `${riskCount} Risk${riskCount > 1 ? 's' : ''} Identified`}
                            </div>
                            <div className="mt-0.5 text-xs text-muted-foreground">
                              {criticalRisks > 0
                                ? `${riskCount - criticalRisks} additional lower-severity findings`
                                : 'No critical or high severity issues detected'}
                            </div>
                          </div>
                        </div>
                      )}
                      {apiCount > 0 && (
                        <div className="flex items-start gap-2.5 rounded-lg bg-muted px-3 py-2.5">
                          <Plug className="size-4 shrink-0 text-primary" />
                          <div>
                            <div className="text-[13px] font-semibold text-foreground">{apiCount} API Endpoints</div>
                            <div className="mt-0.5 text-xs text-muted-foreground">
                              {(() => {
                                const methods = {};
                                (report.architecture_summary.api_endpoints || []).forEach(ep => {
                                  methods[ep.method] = (methods[ep.method] || 0) + 1;
                                });
                                return Object.entries(methods).map(([m, c]) => `${m}: ${c}`).join(' · ');
                              })()}
                            </div>
                          </div>
                        </div>
                      )}
                      {totalFunctions > 0 && (
                        <div className="flex items-start gap-2.5 rounded-lg bg-muted px-3 py-2.5">
                          <Settings2 className="size-4 shrink-0 text-primary" />
                          <div>
                            <div className="text-[13px] font-semibold text-foreground">{totalFunctions} Functions · {totalClasses} Classes</div>
                            <div className="mt-0.5 text-xs text-muted-foreground">
                              Avg {report.file_count > 0 ? (totalFunctions / report.file_count).toFixed(1) : 0} functions per file
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>
              </>
            );
          })()}

          {(activeTab === 'all' || activeTab === 'tech-stack') && report.languages && (
            <div id="section-tech-stack">
              <SectionHeader icon={Wrench}>Tech Stack Detected</SectionHeader>
              <Card>
                <CardContent className="space-y-6 px-6">
                  <div>
                    <h4 className="mb-2 text-sm font-semibold text-foreground">Language Distribution</h4>
                    <div className="grid grid-cols-1 items-center gap-8 md:grid-cols-[1fr_2fr]">
                      <LanguagePieChart languages={report.languages} />
                      <LanguageBarChart languages={report.languages} />
                    </div>
                  </div>
                  {report.frameworks?.detected?.length > 0 && (
                    <div>
                      <h4 className="mb-2 text-sm font-semibold text-foreground">Frameworks</h4>
                      <div className="flex flex-wrap gap-2">
                        {report.frameworks.detected.map((fw) => (
                          <Badge key={fw} variant="secondary">{fw}</Badge>
                        ))}
                      </div>
                    </div>
                  )}
                  {report.entry_points?.length > 0 && (
                    <div>
                      <h4 className="mb-2 text-sm font-semibold text-foreground">Entry Points</h4>
                      <div className="flex flex-wrap gap-2">
                        {report.entry_points.map((ep) => (
                          <Badge key={ep} variant="secondary">{ep}</Badge>
                        ))}
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          )}

          {(activeTab === 'all' || activeTab === 'architecture') && report.architecture_summary && (
            <div id="section-arch">
              <SectionHeader icon={Building2}>Code Architecture Summary</SectionHeader>
              <Card>
                <CardContent className="space-y-4 px-6">
                  <p className="text-sm leading-relaxed text-muted-foreground">
                    <strong className="text-foreground">Pattern:</strong>{' '}
                    {report.architecture_summary.architecture_pattern || 'Unknown'}
                  </p>
                  {report.architecture_summary.layers?.map((layer, i) => (
                    <div key={i}>
                      <h4 className="mb-1 text-sm font-semibold text-foreground">{layer.name}</h4>
                      <p className="text-[13px] text-muted-foreground">
                        {layer.description}
                      </p>
                      {layer.files?.length > 0 && (
                        <ArchitectureFileTree
                          files={layer.files.slice(0, 30)}
                          onSelect={(path) => {
                            setSelectedFilePath(path);
                            setActiveTab('files');
                          }}
                          activePath={selectedFilePath}
                        />
                      )}
                    </div>
                  ))}
                  {report.architecture_summary.bottlenecks?.length > 0 && (
                    <div>
                      <h4 className="mb-1 flex items-center gap-1.5 text-sm font-semibold text-foreground">
                        <AlertTriangle className="size-4 text-chart-4" /> Bottlenecks
                      </h4>
                      {report.architecture_summary.bottlenecks.map((b, i) => (
                        <div key={i} className="flex items-center gap-2 py-1">
                          <Badge variant={b.severity === 'critical' ? 'destructive' : 'secondary'}>
                            {b.severity}
                          </Badge>
                          <span className="text-sm text-muted-foreground">
                            {b.description}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          )}

          {(activeTab === 'all' || activeTab === 'dependencies') && report.architecture_summary?.third_party_dependencies?.length > 0 && (
            <div id="section-deps">
              <div className="mb-3 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Package className="size-5 text-muted-foreground" />
                  <h2 className="text-lg font-semibold tracking-tight text-foreground">Third-Party Dependencies</h2>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowGalaxy(true)}
                >
                  <Sparkles className="size-4" /> View 3D Galaxy
                </Button>
              </div>
              <Card>
                <CardContent className="overflow-x-auto px-6">
                  <table className="w-full border-collapse text-[13px]">
                    <thead>
                      <tr className="border-b border-border">
                        {['Package', 'Category', 'Version', 'Purpose'].map(h => (
                          <th key={h} className="whitespace-nowrap px-3 py-2 text-left font-semibold text-muted-foreground">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {report.architecture_summary.third_party_dependencies.map((dep, i) => (
                        <tr key={i} className="border-b border-border">
                          <td className="px-3 py-2 font-mono font-semibold text-primary">{dep.name}</td>
                          <td className="px-3 py-2">
                            <Badge variant="secondary" className="whitespace-nowrap">{dep.category}</Badge>
                          </td>
                          <td className="px-3 py-2 font-mono text-xs text-muted-foreground">{dep.version || '—'}</td>
                          <td className="px-3 py-2 leading-relaxed text-muted-foreground">{dep.purpose}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </CardContent>
              </Card>
            </div>
          )}

          {(activeTab === 'all' || activeTab === 'data-flow') && report.architecture_summary?.data_flow_diagram && (
            <div id="section-data-flow">
              <SectionHeader icon={GitBranch}>Data Flow Diagram</SectionHeader>
              <Card>
                <CardContent className="px-6">
                  <DataFlowDiagram diagram={report.architecture_summary.data_flow_diagram} />
                </CardContent>
              </Card>
            </div>
          )}

          {(activeTab === 'all' || activeTab === 'api') && report.architecture_summary?.api_endpoints?.length > 0 && (
            <div id="section-api">
              <SectionHeader icon={Plug}>API Endpoint Documentation</SectionHeader>
              <Card>
                <CardContent className="overflow-x-auto px-6">
                  <table className="w-full border-collapse text-[13px]">
                    <thead>
                      <tr className="border-b border-border">
                        {['Method', 'Endpoint', 'Description', 'Inputs', 'Output'].map(h => (
                          <th key={h} className="whitespace-nowrap px-3 py-2 text-left font-semibold text-muted-foreground">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {report.architecture_summary.api_endpoints.map((ep, i) => {
                        const methodVariant = {
                          GET: 'secondary', POST: 'default', PUT: 'secondary', DELETE: 'destructive', PATCH: 'secondary',
                        }[ep.method] || 'outline';
                        return (
                          <React.Fragment key={i}>
                            <tr className={cn('align-top', !expandedApiRows.has(i) && 'border-b border-border')}>
                              <td className="px-3 py-2.5">
                                <Badge variant={methodVariant} className="font-mono tracking-wide">{ep.method}</Badge>
                              </td>
                              <td className="whitespace-nowrap px-3 py-2.5 font-mono text-xs text-primary">{ep.endpoint}</td>
                              <td className="px-3 py-2.5 leading-relaxed text-muted-foreground">
                                {ep.description}
                                {ep.flow_diagram && (
                                  <div className="mt-2">
                                    <Button
                                      variant={expandedApiRows.has(i) ? 'secondary' : 'outline'}
                                      size="sm"
                                      onClick={() => toggleApiRow(i)}
                                    >
                                      {expandedApiRows.has(i) ? <Minus className="size-3.5" /> : <Plus className="size-3.5" />} Flow Diagram
                                    </Button>
                                  </div>
                                )}
                              </td>
                              <td className="px-3 py-2.5 text-xs leading-relaxed text-muted-foreground">{ep.inputs}</td>
                              <td className="px-3 py-2.5 text-xs leading-relaxed text-muted-foreground">{ep.output}</td>
                            </tr>
                            {expandedApiRows.has(i) && ep.flow_diagram && (
                              <tr className="bg-muted">
                                <td colSpan="5" className="border-b border-border px-5 py-4">
                                  <div className="mb-2 text-xs uppercase tracking-wide text-muted-foreground">
                                    Route Lifecycle Diagram
                                  </div>
                                  <DataFlowDiagram diagram={ep.flow_diagram} />
                                </td>
                              </tr>
                            )}
                          </React.Fragment>
                        );
                      })}
                    </tbody>
                  </table>
                </CardContent>
              </Card>
            </div>
          )}

          {(activeTab === 'all' || activeTab === 'risks') && report.risk_assessment?.length > 0 && (
            <div id="section-risks">
              <SectionHeader icon={ShieldCheck}>Risk Assessment</SectionHeader>
              <Card>
                <CardContent className="px-6">
                  {report.risk_assessment.map((risk, i) => (
                    <div key={i} className="border-b border-border py-3 last:border-b-0">
                      <div className="mb-1 flex items-center gap-2">
                        <Badge variant={risk.severity === 'critical' || risk.severity === 'high' ? 'destructive' : 'secondary'}>
                          {risk.severity}
                        </Badge>
                        <strong className="text-sm text-foreground">{risk.title}</strong>
                      </div>
                      <p className="my-1 text-[13px] text-muted-foreground">
                        {risk.description}
                      </p>
                      <p className="flex items-center gap-1.5 text-xs text-chart-2">
                        <Lightbulb className="size-3.5" /> {risk.mitigation}
                      </p>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>
          )}

          {(activeTab === 'all' || activeTab === 'files') && (
            <div id="section-files">
              <SectionHeader icon={Folder}>File Explorer</SectionHeader>

              <Card className="overflow-hidden py-0">
                <div className="flex min-h-[480px] flex-col md:flex-row">
                  <div className="w-full shrink-0 border-b border-border md:w-[260px] md:border-b-0 md:border-r">
                    <div className="border-b border-border px-3 py-2 text-[11px] font-bold uppercase tracking-[0.08em] text-muted-foreground">
                      Explorer
                    </div>
                    <div className="max-h-[480px] overflow-auto p-2">
                      <ArchitectureFileTree
                        files={(report.file_analyses || []).map(f => f.file_path)}
                        onSelect={setSelectedFilePath}
                        activePath={selectedFilePath}
                      />
                    </div>
                  </div>

                  <div className="flex min-w-0 flex-1 flex-col">
                    <div className="flex h-9 items-center border-b border-border bg-muted/50 px-2">
                      {selectedFilePath && (
                        <div className="rounded-md bg-background px-3 py-1 text-xs text-foreground">
                          {selectedFilePath.split('/').pop()}
                        </div>
                      )}
                    </div>

                    <div className="flex flex-1 flex-col">
                      {!selectedFilePath ? (
                        <div className="flex flex-1 flex-col items-center justify-center gap-2 py-16 text-muted-foreground">
                          <FileText className="size-8 opacity-40" />
                          <span className="text-sm">Select a file to view code and analysis</span>
                        </div>
                      ) : (
                        <>
                          <div className="overflow-auto">
                            {fileLoading ? (
                              <div className="flex items-center gap-2 p-5 text-sm text-muted-foreground">
                                <Loader2 className="size-3.5 animate-spin" /> Loading code...
                              </div>
                            ) : selectedFileContent ? (
                              <SyntaxHighlighter
                                language={selectedFilePath.split('.').pop()}
                                style={vscDarkPlus}
                                customStyle={{ margin: 0, fontSize: '12px' }}
                                showLineNumbers
                              >
                                {selectedFileContent}
                              </SyntaxHighlighter>
                            ) : (
                              <div className="p-5 text-sm text-muted-foreground">No content available for this file.</div>
                            )}
                          </div>

                          <div className="border-t border-border p-4">
                            <div className="mb-2.5 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[0.08em] text-muted-foreground">
                              <Search className="size-3.5" /> Analysis
                            </div>
                            {(() => {
                              const fa = (report.file_analyses || []).find(f => f.file_path.replace(/\\/g, '/') === selectedFilePath.replace(/\\/g, '/'));
                              if (!fa) return <div className="text-[13px] text-muted-foreground">No analysis available for this file.</div>;
                              return (
                                <div>
                                  <p className="mt-0 text-[13px] leading-relaxed text-muted-foreground">{fa.summary}</p>

                                  {fa.functions?.length > 0 && (
                                    <div className="mt-2.5">
                                      <h4 className="mb-1.5 text-xs font-semibold text-foreground">Functions ({fa.functions.length})</h4>
                                      <div className="flex flex-wrap gap-2">
                                        {fa.functions.map((fn, i) => (
                                          <button
                                            key={i}
                                            className="inline-flex items-center gap-1 rounded-md border border-border bg-muted px-2 py-0.5 text-xs text-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
                                            onClick={() => setExplainingEntity({ filePath: fa.file_path, type: 'function', name: fn.name })}
                                            title={fn.purpose || `Click to explain ${fn.name}`}
                                          >
                                            {fn.name}()
                                            {fn.complexity && fn.complexity !== 'low' && (
                                              <span className={cn(
                                                'rounded-sm px-1 py-px text-[9px]',
                                                fn.complexity === 'high' ? 'bg-destructive/15 text-destructive' : 'bg-chart-4/15 text-chart-4'
                                              )}>
                                                {fn.complexity}
                                              </span>
                                            )}
                                          </button>
                                        ))}
                                      </div>
                                    </div>
                                  )}

                                  {fa.classes?.length > 0 && (
                                    <div className="mt-2.5">
                                      <h4 className="mb-1.5 text-xs font-semibold text-foreground">Classes ({fa.classes.length})</h4>
                                      <div className="flex flex-wrap gap-2">
                                        {fa.classes.map((cls, i) => (
                                          <button
                                            key={i}
                                            className="inline-flex items-center gap-1 rounded-md border border-border bg-muted px-2 py-0.5 text-xs text-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
                                            onClick={() => setExplainingEntity({ filePath: fa.file_path, type: 'class', name: cls.name })}
                                            title={cls.purpose || `Click to explain ${cls.name}`}
                                          >
                                            {cls.name}
                                            {cls.methods?.length > 0 && (
                                              <span className="text-[9px] text-muted-foreground">
                                                ({cls.methods.length} methods)
                                              </span>
                                            )}
                                          </button>
                                        ))}
                                      </div>
                                    </div>
                                  )}

                                  {fa.dependencies && (fa.dependencies.internal?.length > 0 || fa.dependencies.external?.length > 0) && (
                                    <div className="mt-2.5">
                                      <h4 className="mb-1.5 text-xs font-semibold text-foreground">Dependencies</h4>
                                      <div className="flex flex-wrap gap-4 text-xs">
                                        {fa.dependencies.internal?.length > 0 && (
                                          <div>
                                            <span className="text-muted-foreground">Internal: </span>
                                            <span className="text-primary">{fa.dependencies.internal.join(', ')}</span>
                                          </div>
                                        )}
                                        {fa.dependencies.external?.length > 0 && (
                                          <div>
                                            <span className="text-muted-foreground">External: </span>
                                            <span className="text-chart-4">{fa.dependencies.external.join(', ')}</span>
                                          </div>
                                        )}
                                      </div>
                                    </div>
                                  )}

                                  {fa.risks?.length > 0 && (
                                    <div className="mt-2.5">
                                      <h4 className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold text-foreground">
                                        <AlertTriangle className="size-3.5 text-chart-4" /> Risks ({fa.risks.length})
                                      </h4>
                                      {fa.risks.map((r, i) => <p key={i} className="my-0.5 text-[13px] text-chart-4">• {r}</p>)}
                                    </div>
                                  )}
                                </div>
                              );
                            })()}
                          </div>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              </Card>
            </div>
          )}
        </div>
      </div>

      {explainingEntity && (
        <CodeExplanationModal
          projectId={projectId}
          filePath={explainingEntity.filePath}
          entityType={explainingEntity.type}
          entityName={explainingEntity.name}
          onClose={() => setExplainingEntity(null)}
        />
      )}

      {showGalaxy && report?.architecture_summary?.third_party_dependencies && (
        <Suspense fallback={<div style={{ position: 'fixed', inset: 0, background: '#050505', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'white' }}>Initializing 3D Engine...</div>}>
          <DependencyGalaxyViewer
            dependencies={report.architecture_summary.third_party_dependencies}
            fileAnalyses={report.file_analyses || []}
            onClose={() => setShowGalaxy(false)}
          />
        </Suspense>
      )}
    </div>
  );
}
