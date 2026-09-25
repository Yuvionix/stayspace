import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AppDocument, DocumentStatus, DocumentType,
  fetchDocumentBlobUrl, listAllDocuments, updateDocumentStatus,
} from "../../api/client";

const DOC_LABEL: Record<DocumentType, string> = {
  aadhar: "Aadhar card",
  pan_card: "PAN card",
  passport: "Passport",
  student_id: "Student ID",
  driving_license: "Driving license",
  other: "Other",
};

function DocumentRow({ doc }: { doc: AppDocument }) {
  const queryClient = useQueryClient();
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);

  async function onView() {
    const url = await fetchDocumentBlobUrl(doc.id);
    window.open(url, "_blank");
  }

  async function onVerify() {
    setBusy(true);
    try {
      await updateDocumentStatus(doc.id, "verified" as DocumentStatus);
      queryClient.invalidateQueries({ queryKey: ["all-documents"] });
    } finally {
      setBusy(false);
    }
  }

  async function onReject() {
    if (!reason.trim()) return;
    setBusy(true);
    try {
      await updateDocumentStatus(doc.id, "rejected" as DocumentStatus, reason);
      queryClient.invalidateQueries({ queryKey: ["all-documents"] });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="hairline py-4">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm">
            {DOC_LABEL[doc.doc_type]} — user #{doc.user_id}
          </p>
          <p className="text-xs text-ink/50">{doc.original_filename}</p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <button onClick={onView} className="text-xs border border-ink/20 px-3 py-1.5 hover:bg-sand transition-colors">
            View
          </button>
          {doc.status === "pending" && (
            <>
              <button
                onClick={onVerify}
                disabled={busy}
                className="text-xs bg-forest text-paper px-3 py-1.5 hover:bg-forest-dark transition-colors disabled:opacity-50"
              >
                Verify
              </button>
              <button
                onClick={() => setRejecting((r) => !r)}
                className="text-xs border border-urgent text-urgent px-3 py-1.5 hover:bg-urgent/10 transition-colors"
              >
                Reject
              </button>
            </>
          )}
          {doc.status !== "pending" && (
            <span className={`text-xs capitalize ${doc.status === "verified" ? "text-forest-dark" : "text-urgent"}`}>
              {doc.status}
            </span>
          )}
        </div>
      </div>
      {rejecting && (
        <div className="mt-2 flex gap-2">
          <input
            className="flex-1 border border-ink/20 bg-white px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-forest"
            placeholder="Reason for rejection"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
          />
          <button
            onClick={onReject}
            disabled={busy || !reason.trim()}
            className="text-xs bg-urgent text-paper px-3 py-1.5 disabled:opacity-50"
          >
            Confirm reject
          </button>
        </div>
      )}
    </div>
  );
}

export default function DocumentVerification() {
  const { data: documents } = useQuery({
    queryKey: ["all-documents"],
    queryFn: () => listAllDocuments(),
  });

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Document Verification</h1>
      <p className="text-ink/60 mb-8">Review ID proofs uploaded by guests and owners.</p>

      <div className="flex flex-col">
        {(documents ?? []).map((d) => (
          <DocumentRow key={d.id} doc={d} />
        ))}
        {documents && documents.length === 0 && (
          <p className="text-ink/50 text-sm py-8">No documents uploaded yet.</p>
        )}
      </div>
    </div>
  );
}
