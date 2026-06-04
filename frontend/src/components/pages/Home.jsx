import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  BarChart3,
  FileText,
  RefreshCw,
  ArrowRight,
  FolderGit2,
  Activity,
  CheckCircle2,
} from 'lucide-react';

import { listProjects } from '../../services/api';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';

const WORKFLOW_STEPS = [
  {
    to: '/assess',
    icon: BarChart3,
    title: 'Analyze',
    description:
      'Upload and deep-scan codebases to map architecture, dependencies, and technical debt automatically.',
    cta: 'Start Analysis',
  },
  {
    to: '/reports',
    icon: FileText,
    title: 'Report',
    description:
      'Generate comprehensive intelligence reports with risk assessments and dependency graphs.',
    cta: 'View Reports',
  },
  {
    to: '/migrate',
    icon: RefreshCw,
    title: 'Migrate',
    description:
      'Execute AI-guided migration strategies — Lift & Shift or full Microservices decomposition.',
    cta: 'Plan Migration',
    primary: true,
  },
];

const STATS = [
  { key: 'projects', label: 'Total Projects', icon: FolderGit2 },
  { key: 'analyses', label: 'Analyses', icon: Activity },
  { key: 'migrations', label: 'Migrations', icon: CheckCircle2 },
];

export default function Home() {
  const [counts, setCounts] = useState(null);

  useEffect(() => {
    listProjects()
      .then((data) => {
        const projects = data.projects || [];
        setCounts({
          projects: projects.length,
          analyses: projects.filter(
            (p) => p.status === 'analyzed' || p.status === 'completed'
          ).length,
          migrations: projects.filter((p) => p.status === 'completed').length,
        });
      })
      .catch(() => setCounts({ projects: 0, analyses: 0, migrations: 0 }));
  }, []);

  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <p className="text-muted-foreground text-sm font-medium">
          Workspace Overview
        </p>
        <h1 className="text-3xl font-semibold tracking-tight">
          CodeIntelis Intelligence Platform
        </h1>
        <p className="text-muted-foreground max-w-2xl">
          AI-powered code analysis and migration planning for enterprise teams.
          Analyze codebases, generate reports, and execute cloud migrations with
          confidence.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {STATS.map(({ key, label, icon: Icon }) => (
          <Card key={key}>
            <CardContent className="flex items-center justify-between">
              <div>
                <p className="text-muted-foreground text-sm">{label}</p>
                <p className="mt-1 text-2xl font-semibold">
                  {counts ? counts[key] : '—'}
                </p>
              </div>
              <div className="bg-muted text-muted-foreground flex size-10 items-center justify-center rounded-lg">
                <Icon className="size-5" />
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {WORKFLOW_STEPS.map(({ to, icon: Icon, title, description, cta, primary }) => (
          <Card key={to} className="flex flex-col">
            <CardContent className="flex flex-1 flex-col">
              <div className="bg-muted text-foreground mb-4 flex size-10 items-center justify-center rounded-lg">
                <Icon className="size-5" />
              </div>
              <h3 className="font-semibold">{title}</h3>
              <p className="text-muted-foreground mt-1 flex-1 text-sm">
                {description}
              </p>
              <Button
                asChild
                variant={primary ? 'default' : 'outline'}
                className="mt-4 w-full"
              >
                <Link to={to}>
                  {cta}
                  <ArrowRight className="size-4" />
                </Link>
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card className="bg-muted/40">
        <CardContent className="flex flex-col items-start gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl space-y-1.5">
            <h2 className="text-lg font-semibold">
              Ready to analyze your codebase?
            </h2>
            <p className="text-muted-foreground text-sm">
              Upload your application as a ZIP archive to automatically generate a
              comprehensive intelligence report — architecture mapping, dependency
              analysis, risk assessment, and a step-by-step migration strategy
              tailored to your stack.
            </p>
          </div>
          <div className="flex shrink-0 gap-2">
            <Button asChild>
              <Link to="/assess">Start Assessment</Link>
            </Button>
            <Button asChild variant="outline">
              <Link to="/migrate">View Migrations</Link>
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
