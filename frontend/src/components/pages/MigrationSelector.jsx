import React, { useState, useEffect } from 'react';
import { toast } from 'sonner';
import {
  Cloud,
  CloudUpload,
  Network,
  Check,
  X,
  ArrowRight,
  Loader2,
  Clock,
  Gauge,
  PowerOff,
} from 'lucide-react';

import { triggerMigration, getAnalysisReport } from '../../services/api';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

const CLOUD_PROVIDERS = [
  { id: 'azure', name: 'Microsoft Azure', enabled: true },
  { id: 'gcp', name: 'Google Cloud Platform', enabled: false, soon: true },
  { id: 'aws', name: 'Amazon Web Services', enabled: false, soon: true },
];

const STRATEGIES = [
  {
    id: 'lift_shift',
    icon: CloudUpload,
    title: 'Lift & Shift',
    subtitle: 'Rehost',
    description:
      'Rehost your application on modern cloud infrastructure with minimal code changes. Ideal for fast migrations and stable legacy systems.',
    timeline: '2–4 weeks',
    effort: 'Low',
    downtime: '~4 hours',
    pros: [
      'Minimal operational downtime (est. 4h)',
      'Preserves existing business logic 1:1',
      'Lower cost & faster time-to-cloud',
    ],
    cons: [
      'Carries over existing technical debt',
      'Limited scalability in cloud-native contexts',
    ],
    services: ['App Service', 'Azure SQL', 'Blob Storage', 'Azure Monitor'],
    recommended: false,
    score: null,
  },
  {
    id: 'microservices',
    icon: Network,
    title: 'Microservices',
    subtitle: 'Refactor',
    description:
      'Decompose the monolith into autonomous, domain-driven services with independent deployments, scaling, and CI/CD pipelines.',
    timeline: '12–20 weeks',
    effort: 'High',
    downtime: 'Zero (rolling)',
    pros: [
      'Independent service scaling & failure isolation',
      'Accelerates CI/CD velocity by 400%',
      'Cloud-native resilience patterns',
      'Domain-driven bounded contexts',
    ],
    cons: [
      'Increased distributed system complexity',
      'Requires robust service mesh (Istio/Linkerd)',
    ],
    services: ['AKS', 'Service Bus', 'API Management', 'Cosmos DB', 'Key Vault', 'Entra ID'],
    recommended: true,
    score: '8.4',
  },
];

const METRIC_ICONS = { timeline: Clock, effort: Gauge, downtime: PowerOff };

