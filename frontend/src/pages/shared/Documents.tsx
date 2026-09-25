import { FormEvent, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AppDocument, DocumentType, getMyTenantProfile, listMyDocuments, uploadDocument } from "../../api/client";
import { Link } from "react-router-dom";

const DOC_LABEL: Record<DocumentType, string> = {
  aadhar: "Aadhar card",
  pan_card: "PAN card",
  passport: "Passport",
  student_id: "Student ID",
  driving_license: "Driving license",
  other: "Other",
};

const STATUS_COLOR: Record<string, string> = {
  pending: "text-ochre",
  verified: "text-forest-dark",
  rejected: "text-urgent",
};

export default function Documents() {
  const queryClient = useQueryClient();
  const { data: documents } = useQuery({
    queryKey: ["my-documents"],
    queryFn: listMyDocuments,
  });
  const { data: profile } = useQuery({ queryKey: ["my-profile"], queryFn: getMyTenantProfile });

  const [docType, setDocType] = useState<DocumentType>("aadhar");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onUpload(e: FormEvent) {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await uploadDocument(docType, file);
      setFile(null);
      queryClient.invalidateQueries({ queryKey: ["my-documents"] });
    } catch {
      setError("Couldn't upload — please use a JPEG, PNG, or PDF under 8MB.");
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="max-w-lg">
      <h1 className="font-serif text-3xl mb-1">Document Verification</h1>
      <p className="text-ink/60 mb-8">
        Upload an ID proof so Yadav Stays can verify your booking. Accepted: Aadhar, passport,
        student ID, or driving license (JPEG, PNG, or PDF).
      </p>

      {!profile && <p className="text-sm text-ink/60 mb-4"><Link className="text-forest-dark underline" to="/member/profile">Complete your renter profile</Link> before uploading identity documents.</p>}
      <form onSubmit={onUpload} className="flex flex-col gap-3 mb-10">
        <select
          className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
          value={docType}
          onChange={(e) => setDocType(e.target.value as DocumentType)}
        >
          {Object.entries(DOC_LABEL).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
        <input
          type="file"
          accept="image/jpeg,image/png,application/pdf"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          className="text-sm"
        />
        {error && <p className="text-urgent text-sm">{error}</p>}
        <button
          type="submit"
          disabled={!file || uploading || !profile}
          className="bg-forest text-paper py-2 hover:bg-forest-dark transition-colors disabled:opacity-50 self-start px-6"
        >
          {uploading ? "Uploading..." : "Upload document"}
        </button>
      </form>

      <h2 className="font-serif text-xl mb-3">Your documents</h2>
      <div className="flex flex-col">
        {(documents ?? []).map((d: AppDocument) => (
          <div key={d.id} className="hairline py-3">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm">{DOC_LABEL[d.doc_type]}</p>
                <p className="text-xs text-ink/50">{d.original_filename}</p>
              </div>
              <span className={`text-xs capitalize ${STATUS_COLOR[d.status]}`}>{d.status}</span>
            </div>
            {d.status === "rejected" && d.rejection_reason && (
              <p className="text-xs text-urgent mt-1">Reason: {d.rejection_reason}</p>
            )}
          </div>
        ))}
        {documents && documents.length === 0 && (
          <p className="text-ink/50 text-sm py-6">No documents uploaded yet.</p>
        )}
      </div>
    </div>
  );
}
