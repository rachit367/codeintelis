import React, { useState, useEffect, useCallback } from 'react';
import { toast } from 'sonner';
import {
  Search,
  RefreshCw,
  CheckCircle2,
  FlaskConical,
  Package,
  Check,
  Loader2,
  CircleDot,
  X,
  ArrowRight,
} from 'lucide-react';

import { getCodeMigrationStatus } from '../../services/api';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import StatusBadge from '@/components/ui/status-badge';
import { cn } from '@/lib/utils';

const PIPELINE_STEPS = [
  {
    label: 'Understanding',
    description: 'Analyzing source code structure, dependencies, and patterns',
    icon: Search,
  },
  {
    label: 'Migrating',
    description: 'Translating code to target language with idiomatic patterns',
    icon: RefreshCw,
  },
  {
    label: 'Validating',
    description: 'Checking correctness, type safety, and API compatibility',
    icon: CheckCircle2,
  },
  {
    label: 'Testing',
    description: 'Generating and running test suites against migrated code',
    icon: FlaskConical,
  },
  {
    label: 'Packaging',
    description: 'Bundling output with build configs, docs, and dependency manifests',
    icon: Package,
  },
];

export default function CodeMigrationPipeline({ projectId, onViewReport }) {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState('');
  const [polling, setPolling] = useState(true);

  const fetchStatus = useCallback(async () => {
    try {
      const data = await getCodeMigrationStatus(projectId);
      setStatus(data);

      if (data.status === 'completed' || data.status === 'failed') {
        setPolling(false);
      }
      if (data.status === 'failed' && (data.error_details || data.error)) {
        const msg = data.error_details || data.error;
        setError(msg);
        toast.error(msg);
      }
    } catch (err) {
      const msg = err.message || 'Failed to fetch migration status';
      setError(msg);
      toast.error(msg);
      setPolling(false);
    }
  }, [projectId]);

  useEffect(() => {
    fetchStatus();

    if (!polling) return;
    const interval = setInterval(() => {
      fetchStatus();
    }, 4000);

    return () => clearInterval(interval);
  }, [fetchStatus, polling]);

  const currentStep = status?.current_step ?? -1;
  const isCompleted = status?.status === 'completed';
  const isFailed = status?.status === 'failed';
  const failedStep = isFailed ? currentStep : -1;

  return (
    <div id="code-migration-pipeline-view" className="space-y-8">
      <div className="space-y-2">
        <div className="text-muted-foreground flex items-center gap-2 text-sm font-medium">
          <span className="intelligence-pulse" />
          <span>Code Migration Pipeline</span>
        </div>
        <h1 className="text-2xl font-semibold tracking-tight">
          {isCompleted
            ? 'Migration Complete'
            : isFailed
            ? 'Migration Failed'
            : 'Migration In Progress'}
        </h1>
        <p className="text-muted-foreground max-w-2xl text-sm">
          {isCompleted
            ? 'Your code has been successfully migrated. Review the results below.'
            : isFailed
            ? 'An error occurred during the migration pipeline.'
            : 'The migration engine is processing your codebase through each stage.'}
        </p>
      </div>

      {status && (
        <div className="flex flex-wrap items-center gap-3">
          {status.source_language && (
            <Card className="flex flex-row items-center gap-2 px-4 py-2.5">
              <span className="text-muted-foreground text-xs">Source</span>
              <span className="text-sm font-medium">{status.source_language}</span>
            </Card>
          )}
          {status.target_language && (
            <Card className="flex flex-row items-center gap-2 px-4 py-2.5">
              <span className="text-muted-foreground text-xs">Target</span>
              <span className="text-sm font-medium">{status.target_language}</span>
            </Card>
          )}
          <Card className="flex flex-row items-center gap-2 px-4 py-2.5">
            <span className="text-muted-foreground text-xs">Status</span>
            <StatusBadge status={status.status} />
          </Card>
        </div>
      )}

      <div className="space-y-0">
        {PIPELINE_STEPS.map((step, idx) => {
          const isActive = !isCompleted && !isFailed && currentStep === idx;
          const isDone = isCompleted || currentStep > idx;
          const isFailedStep = isFailed && failedStep === idx;

          const StepIcon = step.icon;

          return (
            <div key={step.label} className="relative">
              {idx > 0 && (
                <div
                  className={cn(
                    'ml-5.75 h-6 w-px',
                    isDone
                      ? 'bg-chart-2'
                      : isActive || isFailedStep
                      ? 'bg-primary'
                      : 'bg-border'
                  )}
                />
              )}
              <div className="flex items-start gap-4">
                <div
                  className={cn(
                    'flex size-12 shrink-0 items-center justify-center rounded-full border',
                    isDone && 'border-chart-2 text-chart-2',
                    isActive && 'border-primary text-primary',
                    isFailedStep && 'border-destructive text-destructive',
                    !isDone &&
                      !isActive &&
                      !isFailedStep &&
                      'border-border text-muted-foreground'
                  )}
                >
                  {isDone ? (
                    <Check className="size-5" />
                  ) : isActive ? (
                    <Loader2 className="size-5 animate-spin" />
                  ) : isFailedStep ? (
                    <X className="size-5" />
                  ) : (
                    <span className="text-sm font-medium">{idx + 1}</span>
                  )}
                </div>

                <div className="flex-1 pb-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <StepIcon className="text-muted-foreground size-4 shrink-0" />
                    <h3 className="font-medium">{step.label}</h3>
                    {isDone && (
                      <Badge variant="secondary" className="text-chart-2">
                        Done
                      </Badge>
                    )}
                    {isActive && (
                      <Badge variant="secondary">
                        <CircleDot className="size-3" />
                        In Progress
                      </Badge>
                    )}
                    {isFailedStep && <Badge variant="destructive">Failed</Badge>}
                  </div>
                  <p className="text-muted-foreground mt-1 text-sm">
                    {step.description}
                  </p>
                  {isFailedStep && error && (
                    <p className="text-destructive mt-2 text-sm">{error}</p>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {!isCompleted && !isFailed && (
        <Card>
          <CardContent className="space-y-2">
            <Progress
              value={Math.max(
                ((currentStep + 1) / PIPELINE_STEPS.length) * 100,
                5
              )}
            />
            <span className="text-muted-foreground text-sm">
              Step {Math.min(currentStep + 1, PIPELINE_STEPS.length)} of{' '}
              {PIPELINE_STEPS.length}
            </span>
          </CardContent>
        </Card>
      )}

      {isCompleted && (
        <div className="flex justify-center">
          <Button
            size="lg"
            onClick={() => onViewReport && onViewReport(projectId)}
          >
            View Migration Report
            <ArrowRight className="size-4" />
          </Button>
        </div>
      )}

      {isFailed && !error && (
        <p className="text-destructive text-sm">
          The migration pipeline encountered an unexpected error. Please check
          your project configuration and try again.
        </p>
      )}
    </div>
  );
}
