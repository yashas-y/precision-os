"use client";

/** Documents — upload + processing pipeline visibility. */

import { Badge, Card, EmptyState, Spinner } from "@/components/ui";
import { UploadZone } from "@/components/upload";
import { api, fmtDate } from "@/lib/api";
import type { DocumentItem } from "@/lib/types";
import { FileText, Loader2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

const TYPE_LABELS: Record<string, string> = {
  lab_report: "Lab report",
  imaging_report: "Imaging",
  doctor_note: "Doctor's note",
  medication_list: "Medication list",
  genetic_report: "Genetic",
  wearable_export: "Wearable",
  clinical_document: "Clinical",
  other: "Other",
};

function StatusBadge({ status }: { status: DocumentItem["status"] }) {
  if (status === "processed") return <Badge tone="good">Processed</Badge>;
  if (status === "failed") return <Badge tone="critical">Failed</Badge>;
  return (
    <Badge tone="accent">
      <Loader2 className="h-3 w-3 animate-spin" /> {status === "processing" ? "Processing" : "Queued"}
    </Badge>
  );
}

export default function DocumentsPage({ params }: { params: { id: string } }) {
  const [docs, setDocs] = useState<DocumentItem[] | null>(null);

  const load = useCallback(
    () => api<DocumentItem[]>(`/patients/${params.id}/documents`).then(setDocs),
    [params.id],
  );
  useEffect(() => {
    load();
  }, [load]);

  if (!docs) return <Spinner label="Loading documents…" />;

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Documents</h1>
        <p className="mt-1 text-sm text-ink-muted">
          Uploads are parsed automatically: labs become trend data, text becomes searchable context for chat.
        </p>
      </header>

      <UploadZone patientId={params.id} onUploaded={load} />

      {docs.length === 0 ? (
        <EmptyState
          icon={<FileText className="h-8 w-8" />}
          title="No documents yet"
          hint="Try uploading a blood test PDF — extracted values appear in Lab Trends within seconds."
        />
      ) : (
        <div className="space-y-3">
          {docs.map((doc) => (
            <Card key={doc.id} className="flex items-start gap-4">
              <span className="mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-raised text-ink-muted">
                <FileText className="h-5 w-5" />
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="truncate text-sm font-semibold">{doc.filename}</p>
                  <Badge tone="neutral">{TYPE_LABELS[doc.doc_type] ?? doc.doc_type}</Badge>
                  <StatusBadge status={doc.status} />
                </div>
                {doc.summary && <p className="mt-1 text-[13px] leading-relaxed text-ink-secondary">{doc.summary}</p>}
                <p className="mt-1.5 text-xs text-ink-muted">
                  Uploaded {fmtDate(doc.uploaded_at)}
                  {typeof doc.meta.labs_extracted === "number" && doc.meta.labs_extracted > 0 && (
                    <> · {String(doc.meta.labs_extracted)} lab values extracted</>
                  )}
                </p>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
