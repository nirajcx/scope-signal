"use client";

import { useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, Download, FileText, Loader2, RotateCw, Upload } from "lucide-react";
import { apiRequest, downloadFile } from "@/lib/api-client";

type EvidenceFile = {
  id: string;
  filename: string;
  size: number;
  uploaded_at: string;
  embedding_status: string;
  embedding_progress: number;
  chunk_count: number;
  embedding_error: string | null;
};

const accept =
  ".pdf,.png,.jpg,.jpeg,.webp,.gif,.tif,.tiff,.doc,.docx,.xls,.xlsx,.csv,.txt";

export function EvidenceFiles({ projectId }: { projectId: string }) {
  const base = "/api/projects/" + projectId + "/files";
  const [files, setFiles] = useState<EvidenceFile[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [selected, setSelected] = useState<File | null>(null);

  useEffect(() => {
    let active = true;
    apiRequest<EvidenceFile[]>(base)
      .then((rows) => {
        if (active) setFiles(rows);
      })
      .catch((err) => {
        if (active) setError(err.message);
      });
    return () => {
      active = false;
    };
  }, [base]);

  const hasPending =
    files?.some(
      (f) => f.embedding_status === "pending" || f.embedding_status === "processing",
    ) ?? false;

  useEffect(() => {
    if (!hasPending) return;
    let active = true;
    const timer = setInterval(() => {
      apiRequest<EvidenceFile[]>(base)
        .then((rows) => {
          if (active) setFiles(rows);
        })
        .catch(() => {});
    }, 1500);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [base, hasPending]);

  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected || busy) return;
    if (!selected.size || selected.size > 8 * 1024 * 1024) {
      setError("Choose a non-empty file up to 8 MiB.");
      return;
    }
    const form = event.currentTarget;
    setBusy(true);
    setError("");
    try {
      const row = await apiRequest<EvidenceFile>(
        base + "?filename=" + encodeURIComponent(selected.name),
        {
          method: "POST",
          body: selected,
          headers: { "Content-Type": "application/octet-stream" },
        },
      );
      setFiles((previous) => [row, ...(previous ?? [])]);
      form.reset();
      setSelected(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setBusy(false);
    }
  }

  async function retryEmbed(fileId: string) {
    setError("");
    try {
      const updated = await apiRequest<EvidenceFile>(
        base + "/" + fileId + "/reembed",
        { method: "POST" },
      );
      setFiles(
        (prev) =>
          prev?.map((item) => (item.id === fileId ? updated : item)) ?? null,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Re-embed failed.");
    }
  }

  async function download(file: EvidenceFile) {
    try {
      const blob = await downloadFile(base + "/" + file.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.filename;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Download failed.");
    }
  }

  return (
    <section aria-label="Project files" className="file-library">
      <h2>Project files</h2>
      <p>
        Store original agreements, scanned PDFs, images, Word documents and
        spreadsheets.
      </p>
      <form onSubmit={upload} className="file-upload">
        <label>
          Choose evidence file{" "}
          <input
            type="file"
            accept={accept}
            disabled={busy}
            onChange={(e) => setSelected(e.target.files?.[0] ?? null)}
          />
        </label>
        <small>
          PDF, image, Word, Excel, CSV or text · Up to 8 MiB per file
        </small>
        <button className="primary" disabled={!selected || busy || files === null}>
          <Upload size={15} />
          {busy ? "Uploading…" : "Upload file"}
        </button>
      </form>
      {error && (
        <p className="feedback bad" role="alert">
          {error}
        </p>
      )}
      <div aria-live="polite">
        {files === null ? (
          <p>{error ? "Reload to retry loading files." : "Loading files…"}</p>
        ) : files.length === 0 ? (
          <p>No files uploaded yet.</p>
        ) : (
          files.map((file) => {
            const isWorking =
              file.embedding_status === "pending" ||
              file.embedding_status === "processing";
            return (
              <div key={file.id} className="file-row">
                <FileText size={18} />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <strong>{file.filename}</strong>
                    {file.embedding_status === "ready" && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2 py-0.5 text-[11px] font-medium text-emerald-700 dark:text-emerald-300">
                        <CheckCircle2 size={12} />
                        Embedded · {file.chunk_count} chunks
                      </span>
                    )}
                    {isWorking && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2 py-0.5 text-[11px] font-medium text-amber-700 dark:text-amber-300">
                        <Loader2 size={12} className="animate-spin" />
                        Embedding… {file.embedding_progress}%
                      </span>
                    )}
                    {file.embedding_status === "failed" && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-red-500/15 px-2 py-0.5 text-[11px] font-medium text-red-700 dark:text-red-300">
                        Failed
                      </span>
                    )}
                  </div>
                  <small className="block">
                    {Math.ceil(file.size / 1024)} KiB ·{" "}
                    {new Date(file.uploaded_at).toLocaleDateString()}
                  </small>
                  {isWorking && (
                    <div
                      className="mt-1.5 h-1.5 w-full max-w-xs overflow-hidden rounded-full bg-stone-200 dark:bg-slate-700"
                      role="progressbar"
                      aria-valuenow={file.embedding_progress}
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-label={`Embedding progress for ${file.filename}`}
                    >
                      <div
                        className="h-full bg-[#1E3A5F] transition-all duration-300 dark:bg-blue-500"
                        style={{ width: `${file.embedding_progress}%` }}
                      />
                    </div>
                  )}
                  {file.embedding_status === "failed" && file.embedding_error && (
                    <small className="block text-red-600 dark:text-red-400">
                      {file.embedding_error}
                    </small>
                  )}
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  {file.embedding_status === "failed" && (
                    <button
                      type="button"
                      onClick={() => void retryEmbed(file.id)}
                      aria-label={"Retry embedding " + file.filename}
                    >
                      <RotateCw size={14} /> Retry
                    </button>
                  )}
                  <button
                    type="button"
                    aria-label={"Download " + file.filename}
                    onClick={() => void download(file)}
                  >
                    <Download size={15} /> Download
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </section>
  );
}
