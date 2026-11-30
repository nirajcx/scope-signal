"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Download, FileText, Upload } from "lucide-react";
import { apiRequest, downloadFile } from "@/lib/api-client";

type EvidenceFile = { id: string; filename: string; size: number; uploaded_at: string };
const accept = ".pdf,.png,.jpg,.jpeg,.webp,.gif,.tif,.tiff,.doc,.docx,.xls,.xlsx,.csv,.txt";

export function EvidenceFiles({ projectId }: { projectId: string }) {
  const base = "/api/projects/" + projectId + "/files";
  const [files, setFiles] = useState<EvidenceFile[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [selected, setSelected] = useState<File | null>(null);
  useEffect(() => {
    let active = true;
    apiRequest<EvidenceFile[]>(base)
      .then(rows => { if (active) setFiles(rows); })
      .catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [base]);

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
      const row = await apiRequest<EvidenceFile>(base + "?filename=" + encodeURIComponent(selected.name), {
        method: "POST", body: selected, headers: { "Content-Type": "application/octet-stream" },
      });
      setFiles(previous => [row, ...(previous ?? [])]);
      form.reset();
      setSelected(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setBusy(false);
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

  return <section aria-label="Project files" className="file-library">
    <h2>Project files</h2>
    <p>Store original agreements, scanned PDFs, images, Word documents and spreadsheets.</p>
    <form onSubmit={upload} className="file-upload">
      <label>Choose evidence file <input type="file" accept={accept} disabled={busy} onChange={e => setSelected(e.target.files?.[0] ?? null)} /></label>
      <small>PDF, image, Word, Excel, CSV or text · Up to 8 MiB per file</small>
      <button className="primary" disabled={!selected || busy || files === null}><Upload size={15} />{busy ? "Uploading…" : "Upload file"}</button>
    </form>
    {error && <p className="feedback bad" role="alert">{error}</p>}
    <div aria-live="polite">
      {files === null ? <p>{error ? "Reload to retry loading files." : "Loading files…"}</p> : files.length === 0 ? <p>No files uploaded yet.</p> : files.map(file =>
        <div key={file.id} className="file-row">
          <FileText size={18} />
          <div><strong>{file.filename}</strong><small>{Math.ceil(file.size / 1024)} KiB · {new Date(file.uploaded_at).toLocaleDateString()}</small></div>
          <button type="button" aria-label={"Download " + file.filename} onClick={() => download(file)}><Download size={15} /> Download</button>
        </div>)}
    </div>
  </section>;
}
