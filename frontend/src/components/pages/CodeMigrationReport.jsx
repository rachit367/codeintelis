import React, { useState, useEffect } from 'react';
import { toast } from 'sonner';
import {
  ArrowRight,
  ChevronDown,
  ChevronRight,
  Download,
  FileCode,
  Check,
  X,
  AlertTriangle,
  Info,
} from 'lucide-react';

import { getCodeMigrationReport, downloadCodeMigration } from '../../services/api';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import Spinner from '@/components/ui/spinner';
import PageHeader from '@/components/ui/page-header';
import StatusBadge from '@/components/ui/status-badge';
import { cn } from '@/lib/utils';

const SEVERITY_META = {
  error: { variant: 'destructive', Icon: X },
  warning: { variant: 'secondary', Icon: AlertTriangle },
  info: { variant: 'outline', Icon: Info },
};

export default function CodeMigrationReport({ projectId }) {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeFileTab, setActiveFileTab] = useState(0);
  const [expandedSections, setExpandedSections] = useState({
    sourceAnalysis: false,
    migratedFiles: true,
    validation: true,
    testResults: true,
  });
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function fetchReport() {
      setLoading(true);
      setError('');
      try {
        const data = await getCodeMigrationReport(projectId);
        if (!cancelled) setReport(data);
      } catch (err) {
        if (!cancelled) setError(err.message || 'Failed to load migration report');
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    fetchReport();
    return () => { cancelled = true; };
  }, [projectId]);

  const toggleSection = (key) => {
    setExpandedSections((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleDownload = async () => {
    setDownloading(true);
    try {
      const blob = await downloadCodeMigration(projectId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `code-migration-${projectId}.zip`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(err.message || 'Download failed');
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return (
      <div className="py-16">
        <Spinner size="lg" text="Loading migration report..." />
      </div>
    );
  }

  if (error && !report) {
    return (
      <div className="py-8">
        <Card className="border-destructive/40">
          <CardContent className="text-destructive flex items-center gap-2 text-sm">
            <AlertTriangle className="size-4 shrink-0" />
            <span>{error}</span>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (!report) return null;

  const {
    source_language,
    target_language,
    status,
    step_timings,
    source_analysis,
    migrated_files,
    validation_report,
    test_report: test_results,
  } = report;

  const files = migrated_files || [];
  const validationIssues = validation_report?.issues || [];
  const tests = test_results?.test_cases || [];
  const passCount = test_results?.passed ?? tests.filter((t) => t.passed).length;
  const failCount = test_results?.failed ?? tests.filter((t) => !t.passed).length;
  const totalTests = test_results?.total ?? tests.length;

  const activeFile = files[activeFileTab];

  return (
    <div id="code-migration-report-view" className="space-y-6">
      <PageHeader
        title="Migration Results"
        subtitle={
          <>
            Detailed report of your code migration from{' '}
            <strong className="text-foreground">{source_language || 'Unknown'}</strong> to{' '}
            <strong className="text-foreground">{target_language || 'Unknown'}</strong>.
          </>
        }
        actions={
          <Button onClick={handleDownload} disabled={downloading}>
            {downloading ? (
              <>
                <Spinner size="sm" className="py-0" />
                Preparing Download...
              </>
            ) : (
              <>
                <Download className="size-4" />
                Download Migrated Code
              </>
            )}
          </Button>
        }
      />

      <Card>
        <CardContent className="flex flex-wrap items-center gap-x-8 gap-y-4">
          <div className="flex flex-col gap-1">
            <span className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
              Source
            </span>
            <span className="text-foreground text-sm font-semibold">
              {source_language || '—'}
            </span>
          </div>
          <ArrowRight className="text-muted-foreground size-4" />
          <div className="flex flex-col gap-1">
            <span className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
              Target
            </span>
            <span className="text-foreground text-sm font-semibold">
              {target_language || '—'}
            </span>
          </div>
          <Separator orientation="vertical" className="h-10" />
          <div className="flex flex-col gap-1">
            <span className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
              Status
            </span>
            <StatusBadge status={status} label={status ? status.toUpperCase() : '—'} />
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
              Files
            </span>
            <span className="text-foreground text-sm font-semibold">{files.length}</span>
          </div>
          {totalTests > 0 && (
            <div className="flex flex-col gap-1">
              <span className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
                Tests
              </span>
              <span className="text-foreground text-sm font-semibold">
                <span className="text-chart-2">{passCount}</span>
                {' / '}
                <span className="text-destructive">{failCount > 0 ? failCount : 0}</span>
                <span className="text-muted-foreground"> of {totalTests}</span>
              </span>
            </div>
          )}
        </CardContent>
      </Card>

      {step_timings && Object.keys(step_timings).length > 0 && (
        <div className="flex flex-wrap gap-2">
          {Object.entries(step_timings).map(([step, duration]) => (
            <Badge key={step} variant="outline" className="gap-1.5 py-1">
              <span className="text-muted-foreground">{step}</span>
              <span className="text-foreground font-semibold">
                {typeof duration === 'number' ? `${duration.toFixed(1)}s` : duration}
              </span>
            </Badge>
          ))}
        </div>
      )}

      {source_analysis && (
        <Card>
          <CardHeader>
            <button
              type="button"
              className="flex w-full items-center gap-2 text-left"
              onClick={() => toggleSection('sourceAnalysis')}
            >
              {expandedSections.sourceAnalysis ? (
                <ChevronDown className="text-muted-foreground size-4" />
              ) : (
                <ChevronRight className="text-muted-foreground size-4" />
              )}
              <CardTitle className="text-base">Source Analysis</CardTitle>
            </button>
          </CardHeader>
          {expandedSections.sourceAnalysis && (
            <CardContent className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {source_analysis.summary && (
                  <div className="bg-muted rounded-lg p-4 sm:col-span-2 lg:col-span-4">
                    <h4 className="text-muted-foreground mb-1 text-xs font-medium tracking-wide uppercase">
                      Summary
                    </h4>
                    <p className="text-foreground text-sm leading-relaxed">
                      {source_analysis.summary}
                    </p>
                  </div>
                )}
                {source_analysis.file_count != null && (
                  <div className="bg-muted flex flex-col gap-1 rounded-lg p-4">
                    <span className="text-foreground text-2xl font-semibold">
                      {source_analysis.file_count}
                    </span>
                    <span className="text-muted-foreground text-xs">Source Files</span>
                  </div>
                )}
                {source_analysis.total_lines != null && (
                  <div className="bg-muted flex flex-col gap-1 rounded-lg p-4">
                    <span className="text-foreground text-2xl font-semibold">
                      {source_analysis.total_lines.toLocaleString()}
                    </span>
                    <span className="text-muted-foreground text-xs">Lines of Code</span>
                  </div>
                )}
                {source_analysis.complexity_score != null && (
                  <div className="bg-muted flex flex-col gap-1 rounded-lg p-4">
                    <span className="text-foreground text-2xl font-semibold">
                      {source_analysis.complexity_score}
                    </span>
                    <span className="text-muted-foreground text-xs">Complexity Score</span>
                  </div>
                )}
              </div>
              {source_analysis.patterns && source_analysis.patterns.length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
                    Detected Patterns
                  </h4>
                  <div className="flex flex-wrap gap-2">
                    {source_analysis.patterns.map((p, i) => (
                      <Badge key={i} variant="secondary">{p}</Badge>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          )}
        </Card>
      )}

      {files.length > 0 && (
        <Card>
          <CardHeader>
            <button
              type="button"
              className="flex w-full items-center gap-2 text-left"
              onClick={() => toggleSection('migratedFiles')}
            >
              {expandedSections.migratedFiles ? (
                <ChevronDown className="text-muted-foreground size-4" />
              ) : (
                <ChevronRight className="text-muted-foreground size-4" />
              )}
              <CardTitle className="text-base">Migrated Files</CardTitle>
              <Badge variant="secondary" className="ml-1">{files.length}</Badge>
            </button>
          </CardHeader>
          {expandedSections.migratedFiles && (
            <CardContent className="space-y-3">
              <div className="flex flex-wrap gap-1.5">
                {files.map((file, idx) => (
                  <Button
                    key={idx}
                    type="button"
                    variant={activeFileTab === idx ? 'secondary' : 'ghost'}
                    size="sm"
                    className="font-mono text-xs"
                    onClick={() => setActiveFileTab(idx)}
                  >
                    <FileCode className="size-3.5" />
                    {file.filename || file.path || `File ${idx + 1}`}
                  </Button>
                ))}
              </div>
              <div className="bg-muted overflow-hidden rounded-lg border">
                <div className="border-border flex items-center justify-between gap-2 border-b px-4 py-2">
                  <span className="text-foreground font-mono text-xs">
                    {activeFile?.filename || activeFile?.path || ''}
                  </span>
                  {activeFile?.language && (
                    <Badge variant="outline" className="font-mono text-[10px] uppercase">
                      {activeFile.language}
                    </Badge>
                  )}
                </div>
                <pre className="text-foreground max-h-[480px] overflow-auto p-4 text-xs leading-relaxed">
                  <code>
                    {activeFile?.content || activeFile?.code || '// No content available'}
                  </code>
                </pre>
              </div>
            </CardContent>
          )}
        </Card>
      )}

      {validationIssues.length > 0 && (
        <Card>
          <CardHeader>
            <button
              type="button"
              className="flex w-full items-center gap-2 text-left"
              onClick={() => toggleSection('validation')}
            >
              {expandedSections.validation ? (
                <ChevronDown className="text-muted-foreground size-4" />
              ) : (
                <ChevronRight className="text-muted-foreground size-4" />
              )}
              <CardTitle className="text-base">Validation Report</CardTitle>
              <Badge variant="secondary" className="ml-1">
                {validationIssues.length} issues
              </Badge>
            </button>
          </CardHeader>
          {expandedSections.validation && (
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-border text-muted-foreground border-b text-left text-xs uppercase">
                      <th className="px-3 py-2 font-medium">Severity</th>
                      <th className="px-3 py-2 font-medium">File</th>
                      <th className="px-3 py-2 font-medium">Line</th>
                      <th className="px-3 py-2 font-medium">Message</th>
                    </tr>
                  </thead>
                  <tbody>
                    {validationIssues.map((issue, idx) => {
                      const meta = SEVERITY_META[issue.severity] || SEVERITY_META.info;
                      const SevIcon = meta.Icon;
                      return (
                        <tr key={idx} className="border-border/60 border-b last:border-0">
                          <td className="px-3 py-2">
                            <Badge variant={meta.variant} className="gap-1">
                              <SevIcon className="size-3" />
                              {issue.severity}
                            </Badge>
                          </td>
                          <td className="text-muted-foreground px-3 py-2 font-mono text-xs">
                            {issue.file || '—'}
                          </td>
                          <td className="text-muted-foreground px-3 py-2 font-mono text-xs">
                            {issue.line ?? '—'}
                          </td>
                          <td className="text-foreground px-3 py-2">{issue.message || '—'}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </CardContent>
          )}
        </Card>
      )}

      {tests.length > 0 && (
        <Card>
          <CardHeader>
            <button
              type="button"
              className="flex w-full items-center gap-2 text-left"
              onClick={() => toggleSection('testResults')}
            >
              {expandedSections.testResults ? (
                <ChevronDown className="text-muted-foreground size-4" />
              ) : (
                <ChevronRight className="text-muted-foreground size-4" />
              )}
              <CardTitle className="text-base">Test Results</CardTitle>
              <Badge variant="secondary" className="ml-1">
                {passCount} passed, {failCount} failed
              </Badge>
            </button>
          </CardHeader>
          {expandedSections.testResults && (
            <CardContent className="space-y-4">
              <div className="grid grid-cols-3 gap-3">
                <div className="bg-muted flex flex-col items-center gap-1 rounded-lg p-4">
                  <span className="text-chart-2 text-2xl font-semibold">{passCount}</span>
                  <span className="text-muted-foreground text-xs">Passed</span>
                </div>
                <div className="bg-muted flex flex-col items-center gap-1 rounded-lg p-4">
                  <span className="text-destructive text-2xl font-semibold">{failCount}</span>
                  <span className="text-muted-foreground text-xs">Failed</span>
                </div>
                <div className="bg-muted flex flex-col items-center gap-1 rounded-lg p-4">
                  <span className="text-foreground text-2xl font-semibold">{totalTests}</span>
                  <span className="text-muted-foreground text-xs">Total</span>
                </div>
              </div>
              <div className="space-y-2">
                {tests.map((tc, idx) => (
                  <div
                    key={idx}
                    className={cn(
                      'flex items-center gap-3 rounded-lg border p-3',
                      tc.passed
                        ? 'border-chart-2/30 bg-chart-2/5'
                        : 'border-destructive/30 bg-destructive/5'
                    )}
                  >
                    {tc.passed ? (
                      <Check className="text-chart-2 size-4 shrink-0" />
                    ) : (
                      <X className="text-destructive size-4 shrink-0" />
                    )}
                    <div className="flex min-w-0 flex-1 flex-col">
                      <span className="text-foreground text-sm font-medium">
                        {tc.name || `Test ${idx + 1}`}
                      </span>
                      {tc.message && (
                        <span className="text-muted-foreground text-xs">{tc.message}</span>
                      )}
                    </div>
                    {tc.duration != null && (
                      <span className="text-muted-foreground shrink-0 font-mono text-xs">
                        {tc.duration}ms
                      </span>
                    )}
                  </div>
                ))}
              </div>
            </CardContent>
          )}
        </Card>
      )}

      <div className="flex justify-center pt-2">
        <Button size="lg" onClick={handleDownload} disabled={downloading}>
          {downloading ? (
            <>
              <Spinner size="sm" className="py-0" />
              Preparing Download...
            </>
          ) : (
            <>
              <Download className="size-4" />
              Download Migrated Code
            </>
          )}
        </Button>
      </div>
    </div>
  );
}
