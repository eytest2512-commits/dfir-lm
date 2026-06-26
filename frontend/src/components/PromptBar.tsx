"use client";

import React, { useRef, useState } from "react";
import { Plus, FolderOpen, Upload, X, Send, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

const API = "http://localhost:8000";

type Stage = "idle" | "uploading" | "analyzing" | "done" | "error";

interface Result {
  jobId: string;
  downloadUrl: string;
  reportUrl: string | null;
  hasReport: boolean;
}

export default function PromptBar() {
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<"file" | "path" | null>(null);
  const [dirPath, setDirPath] = useState("");
  const [prompt, setPrompt] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [stage, setStage] = useState<Stage>("idle");
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  const reset = () => {
    setOpen(false);
    setMode(null);
    setDirPath("");
    setPrompt("");
    setFiles([]);
    setStage("idle");
    setResult(null);
    setError("");
  };

  const handleFiles = (selected: FileList | null) => {
    if (!selected) return;
    const evtx = Array.from(selected).filter((f) =>
      f.name.toLowerCase().endsWith(".evtx")
    );
    if (evtx.length === 0) {
      setError("No .evtx files found. Please select valid Windows event log files.");
      return;
    }
    setFiles(evtx);
    setMode("file");
    setOpen(false);
    setError("");
  };

  const runAnalysis = async () => {
    setError("");
    try {
      let jobId: string;

      if (mode === "file") {
        setStage("uploading");
        const form = new FormData();
        files.forEach((f) => form.append("files", f));
        const res = await fetch(`${API}/api/jobs`, { method: "POST", body: form });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();
        jobId = data.job_id;
      } else {
        setStage("uploading");
        const res = await fetch(`${API}/api/jobs/from-directory`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ directory_path: dirPath.trim() }),
        });
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();
        jobId = data.job_id;
      }

      setStage("analyzing");
      const analyzeRes = await fetch(`${API}/api/jobs/${jobId}/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: prompt.trim() || undefined }),
      });
      if (!analyzeRes.ok) throw new Error(await analyzeRes.text());
      const analyzeData = await analyzeRes.json();

      if (analyzeData.status === "failed") {
        throw new Error(analyzeData.error || "Scan failed.");
      }

      setResult({
        jobId,
        downloadUrl: `${API}/api/jobs/${jobId}/download`,
        reportUrl: analyzeData.report_url ? `${API}${analyzeData.report_url}` : null,
        hasReport: !!analyzeData.report_url,
      });
      setStage("done");
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
      setStage("error");
    }
  };

  const canAnalyze =
    (mode === "file" && files.length > 0) ||
    (mode === "path" && dirPath.trim().length > 0);

  return (
    <div className="relative w-full max-w-3xl mx-auto">
      {/* Result card */}
      {stage === "done" && result && (
        <div className="mb-4 rounded-xl border border-neutral-700 bg-neutral-900 p-4 flex items-center justify-between gap-4">
          <div>
            <p className="text-sm font-medium text-neutral-200">Analysis complete</p>
            <p className="text-xs text-neutral-500 mt-0.5">Job {result.jobId.slice(0, 8)}…</p>
          </div>
          <div className="flex gap-2 flex-wrap">
            <a
              href={result.downloadUrl}
              download
              className="rounded-lg bg-neutral-100 px-4 py-2 text-sm font-medium text-neutral-900 hover:bg-white transition-colors"
            >
              Download CSV
            </a>
            {result.hasReport && (
              <a
                href={result.reportUrl}
                download
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500 transition-colors"
              >
                Download Report
              </a>
            )}
            <button
              onClick={reset}
              className="rounded-lg border border-neutral-700 px-3 py-2 text-sm text-neutral-400 hover:text-neutral-200 transition-colors"
            >
              New scan
            </button>
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="mb-3 rounded-lg border border-red-800 bg-red-950/50 px-4 py-2.5 text-sm text-red-400 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError("")}><X className="h-4 w-4" /></button>
        </div>
      )}

      {/* Selected files badge */}
      {mode === "file" && files.length > 0 && stage === "idle" && (
        <div className="mb-2 flex flex-wrap gap-2">
          {files.map((f) => (
            <span
              key={f.name}
              className="inline-flex items-center gap-1.5 rounded-full border border-neutral-700 bg-neutral-900 px-3 py-1 text-xs text-neutral-300"
            >
              <Upload className="h-3 w-3 text-neutral-500" />
              {f.name}
              <button
                onClick={() => setFiles((prev) => prev.filter((x) => x.name !== f.name))}
                className="ml-1 text-neutral-500 hover:text-red-400"
              >
                <X className="h-3 w-3" />
              </button>
            </span>
          ))}
        </div>
      )}

      {/* Main bar */}
      <div className="flex items-center gap-2 rounded-2xl border border-neutral-700 bg-neutral-900/80 backdrop-blur-sm px-4 py-3 shadow-xl">

        {/* + button */}
        <div className="relative">
          <button
            onClick={() => { setOpen((o) => !o); setError(""); }}
            disabled={stage === "uploading" || stage === "analyzing"}
            className={cn(
              "flex h-8 w-8 items-center justify-center rounded-full border border-neutral-600 text-neutral-400 transition-all",
              "hover:border-neutral-400 hover:text-neutral-200 hover:bg-neutral-800",
              "disabled:opacity-40 disabled:cursor-not-allowed"
            )}
          >
            <Plus className={cn("h-4 w-4 transition-transform duration-200", open && "rotate-45")} />
          </button>

          {/* Dropdown */}
          {open && (
            <div className="absolute bottom-12 left-0 z-50 w-64 rounded-xl border border-neutral-700 bg-neutral-900 shadow-2xl overflow-hidden">
              <button
                onClick={() => { fileInputRef.current?.click(); setOpen(false); }}
                className="flex w-full items-center gap-3 px-4 py-3 text-sm text-neutral-300 hover:bg-neutral-800 transition-colors"
              >
                <Upload className="h-4 w-4 text-neutral-500" />
                <div className="text-left">
                  <p className="font-medium">Upload .evtx files</p>
                  <p className="text-xs text-neutral-500">Pick files from your computer</p>
                </div>
              </button>
              <div className="border-t border-neutral-800" />
              <button
                onClick={() => { setMode("path"); setOpen(false); }}
                className="flex w-full items-center gap-3 px-4 py-3 text-sm text-neutral-300 hover:bg-neutral-800 transition-colors"
              >
                <FolderOpen className="h-4 w-4 text-neutral-500" />
                <div className="text-left">
                  <p className="font-medium">Paste folder path</p>
                  <p className="text-xs text-neutral-500">Load all .evtx from a directory</p>
                </div>
              </button>
            </div>
          )}
        </div>

        {/* Hidden file input */}
        <input
          ref={fileInputRef}
          type="file"
          accept=".evtx"
          multiple
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />

        {/* Text input area */}
        <div className="flex-1 flex flex-col gap-1">
          {mode === "path" ? (
            <>
              <input
                autoFocus
                value={dirPath}
                onChange={(e) => setDirPath(e.target.value)}
                placeholder="Folder path  (e.g. C:\evtx\logs)"
                className="w-full bg-transparent text-sm text-neutral-200 placeholder:text-neutral-600 outline-none"
                onKeyDown={(e) => e.key === "Enter" && canAnalyze && runAnalysis()}
              />
              <input
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Describe what to find, or leave blank for full scan…"
                className="w-full bg-transparent text-xs text-neutral-400 placeholder:text-neutral-700 outline-none"
                onKeyDown={(e) => e.key === "Enter" && canAnalyze && runAnalysis()}
              />
            </>
          ) : (
            <input
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder={
                files.length > 0
                  ? "Describe what to find, or leave blank for full scan…"
                  : "Click + to upload .evtx files or paste a folder path"
              }
              disabled={files.length === 0}
              className="w-full bg-transparent text-sm text-neutral-200 placeholder:text-neutral-600 outline-none disabled:cursor-default"
              onKeyDown={(e) => e.key === "Enter" && canAnalyze && runAnalysis()}
            />
          )}
        </div>

        {/* Status / Send button */}
        {(stage === "uploading" || stage === "analyzing") ? (
          <div className="flex items-center gap-2 text-xs text-neutral-500">
            <Loader2 className="h-4 w-4 animate-spin" />
            {stage === "uploading" ? "Uploading…" : "Analyzing…"}
          </div>
        ) : (
          <button
            onClick={runAnalysis}
            disabled={!canAnalyze || stage === "done"}
            className={cn(
              "flex h-8 w-8 items-center justify-center rounded-full transition-all",
              canAnalyze && stage !== "done"
                ? "bg-neutral-100 text-neutral-900 hover:bg-white"
                : "bg-neutral-800 text-neutral-600 cursor-not-allowed"
            )}
          >
            <Send className="h-3.5 w-3.5" />
          </button>
        )}
      </div>

      <p className="mt-2 text-center text-xs text-neutral-700">
        EY-chatAgentX · Windows event log analysis
      </p>
    </div>
  );
}
