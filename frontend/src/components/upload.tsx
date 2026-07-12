"use client";

/** Drag-and-drop document uploader with processing-status polling. */

import { api } from "@/lib/api";
import type { DocumentItem } from "@/lib/types";
import clsx from "clsx";
import { FileUp, Loader2 } from "lucide-react";
import { useCallback, useRef, useState } from "react";

export function UploadZone({ patientId, onUploaded }: { patientId: string; onUploaded: () => void }) {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const pollUntilProcessed = useCallback(
    (docId: string) => {
      let attempts = 0;
      const tick = async () => {
        attempts += 1;
        try {
          const doc = await api<DocumentItem>(`/patients/${patientId}/documents/${docId}`);
          if (doc.status === "processed" || doc.status === "failed" || attempts > 20) {
            onUploaded();
            return;
          }
        } catch {
          /* transient */
        }
        setTimeout(tick, 1500);
      };
      setTimeout(tick, 1500);
    },
    [patientId, onUploaded],
  );

  const upload = async (files: FileList | null) => {
    if (!files?.length) return;
    setUploading(true);
    setError(null);
    try {
      for (const file of Array.from(files)) {
        const formData = new FormData();
        formData.append("file", file);
        const doc = await api<DocumentItem>(`/patients/${patientId}/documents`, {
          method: "POST",
          formData,
        });
        pollUntilProcessed(doc.id);
      }
      onUploaded();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div>
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          upload(e.dataTransfer.files);
        }}
        onClick={() => inputRef.current?.click()}
        className={clsx(
          "flex cursor-pointer flex-col items-center gap-2 rounded-2xl border-2 border-dashed px-6 py-10 text-center transition-colors",
          dragging ? "border-accent bg-accent-soft" : "border-edge hover:border-ink-muted",
        )}
      >
        {uploading ? (
          <Loader2 className="h-7 w-7 animate-spin text-accent" />
        ) : (
          <FileUp className="h-7 w-7 text-ink-muted" />
        )}
        <p className="text-sm font-semibold">{uploading ? "Uploading…" : "Drop clinical files here"}</p>
        <p className="text-xs text-ink-muted">
          PDF blood tests, imaging reports, doctor&apos;s notes, medication lists, genetic reports (VCF),
          wearable CSV exports — up to 25 MB
        </p>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.txt,.csv,.vcf,.json,.xml,.md"
          className="hidden"
          onChange={(e) => upload(e.target.files)}
        />
      </div>
      {error && <p className="mt-2 text-sm text-critical">{error}</p>}
    </div>
  );
}
