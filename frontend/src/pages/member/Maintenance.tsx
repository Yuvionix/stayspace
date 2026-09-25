import { FormEvent, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getMyTenantProfile, listLeases, listMaintenanceRequests, createMaintenanceRequest } from "../../api/client";
import { Link } from "react-router-dom";

const PRIORITY_COLOR: Record<string, string> = {
  normal: "text-forest-dark",
  high: "text-ochre",
  urgent: "text-urgent",
  emergency: "text-urgent",
};

export default function Maintenance() {
  const queryClient = useQueryClient();
  const { data: leases } = useQuery({ queryKey: ["my-leases"], queryFn: listLeases });
  const { data: requests } = useQuery({ queryKey: ["my-maintenance"], queryFn: listMaintenanceRequests });
  const { data: profile } = useQuery({ queryKey: ["my-profile"], queryFn: getMyTenantProfile });

  const activeLease = (leases ?? []).find((l) => l.status === "active" || l.status === "notice_given");

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<{ category: string; priority: string } | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!activeLease || !title || !description) return;
    setSubmitting(true);
    try {
      const req = await createMaintenanceRequest({ lease_id: activeLease.id, title, description });
      setResult({ category: req.category, priority: req.priority });
      setTitle("");
      setDescription("");
      queryClient.invalidateQueries({ queryKey: ["my-maintenance"] });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="max-w-lg">
      <h1 className="font-serif text-3xl mb-1">Maintenance</h1>
      <p className="text-ink/60 mb-8">Report an issue — it's automatically categorized and prioritized.</p>

      {activeLease && profile ? (
        <form onSubmit={onSubmit} className="flex flex-col gap-3 mb-10">
          <input
            className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
            placeholder="Short title (e.g. Leaking tap)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <textarea
            className="border border-ink/20 bg-white px-3 py-2 min-h-24 focus:outline-none focus:ring-2 focus:ring-forest"
            placeholder="Describe the issue"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <button
            type="submit"
            disabled={submitting}
            className="bg-forest text-paper py-2 hover:bg-forest-dark transition-colors disabled:opacity-50 self-start px-6"
          >
            {submitting ? "Submitting..." : "Submit request"}
          </button>
          {result && (
            <p className="text-sm text-ink/60">
              Filed as <span className="capitalize">{result.category}</span>,{" "}
              <span className={`capitalize ${PRIORITY_COLOR[result.priority]}`}>{result.priority} priority</span>.
            </p>
          )}
        </form>
      ) : (
        <p className="text-ink/50 text-sm mb-10">{!profile ? <><Link className="text-forest-dark underline" to="/member/profile">Complete your renter profile</Link> before raising an issue.</> : "No active lease on file yet."}</p>
      )}

      <h2 className="font-serif text-xl mb-3">Your requests</h2>
      <div className="flex flex-col">
        {(requests ?? []).map((r) => (
          <div key={r.id} className="hairline py-3">
            <p className="text-sm">{r.title}</p>
            <p className="text-xs text-ink/50 mt-0.5 capitalize">
              {r.property_name ? `${r.property_name} · ` : ""}{r.unit_number ? `Unit ${r.unit_number} · ` : ""}{r.category} · <span className={PRIORITY_COLOR[r.priority]}>{r.priority}</span> · {r.status.replace("_", " ")}
            </p>
          </div>
        ))}
        {requests && requests.length === 0 && <p className="text-ink/50 text-sm py-4">No requests yet.</p>}
      </div>
    </div>
  );
}