export default function MigrationSelector({ projectId, onMigrationStarted }) {
  const [selected, setSelected] = useState(null);
  const [cloudProvider, setCloudProvider] = useState('azure');
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState(null);

  useEffect(() => {
    getAnalysisReport(projectId)
      .then((data) => {
        setStats({
          fileCount: data.file_count || 0,
          languageCount: data.languages ? Object.keys(data.languages).length : 0,
          riskCount: data.risk_assessment?.length || 0,
          depCount:
            data.architecture_summary?.third_party_dependencies?.length || 0,
          pattern: data.architecture_summary?.architecture_pattern || 'Unknown',
          primaryLang: data.languages
            ? Object.entries(data.languages).sort((a, b) => b[1] - a[1])[0]?.[0] ||
              '—'
            : '—',
        });
      })
      .catch(() => {});
  }, [projectId]);

  const handleStart = async () => {
    if (!selected) return;
    setLoading(true);
    try {
      await triggerMigration(projectId, selected);
      onMigrationStarted?.(projectId, selected);
    } catch (err) {
      toast.error(err.message || 'Migration trigger failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div id="migration-selector-view" className="space-y-8">
      <div className="space-y-2">
        <p className="text-muted-foreground text-sm font-medium">
          Strategy Definition Stage
        </p>
        <h1 className="text-2xl font-semibold tracking-tight">
          Choose Your Migration Strategy
        </h1>
        <p className="text-muted-foreground max-w-2xl text-sm">
          Select the architectural path for your environment. Our engine has mapped
          dependency nodes to inform these recommendations.
        </p>
      </div>

      {stats && (
        <Card className="flex flex-row flex-wrap items-center gap-x-8 gap-y-3 px-5 py-4">
          {[
            ['Files', stats.fileCount],
            ['Primary', stats.primaryLang],
            ['Languages', stats.languageCount],
            ['Dependencies', stats.depCount],
            ['Risks', stats.riskCount],
            ['Pattern', stats.pattern],
          ].map(([label, value]) => (
            <div key={label} className="flex flex-col">
              <span className="text-sm font-semibold">{value}</span>
              <span className="text-muted-foreground text-xs">{label}</span>
            </div>
          ))}
        </Card>
      )}

      <div className="space-y-3">
        <div className="text-muted-foreground flex items-center gap-2 text-sm font-medium">
          <Cloud className="size-4" />
          Target Cloud Provider
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          {CLOUD_PROVIDERS.map((p) => (
            <button
              key={p.id}
              disabled={!p.enabled}
              onClick={() => p.enabled && setCloudProvider(p.id)}
              className={cn(
                'flex items-center gap-2 rounded-lg border p-3 text-sm transition-colors',
                cloudProvider === p.id
                  ? 'border-primary bg-primary/5'
                  : 'border-border hover:bg-accent',
                !p.enabled && 'cursor-not-allowed opacity-50'
              )}
            >
              <Cloud className="size-4 shrink-0" />
              <span className="font-medium">{p.name}</span>
              {p.soon && (
                <Badge variant="secondary" className="ml-auto">
                  Soon
                </Badge>
              )}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {STRATEGIES.map((s) => {
          const isSelected = selected === s.id;
          const Icon = s.icon;
          return (
            <Card
              key={s.id}
              id={`option-${s.id.replace('_', '-')}`}
              role="radio"
              aria-checked={isSelected}
              tabIndex={0}
              onClick={() => setSelected(s.id)}
              onKeyDown={(e) => e.key === 'Enter' && setSelected(s.id)}
              className={cn(
                'cursor-pointer gap-4 p-5 transition-colors',
                isSelected
                  ? 'border-primary ring-primary/30 ring-1'
                  : 'hover:border-primary/40'
              )}
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="bg-muted text-foreground flex size-10 items-center justify-center rounded-lg">
                    <Icon className="size-5" />
                  </div>
                  <div>
                    <h2 className="font-semibold">{s.title}</h2>
                    {s.recommended && (
                      <Badge variant="default" className="mt-0.5">
                        Recommended
                      </Badge>
                    )}
                  </div>
                </div>
                {s.score && (
                  <div className="text-right">
                    <div className="text-xl font-semibold">{s.score}</div>
                    <div className="text-muted-foreground text-[10px] tracking-wide">
                      SCORE
                    </div>
                  </div>
                )}
              </div>

              <p className="text-muted-foreground text-sm">{s.description}</p>

              <div className="grid grid-cols-3 gap-2">
                {['timeline', 'effort', 'downtime'].map((k) => {
                  const MIcon = METRIC_ICONS[k];
                  return (
                    <div key={k} className="bg-muted/50 rounded-md p-2">
                      <MIcon className="text-muted-foreground mb-1 size-3.5" />
                      <div className="text-xs font-medium">{s[k]}</div>
                      <div className="text-muted-foreground text-[10px] capitalize">
                        {k}
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="flex flex-wrap gap-1.5">
                {s.services.map((svc) => (
                  <Badge key={svc} variant="outline">
                    {svc}
                  </Badge>
                ))}
              </div>

              <div className="grid grid-cols-2 gap-4 text-sm">
                <ul className="space-y-1">
                  {s.pros.map((p) => (
                    <li key={p} className="flex gap-1.5">
                      <Check className="text-chart-2 mt-0.5 size-3.5 shrink-0" />
                      <span className="text-muted-foreground">{p}</span>
                    </li>
                  ))}
                </ul>
                <ul className="space-y-1">
                  {s.cons.map((c) => (
                    <li key={c} className="flex gap-1.5">
                      <X className="text-destructive mt-0.5 size-3.5 shrink-0" />
                      <span className="text-muted-foreground">{c}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </Card>
          );
        })}
      </div>

      <div className="flex flex-col items-stretch gap-3 sm:flex-row sm:items-center">
        <Button
          id="start-migration-btn"
          size="lg"
          disabled={!selected || loading}
          onClick={handleStart}
        >
          {loading ? (
            <Loader2 className="size-4 animate-spin" />
          ) : (
            <>
              {selected ? 'Generate Migration Plan' : 'Select a strategy above'}
              {selected && <ArrowRight className="size-4" />}
            </>
          )}
        </Button>
        <Button variant="outline" size="lg" disabled>
          Export Analysis as PDF
        </Button>
      </div>
    </div>
  );
}
