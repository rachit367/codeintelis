import React, { useState, useEffect } from 'react';
import { toast } from 'sonner';
import { ArrowRight, Loader2, CheckCircle2 } from 'lucide-react';

import { triggerCodeMigration, getProject } from '../../services/api';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import PageHeader from '@/components/ui/page-header';
import { cn } from '@/lib/utils';

const TARGET_LANGUAGES = [
  {
    id: 'python',
    icon: '🐍',
    name: 'Python',
    description: 'High-level, interpreted language ideal for data science, automation, and backend services.',
  },
  {
    id: 'javascript',
    icon: '⚡',
    name: 'JavaScript',
    description: 'Ubiquitous language for web development, server-side (Node.js), and cross-platform apps.',
  },
  {
    id: 'typescript',
    icon: '🔷',
    name: 'TypeScript',
    description: 'Typed superset of JavaScript with compile-time safety and superior IDE tooling.',
  },
  {
    id: 'go',
    icon: '🦫',
    name: 'Go',
    description: 'Fast, statically typed language built for concurrency, microservices, and cloud-native systems.',
  },
  {
    id: 'java',
    icon: '☕',
    name: 'Java',
    description: 'Enterprise-grade, platform-independent language with a vast ecosystem and strong typing.',
  },
  {
    id: 'rust',
    icon: '🦀',
    name: 'Rust',
    description: 'Systems language with memory safety guarantees, zero-cost abstractions, and fearless concurrency.',
  },
  {
    id: 'csharp',
    icon: '🟣',
    name: 'C#',
    description: 'Modern, object-oriented language for .NET platform, enterprise apps, and game development.',
  },
];

export default function CodeMigrationSelector({ projectId, onMigrationStarted }) {
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(false);
  const [sourceLanguage, setSourceLanguage] = useState(null);
  const [detecting, setDetecting] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function detectLanguage() {
      try {
        const project = await getProject(projectId);
        if (!cancelled) {
          let detected = null;
          if (project.languages && typeof project.languages === 'object') {
            const entries = Object.entries(project.languages);
            if (entries.length > 0) {
              detected = entries.reduce((a, b) => (a[1] > b[1] ? a : b))[0];
            }
          }
          setSourceLanguage(detected);
        }
      } catch {
        if (!cancelled) setSourceLanguage(null);
      } finally {
        if (!cancelled) setDetecting(false);
      }
    }
    detectLanguage();
    return () => { cancelled = true; };
  }, [projectId]);

  const handleStart = async () => {
    if (!selected) return;
    setLoading(true);
    try {
      const targetName = TARGET_LANGUAGES.find((l) => l.id === selected)?.name || selected;
      await triggerCodeMigration(projectId, targetName, sourceLanguage);
      if (onMigrationStarted) onMigrationStarted(projectId);
    } catch (err) {
      toast.error(err.message || 'Code migration trigger failed');
    } finally {
      setLoading(false);
    }
  };

  const availableTargets = TARGET_LANGUAGES.filter(
    (lang) => lang.id !== sourceLanguage?.toLowerCase()
  );

  const targetName = selected
    ? TARGET_LANGUAGES.find((l) => l.id === selected)?.name || selected
    : '—';

  return (
    <div id="code-migration-selector-view" className="space-y-8">
      <PageHeader
        title="Select Target Language"
        subtitle="Migrate your codebase to a new language. Our engine will analyze, translate, validate, and test the migrated output."
      />

      <div className="grid grid-cols-1 items-stretch gap-3 sm:grid-cols-[1fr_auto_1fr]">
        <Card className="gap-1.5 px-5 py-4">
          <span className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
            Source Language
          </span>
          {detecting ? (
            <span className="text-muted-foreground flex items-center gap-2 text-sm font-semibold">
              <Loader2 className="size-4 animate-spin" />
              Detecting...
            </span>
          ) : sourceLanguage ? (
            <span className="text-foreground text-sm font-semibold">{sourceLanguage}</span>
          ) : (
            <span className="text-muted-foreground text-sm font-semibold">
              Could not auto-detect
            </span>
          )}
          <span className="text-muted-foreground text-xs">
            Auto-detected from project metadata
          </span>
        </Card>

        <div className="text-muted-foreground flex items-center justify-center">
          <ArrowRight className="size-5 rotate-90 sm:rotate-0" />
        </div>

        <Card className="gap-1.5 px-5 py-4">
          <span className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
            Target Language
          </span>
          <span className="text-foreground text-sm font-semibold">{targetName}</span>
          <span className="text-muted-foreground text-xs">Select below</span>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {availableTargets.map(({ id, icon, name, description }) => {
          const isSelected = selected === id;
          return (
            <Card
              key={id}
              role="radio"
              aria-checked={isSelected}
              tabIndex={0}
              onClick={() => setSelected(id)}
              onKeyDown={(e) => e.key === 'Enter' && setSelected(id)}
              className={cn(
                'relative cursor-pointer gap-2 p-5 transition-colors',
                isSelected
                  ? 'border-primary ring-primary/30 ring-1'
                  : 'hover:border-primary/40'
              )}
            >
              {isSelected && (
                <Badge variant="default" className="absolute top-3 right-3 gap-1">
                  <CheckCircle2 className="size-3" />
                  Selected
                </Badge>
              )}
              <div className="bg-muted flex size-10 items-center justify-center rounded-lg text-xl">
                <span aria-hidden="true">{icon}</span>
              </div>
              <h3 className="text-foreground font-semibold">{name}</h3>
              <p className="text-muted-foreground text-sm">{description}</p>
            </Card>
          );
        })}
      </div>

      <div className="flex flex-col items-stretch gap-3 sm:flex-row sm:items-center">
        <Button
          id="start-code-migration-btn"
          size="lg"
          disabled={!selected || loading}
          onClick={handleStart}
        >
          {loading ? (
            <>
              <Loader2 className="size-4 animate-spin" />
              Starting Migration...
            </>
          ) : selected ? (
            <>
              Start Migration
              <ArrowRight className="size-4" />
            </>
          ) : (
            'Select a target language above'
          )}
        </Button>
      </div>
    </div>
  );
}
