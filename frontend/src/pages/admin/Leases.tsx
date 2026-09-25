import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, listLeases, listAllUnits, updateLeaseStatus, recordDeposit, createLease, User } from "../../api/client";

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
  const [form, setForm] = useState({ tenantId: "", unitId: "", startDate: "", rent: "", deposit: "" });
  const [formError, setFormError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);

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

  async function assignRenter(event: React.FormEvent) {
    event.preventDefault();
    setFormError(null);
    if (!form.tenantId || !form.unitId || !form.startDate || !form.rent) return setFormError("Renter, flat/room, move-in date, and rent are required.");
    setCreating(true);
    try {
      await createLease({ unit_id: Number(form.unitId), tenant_id: Number(form.tenantId), start_date: form.startDate, monthly_rent: Number(form.rent), deposit_amount: Number(form.deposit || 0) });
      setForm({ tenantId: "", unitId: "", startDate: "", rent: "", deposit: "" });
      queryClient.invalidateQueries({ queryKey: ["all-leases"] });
    } catch (err: any) { setFormError(err?.response?.data?.detail ?? "Could not assign this renter."); }
    finally { setCreating(false); }
  }

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Leases</h1>
      <p className="text-ink/60 mb-8">Activate a lease to move a tenant in — this also records their deposit.</p>

      <form onSubmit={assignRenter} className="border border-ink/10 bg-sand/30 p-4 mb-8 grid grid-cols-5 gap-3 items-end">
        <label className="text-xs">Renter<select className="mt-1 w-full border border-ink/20 bg-white px-2 py-2" value={form.tenantId} onChange={(e) => setForm({ ...form, tenantId: e.target.value })}><option value="">Select renter</option>{(users ?? []).filter((user) => ["member", "tenant", "student"].includes(user.role)).map((user) => <option key={user.id} value={user.id}>{user.name} · {user.email}</option>)}</select></label>
        <label className="text-xs">Flat / room<select className="mt-1 w-full border border-ink/20 bg-white px-2 py-2" value={form.unitId} onChange={(e) => setForm({ ...form, unitId: e.target.value })}><option value="">Select unit</option>{(units ?? []).filter((unit) => unit.status !== "occupied").map((unit) => <option key={unit.id} value={unit.id}>{unit.unit_number} · {unit.status}</option>)}</select></label>
        <label className="text-xs">Move-in date<input required type="date" className="mt-1 w-full border border-ink/20 bg-white px-2 py-2" value={form.startDate} onChange={(e) => setForm({ ...form, startDate: e.target.value })} /></label>
        <label className="text-xs">Monthly rent<input type="number" min="0" className="mt-1 w-full border border-ink/20 bg-white px-2 py-2" value={form.rent} onChange={(e) => setForm({ ...form, rent: e.target.value })} /></label>
        <label className="text-xs">Deposit<input type="number" min="0" className="mt-1 w-full border border-ink/20 bg-white px-2 py-2" value={form.deposit} onChange={(e) => setForm({ ...form, deposit: e.target.value })} /></label>
        <button disabled={creating} className="bg-forest text-paper px-4 py-2 text-sm col-span-1">{creating ? "Assigning..." : "Assign renter"}</button>
        {formError && <p className="text-urgent text-xs col-span-5">{formError}</p>}
      </form>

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
