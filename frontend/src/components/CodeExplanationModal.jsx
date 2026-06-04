import React, { useState, useEffect } from 'react';
import { marked } from 'marked';
import { FolderClosed, Search, FileText } from 'lucide-react';

import { explainEntity } from '../services/api';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import Spinner from '@/components/ui/spinner';

function cleanCode(code) {
  if (!code) return '';
  return code.replace(/^```[\w]*\n?/, '').replace(/\n?```$/, '').trim();
}

function mdHtml(text) {
  if (!text) return '';
  try {
    return marked.parse(text);
  } catch {
    return text;
  }
}

function formatLines(lines) {
  if (!lines && lines !== 0) return 'Lines —';
  if (typeof lines === 'string') {
    return 'Lines ' + lines.replace('-', '–');
  }
  if (Array.isArray(lines) && lines.length >= 2) {
    return `Lines ${lines[0]}–${lines[lines.length - 1]}`;
  }
  if (Array.isArray(lines) && lines.length === 1) {
    return `Line ${lines[0]}`;
  }
  if (typeof lines === 'number') {
    return `Line ${lines}`;
  }
  return `Lines ${String(lines)}`;
}

export default function CodeExplanationModal({
  projectId,
  filePath,
  entityType,
  entityName,
  onClose,
}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    setData(null);
    setLoading(true);
    setError('');
    explainEntity(projectId, filePath, entityType, entityName)
      .then(setData)
      .catch((err) => setError(err.message || 'Failed to load explanation'))
      .finally(() => setLoading(false));
  }, [projectId, filePath, entityType, entityName]);

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="flex max-h-[88vh] max-w-5xl flex-col gap-0 overflow-hidden p-0">
        <DialogHeader className="flex-row items-center gap-3 space-y-0 border-b p-5 text-left">
          <span className="bg-primary text-primary-foreground flex size-9 shrink-0 items-center justify-center rounded-lg font-mono text-base font-bold">
            {entityType === 'function' ? 'ƒ' : '{}'}
          </span>
          <div className="min-w-0">
            <DialogTitle className="truncate font-mono text-lg">
              {entityName}
            </DialogTitle>
            <DialogDescription className="flex items-center gap-1 truncate font-mono text-xs">
              <FolderClosed className="size-3 shrink-0" />
              {filePath}
            </DialogDescription>
          </div>
        </DialogHeader>

        <div className="flex-1 overflow-y-auto p-6">
          {loading && <Spinner size="lg" text="Analyzing with AI…" />}

          {error && (
            <div className="border-destructive/40 bg-destructive/10 text-destructive rounded-lg border p-3 text-sm">
              {error}
            </div>
          )}

          {data && (
            <>
              <div className="text-primary mb-4 flex items-center gap-1.5 text-xs font-bold tracking-wider uppercase">
                <Search className="size-3.5" />
                Semantic Breakdown
              </div>

              {(data.explanation_blocks || []).map((block, i) => (
                <div
                  key={i}
                  className="mb-6 grid grid-cols-1 gap-5 border-b pb-6 md:grid-cols-2"
                >
                  <div>
                    <div className="text-muted-foreground mb-2 text-xs font-bold tracking-wide">
                      {formatLines(block.lines)}
                    </div>
                    <pre className="bg-muted overflow-x-auto rounded-lg border p-4 font-mono text-xs leading-relaxed whitespace-pre">
                      <code>{cleanCode(block.code)}</code>
                    </pre>
                  </div>
                  <div
                    className="cem-md text-muted-foreground text-sm leading-relaxed [&_code]:bg-muted [&_code]:rounded [&_code]:px-1.5 [&_code]:py-0.5 [&_code]:font-mono [&_code]:text-xs [&_strong]:text-foreground [&_strong]:font-semibold [&_ul]:ml-4 [&_ul]:list-disc [&_p]:mb-2"
                    dangerouslySetInnerHTML={{ __html: mdHtml(block.explanation) }}
                  />
                </div>
              ))}

              <div className="border-t pt-5">
                <div className="text-primary mb-3 flex items-center gap-1.5 text-xs font-bold tracking-wider uppercase">
                  <FileText className="size-3.5" />
                  Full Source Code
                </div>
                <pre className="bg-muted max-h-[300px] overflow-auto rounded-lg border p-4 font-mono text-xs leading-relaxed whitespace-pre">
                  <code>{cleanCode(data.full_code_snippet)}</code>
                </pre>
              </div>
            </>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
