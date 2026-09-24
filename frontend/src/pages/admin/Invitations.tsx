import { FormEvent, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { listAllUnits, createInvitation, listInvitations } from "../../api/client";

const STATUS_COLOR: Record<string, string> = {
  pending: "text-ochre",
  accepted: "text-forest-dark",
  expired: "text-urgent",
};

export default function Invitations() {
  const queryClient = useQueryClient();
  const { data: units } = useQuery({ queryKey: ["all-units"], queryFn: listAllUnits });
  const { data: invitations } = useQuery({ queryKey: ["invitations"], queryFn: listInvitations });

  const [form, setForm] = useState({ name: "", email: "", unit_id: "", monthly_rent: "" });
  const [sending, setSending] = useState(false);
  const [lastLink, setLastLink] = useState<string | null>(null);

  const availableUnits = (units ?? []).filter((u) => u.status === "available");

  async function onSend(e: FormEvent) {
    e.preventDefault();
    if (!form.name || !form.email || !form.unit_id) return;
    setSending(true);
    try {
      const invite = await createInvitation({
        name: form.name, email: form.email, unit_id: Number(form.unit_id),
        monthly_rent: form.monthly_rent ? Number(form.monthly_rent) : undefined,
      });
      setLastLink(`${window.location.origin}/invite/${invite.token}`);
      setForm({ name: "", email: "", unit_id: "", monthly_rent: "" });
      queryClient.invalidateQueries({ queryKey: ["invitations"] });
    } finally {
      setSending(false);
    }
  }

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Invitations</h1>
      <p className="text-ink/60 mb-8">Invite a prospective tenant to a specific unit — they accept, then you create the lease.</p>

      <div className="grid grid-cols-2 gap-10">
        <div>
          <h2 className="font-serif text-xl mb-3">Send an invitation</h2>
          <form onSubmit={onSend} className="flex flex-col gap-3 max-w-sm">
            <input
              className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              placeholder="Tenant's full name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
            <input
              className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              placeholder="Email"
              type="email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
            <select
              className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              value={form.unit_id}
              onChange={(e) => setForm({ ...form, unit_id: e.target.value })}
            >
              <option value="">Select an available unit...</option>
              {availableUnits.map((u) => (
                <option key={u.id} value={u.id}>Unit {u.unit_number} — ₹{u.monthly_rent}/mo</option>
              ))}
            </select>
            <input
              className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              placeholder="Proposed monthly rent (optional)"
              type="number"
              value={form.monthly_rent}
              onChange={(e) => setForm({ ...form, monthly_rent: e.target.value })}
            />
            <button
              type="submit"
              disabled={sending}
              className="bg-forest text-paper py-2 hover:bg-forest-dark transition-colors disabled:opacity-50 self-start px-6"
            >
              {sending ? "Sending..." : "Send invitation"}
            </button>
          </form>
          {lastLink && (
            <div className="mt-4 text-xs bg-sand/40 p-3 break-all">
              No email is wired up yet — share this link with the tenant directly:<br />
              <span className="text-forest-dark">{lastLink}</span>
            </div>
          )}
        </div>

        <div>
          <h2 className="font-serif text-xl mb-3">Sent invitations</h2>
          <div className="flex flex-col">
            {(invitations ?? []).map((inv) => (
              <div key={inv.id} className="hairline py-3 flex items-center justify-between">
                <div>
                  <p className="text-sm">{inv.name}</p>
                  <p className="text-xs text-ink/50">{inv.email}</p>
                </div>
                <span className={`text-xs capitalize ${STATUS_COLOR[inv.status]}`}>{inv.status}</span>
              </div>
            ))}
            {invitations && invitations.length === 0 && (
              <p className="text-ink/50 text-sm py-6">No invitations sent yet.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
