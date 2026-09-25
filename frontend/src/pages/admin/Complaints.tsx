import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, Complaint, updateComplaintStatus } from "../../api/client";
import UrgencyDot from "../../components/ui/UrgencyDot";

const NEXT_STATUS: Record<string, string | null> = {
  open: "in_progress",
  in_progress: "resolved",
  resolved: null,
};

const NEXT_LABEL: Record<string, string> = {
  open: "Start progress",
  in_progress: "Mark resolved",
};

export default function AdminComplaints() {
  const queryClient = useQueryClient();
  const { data: complaints } = useQuery({
    queryKey: ["complaints"],
    queryFn: async () => (await api.get<Complaint[]>("/complaints")).data,
  });

  async function advance(c: Complaint) {
    const next = NEXT_STATUS[c.status];
    if (!next) return;
    await updateComplaintStatus(c.id, next);
    queryClient.invalidateQueries({ queryKey: ["complaints"] });
  }

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Complaints</h1>
      <p className="text-ink/60 mb-8">
        Auto-categorized and urgency-ranked by the complaint triage model — most urgent first.
      </p>

      <div className="flex flex-col">
        {(complaints ?? []).map((c) => (
          <div key={c.id} className="hairline py-4 flex items-start justify-between gap-4">
            <div>
              <p className="text-sm">{c.text}</p>
              <p className="text-xs text-ink/50 mt-1">
                #{c.id} · {c.property_name ? `${c.property_name} · ` : ""}{c.unit_number ? `Unit ${c.unit_number} · ` : ""}{c.category} · {c.status}
              </p>
            </div>
            <div className="flex items-center gap-4 shrink-0">
              <UrgencyDot urgency={c.urgency} />
              {NEXT_STATUS[c.status] && (
                <button
                  onClick={() => advance(c)}
                  className="text-xs border border-ink/20 px-3 py-1.5 hover:bg-sand transition-colors"
                >
                  {NEXT_LABEL[c.status]}
                </button>
              )}
            </div>
          </div>
        ))}
        {complaints && complaints.length === 0 && (
          <p className="text-ink/50 text-sm py-8">No complaints yet.</p>
        )}
      </div>
    </div>
  );
}
