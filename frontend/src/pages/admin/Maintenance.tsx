import { useQuery, useQueryClient } from "@tanstack/react-query";
import { listMaintenanceRequests, advanceMaintenanceStatus } from "../../api/client";

const PRIORITY_COLOR: Record<string, string> = {
  normal: "bg-forest",
  high: "bg-ochre",
  urgent: "bg-urgent",
  emergency: "bg-urgent",
};

const NEXT_LABEL: Record<string, string> = {
  open: "Assign",
  assigned: "Start work",
  in_progress: "Mark resolved",
  waiting_for_parts: "Resume",
  resolved: "Close",
};

export default function Maintenance() {
  const queryClient = useQueryClient();
  const { data: requests } = useQuery({ queryKey: ["all-maintenance"], queryFn: listMaintenanceRequests });

  async function advance(id: number) {
    await advanceMaintenanceStatus(id);
    queryClient.invalidateQueries({ queryKey: ["all-maintenance"] });
  }

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Maintenance</h1>
      <p className="text-ink/60 mb-8">Emergency and urgent issues surface first — AI-categorized from the tenant's description.</p>

      <div className="flex flex-col">
        {(requests ?? []).map((r) => (
          <div key={r.id} className="hairline py-4 flex items-start justify-between gap-4">
            <div className="flex items-start gap-3">
              <span className={`w-2 h-2 rounded-full mt-1.5 shrink-0 ${PRIORITY_COLOR[r.priority]}`} />
              <div>
                <p className="text-sm">{r.title}</p>
                <p className="text-xs text-ink/50 mt-0.5">{r.description}</p>
                <p className="text-xs text-ink/40 mt-1 capitalize">{r.property_name ? `${r.property_name} · ` : ""}{r.unit_number ? `Unit ${r.unit_number} · ` : ""}{r.category} · {r.priority} · {r.status.replace("_", " ")}</p>
              </div>
            </div>
            {NEXT_LABEL[r.status] && (
              <button onClick={() => advance(r.id)} className="text-xs border border-ink/20 px-3 py-1.5 hover:bg-sand transition-colors shrink-0">
                {NEXT_LABEL[r.status]}
              </button>
            )}
          </div>
        ))}
        {requests && requests.length === 0 && <p className="text-ink/50 text-sm py-8">No maintenance requests yet.</p>}
      </div>
    </div>
  );
}
