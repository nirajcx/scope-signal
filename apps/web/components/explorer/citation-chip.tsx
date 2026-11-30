"use client";

import { useState } from "react";
import { Download, FileText } from "lucide-react";
import type { Citation } from "@/lib/api-client";

export function CitationChip({
  citation,
  onDownload,
}: {
  citation: Citation;
  onDownload: (c: Citation) => void;
}) {
  const [hovered, setHovered] = useState(false);

  return (
    <div
      className="relative inline-block"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <button
        type="button"
        onFocus={() => setHovered(true)}
        onBlur={() => setHovered(false)}
        onClick={() => onDownload(citation)}
        disabled={!citation.file_id}
        title={
          citation.file_id
            ? `Download ${citation.filename}`
            : citation.filename
        }
        className="inline-flex items-center gap-1.5 rounded-full border border-[#D8CBB8] bg-[#F8F5F0] px-2.5 py-1 text-xs font-medium text-[#1E3A5F] transition-colors hover:border-[#1E3A5F] hover:bg-[#EFE9DF] disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800 dark:text-blue-300 dark:hover:border-blue-400 dark:hover:bg-slate-700"
      >
        <span className="inline-flex h-4 w-4 items-center justify-center rounded-full bg-[#1E3A5F] text-[10px] font-semibold text-white dark:bg-blue-500">
          {citation.index}
        </span>
        <FileText size={12} />
        <span className="max-w-[160px] truncate">{citation.filename}</span>
        {citation.file_id && <Download size={11} className="opacity-70" />}
      </button>

      {hovered && (
        <div
          role="tooltip"
          className="absolute bottom-full left-0 z-30 mb-2 w-80 rounded-xl border border-[#E2DDD5] bg-white p-3 text-left shadow-xl dark:border-slate-700 dark:bg-slate-900"
        >
          <div className="mb-1.5 flex items-center justify-between gap-2 border-b border-[#EDE8DF] pb-1.5 dark:border-slate-800">
            <span className="flex items-center gap-1.5 truncate text-xs font-semibold text-stone-900 dark:text-slate-100">
              <FileText size={13} className="shrink-0 text-[#8B5E3C]" />
              <span className="truncate">{citation.filename}</span>
            </span>
            <span className="shrink-0 rounded bg-stone-100 px-1.5 py-0.5 text-[10px] text-stone-600 dark:bg-slate-800 dark:text-slate-400">
              Chunk #{citation.chunk_index + 1}
            </span>
          </div>
          <p className="line-clamp-5 text-xs leading-relaxed text-stone-600 dark:text-slate-300">
            {citation.excerpt}
          </p>
          {citation.file_id && (
            <p className="mt-2 flex items-center gap-1 text-[11px] font-medium text-[#1E3A5F] dark:text-blue-400">
              <Download size={11} /> Click chip to download original file
            </p>
          )}
        </div>
      )}
    </div>
  );
}
