import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { CloudUpload, Folder, Calendar, Search, X } from 'lucide-react';

import { listProjects, uploadProject, triggerAnalysis } from '../../services/api';
import { Card } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import Spinner from '@/components/ui/spinner';
import PageHeader from '@/components/ui/page-header';
import StatusBadge from '@/components/ui/status-badge';
import { cn } from '@/lib/utils';

export default function Assess() {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const navigate = useNavigate();

  const [file, setFile] = useState(null);
  const [name, setName] = useState('');
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const inputRef = useRef();

  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      const data = await listProjects();
      setProjects(data.projects || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const acceptFile = (f) => {
    if (f?.name.endsWith('.zip')) {
      setFile(f);
      if (!name) setName(f.name.replace('.zip', ''));
    } else {
      toast.error('Please upload a .zip file');
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    acceptFile(e.dataTransfer.files[0]);
  };

  const handleFileSelect = (e) => {
    const selected = e.target.files[0];
    if (selected) acceptFile(selected);
  };

  const handleUpload = async () => {
    if (!file || !name) {
      toast.error('Please select a file and provide a project name');
      return;
    }
    setUploading(true);
    setProgress(20);
    try {
      setProgress(40);
      const project = await uploadProject(file, name);
      setProgress(70);
      await triggerAnalysis(project.id);
      setProgress(100);
      toast.success(`Project "${name}" uploaded and analysis started!`);
      loadProjects();
      navigate(`/projects/${project.id}/report`);
      setTimeout(() => {
        setFile(null);
        setName('');
        setProgress(0);
      }, 1500);
    } catch (err) {
      toast.error(err.message || 'Upload failed');
      setProgress(0);
    } finally {
      setUploading(false);
    }
  };

  const sizeMB = file ? (file.size / (1024 * 1024)).toFixed(1) : 0;
  const progressLabel =
    progress < 40
      ? 'Uploading…'
      : progress < 70
        ? 'Processing…'
        : progress < 100
          ? 'Starting analysis…'
          : 'Done!';

  const filtered = projects.filter((p) =>
    p.name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div>
      <PageHeader
        title="Assess Codebase"
        subtitle="Upload a legacy application ZIP archive for AI-powered analysis and architecture evaluation."
      />

      <div
        className={cn(
          'flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-12 text-center transition-colors',
          dragging
            ? 'border-primary bg-primary/5'
            : 'border-border hover:border-primary/50',
          !file && 'cursor-pointer'
        )}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => !file && inputRef.current?.click()}
        role="button"
        tabIndex={0}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".zip"
          onChange={handleFileSelect}
          className="hidden"
          id="file-upload-input"
        />
        <div className="bg-muted text-muted-foreground mb-4 flex size-14 items-center justify-center rounded-full">
          <CloudUpload className="size-7" />
        </div>
        <h3 className="font-medium">
          {file ? file.name : 'Drop your ZIP file here'}
        </h3>
        <p className="text-muted-foreground mt-1 text-sm">
          {file
            ? `${sizeMB} MB — Ready to analyze`
            : 'or click to browse · Max 500 MB · .zip only'}
        </p>
        {file && (
          <Button
            variant="ghost"
            size="sm"
            className="mt-3"
            onClick={(e) => {
              e.stopPropagation();
              setFile(null);
              setName('');
            }}
          >
            <X className="size-4" />
            Remove file
          </Button>
        )}
      </div>

      {file && (
        <Card className="mt-4 p-6">
          <div className="space-y-2">
            <Label htmlFor="project-name-input">Project Name</Label>
            <Input
              id="project-name-input"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="My Awesome Project"
            />
          </div>

          {uploading && (
            <div className="space-y-1.5">
              <Progress value={progress} />
              <span className="text-muted-foreground text-xs">
                {progressLabel} {progress}%
              </span>
            </div>
          )}

          <Button
            id="upload-submit-btn"
            size="lg"
            disabled={uploading || !name}
            onClick={handleUpload}
          >
            {uploading ? 'Processing…' : 'Upload & Analyze'}
          </Button>
        </Card>
      )}

      <div className="mt-10">
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2 text-sm font-medium">
            <Folder className="text-muted-foreground size-4" />
            <span>Assessed Projects</span>
            {!loading && (
              <span className="bg-muted text-muted-foreground rounded-full px-2 py-0.5 text-xs">
                {projects.length}
              </span>
            )}
          </div>
          <div className="relative">
            <Search className="text-muted-foreground absolute top-1/2 left-2.5 size-4 -translate-y-1/2" />
            <Input
              className="w-full pl-8 sm:w-64"
              placeholder="Search projects…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>

        {loading ? (
          <Spinner text="Loading projects…" />
        ) : filtered.length > 0 ? (
          <div
            className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3"
            id="projects-list"
          >
            {filtered.map((p) => (
              <Card
                key={p.id}
                onClick={() => {
                  if (
                    p.status === 'analyzed' ||
                    p.status === 'completed' ||
                    p.status === 'analyzing'
                  ) {
                    navigate(`/projects/${p.id}/report`);
                  }
                }}
                className="hover:border-primary/40 cursor-pointer gap-0 py-0 transition-colors"
              >
                <div className="flex items-start gap-3 p-4">
                  <div className="bg-muted text-foreground flex size-10 shrink-0 items-center justify-center rounded-lg">
                    <Folder className="size-5" />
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
        ) : projects.length === 0 ? null : (
          <p className="text-muted-foreground text-sm">
            No projects match "{search}"
          </p>
        )}
      </div>
    </div>
  );
}
