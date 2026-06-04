import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileText, Calendar, Search } from 'lucide-react';

import { listProjects } from '../../services/api';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import Spinner from '@/components/ui/spinner';
import PageHeader from '@/components/ui/page-header';
import EmptyState from '@/components/ui/empty-state';
import StatusBadge from '@/components/ui/status-badge';

export default function Reports() {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    listProjects()
      .then((data) => {
        const analyzed = (data.projects || []).filter(
          (p) =>
            p.status === 'analyzed' ||
            p.status === 'completed' ||
            p.status === 'migrating'
        );
        setProjects(analyzed);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const filtered = projects.filter((p) =>
    p.name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div>
      <PageHeader
        title="Analysis Reports"
        subtitle="Browse AI-generated architecture and risk audit reports."
        actions={
          <div className="relative">
            <Search className="text-muted-foreground absolute top-1/2 left-2.5 size-4 -translate-y-1/2" />
            <Input
              className="w-full pl-8 sm:w-64"
              placeholder="Search reports…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        }
      />

      {loading ? (
        <Spinner text="Loading reports…" />
      ) : filtered.length > 0 ? (
        <div
          className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3"
          id="reports-list"
        >
          {filtered.map((p) => (
            <Card
              key={p.id}
              onClick={() => navigate(`/projects/${p.id}/report`)}
              className="hover:border-primary/40 cursor-pointer gap-0 py-0 transition-colors"
            >
              <div className="flex items-start gap-3 p-4">
                <div className="bg-muted text-foreground flex size-10 shrink-0 items-center justify-center rounded-lg">
                  <FileText className="size-5" />
                </div>
                <div className="min-w-0 flex-1">
                  <h3 className="truncate font-medium">{p.name}</h3>
                  <div className="text-muted-foreground mt-0.5 flex items-center gap-1 text-xs">
                    <Calendar className="size-3" />
                    {new Date(p.created_at).toLocaleDateString()}
                  </div>
                </div>
                <StatusBadge status={p.status} />
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<FileText />}
          title={search ? 'No matching reports' : 'No Analysis Reports Yet'}
          description={
            search
              ? `No reports match "${search}". Try a different search.`
              : 'No codebases have been fully analyzed yet. Head to the Assess page to upload and analyze a codebase first.'
          }
        />
      )}
    </div>
  );
}
