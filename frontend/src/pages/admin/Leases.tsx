import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, listLeases, listAllUnits, updateLeaseStatus, recordDeposit, User } from "../../api/client";

const STATUS_COLOR: Record<string, string> = {
  draft: "text-ink/50",
  active: "text-forest-dark",
  notice_given: "text-ochre",
  terminated: "text-ink/40",
};

export default function Leases() {
  const queryClient = useQueryClient();
  const { data: leases } = useQuery({ queryKey: ["all-leases"], queryFn: listLeases });
  const { data: units } = useQuery({ queryKey: ["all-units"], queryFn: listAllUnits });
  const { data: users } = useQuery({
    queryKey: ["users"],
    queryFn: async () => (await api.get<User[]>("/users")).data,
  });
  const [errorFor, setErrorFor] = useState<Record<number, string>>({});

  const unitById = new Map((units ?? []).map((u) => [u.id, u]));
  const userById = new Map((users ?? []).map((u) => [u.id, u]));

  async function activate(leaseId: number) {
    try {
      await updateLeaseStatus(leaseId, "active");
      await recordDeposit(leaseId).catch(() => {});
      queryClient.invalidateQueries({ queryKey: ["all-leases"] });
      queryClient.invalidateQueries({ queryKey: ["all-units"] });
    } catch (err: any) {
      setErrorFor((prev) => ({ ...prev, [leaseId]: err?.response?.data?.detail ?? "Couldn't activate this lease." }));
    }
  }

  async function terminate(leaseId: number) {
    await updateLeaseStatus(leaseId, "terminated");
    queryClient.invalidateQueries({ queryKey: ["all-leases"] });
    queryClient.invalidateQueries({ queryKey: ["all-units"] });
  }

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Leases</h1>
      <p className="text-ink/60 mb-8">Activate a lease to move a tenant in — this also records their deposit.</p>

      <div className="flex flex-col">
        {(leases ?? []).map((lease) => {
          const unit = unitById.get(lease.unit_id);
          const tenant = userById.get(lease.tenant_id);
          return (
            <div key={lease.id} className="hairline py-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm">
                    {tenant?.name ?? `Tenant #${lease.tenant_id}`} — Unit {unit?.unit_number ?? lease.unit_id}
                  </p>
                  <p className="text-xs text-ink/50 mt-0.5">
                    {lease.start_date}{lease.end_date ? ` – ${lease.end_date}` : ""} · ₹{lease.monthly_rent}/mo
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className={`text-xs capitalize ${STATUS_COLOR[lease.status]}`}>{lease.status.replace("_", " ")}</span>
                  {lease.status === "draft" && (
                    <button onClick={() => activate(lease.id)} className="text-xs bg-forest text-paper px-3 py-1.5 hover:bg-forest-dark transition-colors">
                      Activate (move in)
                    </button>
                  )}
                  {(lease.status === "active" || lease.status === "notice_given") && (
                    <button onClick={() => terminate(lease.id)} className="text-xs border border-urgent text-urgent px-3 py-1.5 hover:bg-urgent/10 transition-colors">
                      Terminate
                    </button>
                  )}
                </div>
              </div>
              {errorFor[lease.id] && <p className="text-urgent text-xs mt-2">{errorFor[lease.id]}</p>}
            </div>
          );
        })}
        {leases && leases.length === 0 && <p className="text-ink/50 text-sm py-8">No leases yet — send an invitation first.</p>}
      </div>
    </div>
  );
}
