"use client";

import { FormEvent, useEffect, useState } from "react";
import { listDocuments, uploadDocument } from "@/lib/api";
import type { DocumentItem } from "@/lib/types";

export default function AdminUploader() {
  const [adminKey, setAdminKey] = useState("");
  const [title, setTitle] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  async function refreshDocuments(key = adminKey) {
    if (!key) return;
    setError(null);
    try {
      setDocuments(await listDocuments(key));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not list documents");
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!adminKey || !file) {
      setError("Add the admin key and choose a file first.");
      return;
    }
    setIsLoading(true);
    setError(null);
    try {
      await uploadDocument(adminKey, file, title);
      setTitle("");
      setFile(null);
      await refreshDocuments(adminKey);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    const saved = window.localStorage.getItem("supportpilot_admin_key");
    if (saved) {
      setAdminKey(saved);
      refreshDocuments(saved);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function saveKey(value: string) {
    setAdminKey(value);
    window.localStorage.setItem("supportpilot_admin_key", value);
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
      <form onSubmit={onSubmit} className="glass rounded-[2rem] p-6 shadow-soft">
        <h2 className="text-2xl font-black text-slate-950">Upload document</h2>
        <p className="mt-2 text-sm leading-6 text-slate-600">Supported: PDF, TXT, Markdown, HTML, DOCX, CSV, LOG.</p>

        <label className="mt-6 block text-sm font-bold text-slate-700">Admin API key</label>
        <input
          type="password"
          value={adminKey}
          onChange={(event) => saveKey(event.target.value)}
          placeholder="change-me-admin-key"
          className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-blue-400 focus:ring-4 focus:ring-blue-100"
        />

        <label className="mt-5 block text-sm font-bold text-slate-700">Title</label>
        <input
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          placeholder="Refund policy, shipping FAQ, onboarding guide…"
          className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-blue-400 focus:ring-4 focus:ring-blue-100"
        />

        <label className="mt-5 block text-sm font-bold text-slate-700">File</label>
        <input
          type="file"
          accept=".pdf,.txt,.md,.markdown,.html,.htm,.docx,.csv,.log"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          className="mt-2 w-full rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-8 text-sm text-slate-600"
        />

        {error && <div className="mt-5 rounded-2xl bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">{error}</div>}

        <div className="mt-6 flex gap-3">
          <button
            type="submit"
            disabled={isLoading}
            className="rounded-2xl bg-blue-600 px-5 py-3 text-sm font-black text-white shadow-sm hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isLoading ? "Uploading…" : "Upload & ingest"}
          </button>
          <button
            type="button"
            onClick={() => refreshDocuments()}
            className="rounded-2xl bg-white px-5 py-3 text-sm font-black text-slate-700 shadow-sm ring-1 ring-slate-200 hover:bg-slate-50"
          >
            Refresh
          </button>
        </div>
      </form>

      <div className="glass rounded-[2rem] p-6 shadow-soft">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-2xl font-black text-slate-950">Documents</h2>
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-600">{documents.length} files</span>
        </div>
        <div className="mt-5 space-y-3">
          {documents.length === 0 && (
            <div className="rounded-2xl bg-white/70 p-5 text-sm text-slate-500">No documents yet, or enter the admin key and refresh.</div>
          )}
          {documents.map((doc) => (
            <div key={doc.id} className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-100">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="font-black text-slate-900">{doc.title}</h3>
                  <p className="mt-1 text-xs text-slate-500">{doc.file_name}</p>
                </div>
                <StatusBadge status={doc.status} />
              </div>
              <div className="mt-3 flex flex-wrap gap-2 text-xs text-slate-500">
                <span>{doc.chunk_count} chunks</span>
                <span>•</span>
                <span>{new Date(doc.created_at).toLocaleString()}</span>
              </div>
              {doc.error && <p className="mt-3 rounded-xl bg-rose-50 p-3 text-xs text-rose-700">{doc.error}</p>}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const classes =
    status === "ready"
      ? "bg-emerald-50 text-emerald-700"
      : status === "failed"
      ? "bg-rose-50 text-rose-700"
      : "bg-amber-50 text-amber-700";
  return <span className={`rounded-full px-3 py-1 text-xs font-black ${classes}`}>{status}</span>;
}
