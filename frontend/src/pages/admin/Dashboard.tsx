import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  listAllUnits, listLeases, listInvoices, listMaintenanceRequests, listAllDocuments, listInvitations, listNotifications, api, User,
} from "../../api/client";

export default function Dashboard() {
  const { data: units } = useQuery({ queryKey: ["all-units"], queryFn: listAllUnits });
  const { data: leases } = useQuery({ queryKey: ["all-leases"], queryFn: listLeases });
  const { data: invoices } = useQuery({ queryKey: ["all-invoices"], queryFn: listInvoices });
  const { data: maintenance } = useQuery({ queryKey: ["all-maintenance"], queryFn: listMaintenanceRequests });
  const { data: pendingDocs } = useQuery({ queryKey: ["pending-docs"], queryFn: () => listAllDocuments("pending") });
  const { data: invitations } = useQuery({ queryKey: ["invitations"], queryFn: listInvitations });
  const { data: users } = useQuery({ queryKey: ["users"], queryFn: async () => (await api.get<User[]>("/users")).data });
  const { data: notifications } = useQuery({ queryKey: ["notifications"], queryFn: listNotifications });

  const totalUnits = units?.length ?? 0;
  const occupied = (units ?? []).filter((u) => u.status === "occupied").length;
  const available = (units ?? []).filter((u) => u.status === "available").length;

  const activeLeases = (leases ?? []).filter((l) => l.status === "active" || l.status === "notice_given");
  const noticeGiven = (leases ?? []).filter((l) => l.status === "notice_given").length;

  const expectedThisMonth = activeLeases.reduce((sum, l) => sum + l.monthly_rent, 0);
  const collected = (invoices ?? []).reduce((sum, i) => sum + i.amount_paid, 0);
  const overdueInvoices = (invoices ?? []).filter((i) => i.status === "overdue");
  const overdueAmount = overdueInvoices.reduce((sum, i) => sum + i.amount_due, 0);
  const unitById = new Map((units ?? []).map((unit) => [unit.id, unit]));
  const userById = new Map((users ?? []).map((user) => [user.id, user]));

  const urgentMaintenance = (maintenance ?? []).filter((m) => m.priority === "emergency" || m.priority === "urgent");
  const openMaintenance = (maintenance ?? []).filter((m) => !["resolved", "closed"].includes(m.status));

  const pendingInvitations = (invitations ?? []).filter((i) => i.status === "pending").length;

  const attentionItems = [
    ...overdueInvoices.map((i) => {
      const lease = leases?.find((item) => item.id === i.lease_id);
      const unit = lease ? unitById.get(lease.unit_id) : null;
      const tenant = lease ? userById.get(lease.tenant_id) : null;
      return { text: `Rent overdue: ${tenant?.name ?? i.tenant_name ?? "Renter"} · ${unit?.unit_number ?? i.unit_number ?? "Unassigned"} · ₹${i.amount_due.toLocaleString("en-IN")} (${i.period})`, tone: "urgent" as const };
    }),
    ...urgentMaintenance.map((m) => ({ text: `${m.priority === "emergency" ? "Emergency" : "Urgent"} maintenance: ${m.title}`, tone: "urgent" as const })),
    ...(pendingDocs ?? []).map((d) => ({ text: `Document pending review: ${d.original_filename}`, tone: "ochre" as const })),
    ...(available > 0 ? [{ text: `${available} unit(s) sitting vacant`, tone: "ochre" as const }] : []),
  ];

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Dashboard</h1>
      <p className="text-ink/60 mb-8">What needs your attention today.</p>

      <div className="grid grid-cols-4 gap-4 mb-10">
        <div className="border border-ink/10 bg-sand/40 px-5 py-4">
          <p className="text-xs uppercase tracking-wide text-ink/50">Expected this month</p>
          <p className="number text-2xl mt-1 text-forest-dark">₹{expectedThisMonth.toLocaleString("en-IN")}</p>
        </div>
        <div className="border border-ink/10 bg-sand/40 px-5 py-4">
          <p className="text-xs uppercase tracking-wide text-ink/50">Collected (all-time)</p>
          <p className="number text-2xl mt-1 text-forest-dark">₹{collected.toLocaleString("en-IN")}</p>
        </div>
        <div className="border border-ink/10 bg-sand/40 px-5 py-4">
          <p className="text-xs uppercase tracking-wide text-ink/50">Overdue rent</p>
          <p className="number text-2xl mt-1 text-urgent">₹{overdueAmount.toLocaleString("en-IN")}</p>
        </div>
        <div className="border border-ink/10 bg-sand/40 px-5 py-4">
          <p className="text-xs uppercase tracking-wide text-ink/50">Occupancy</p>
          <p className="number text-2xl mt-1 text-forest-dark">{occupied}/{totalUnits}</p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-10">
        <div>
          <h2 className="font-serif text-xl mb-3">Needs your attention</h2>
          <div className="flex flex-col">
            {attentionItems.map((item, i) => (
              <div key={i} className="hairline py-3 flex items-center gap-2">
                <span className={`w-2 h-2 rounded-full shrink-0 ${item.tone === "urgent" ? "bg-urgent" : "bg-ochre"}`} />
                <p className="text-sm">{item.text}</p>
              </div>
            ))}
            {attentionItems.length === 0 && <p className="text-ink/50 text-sm py-4">Nothing needs attention right now.</p>}
          </div>
        </div>

        <div>
          <h2 className="font-serif text-xl mb-3">Snapshot</h2>
          <table className="w-full text-sm">
            <tbody>
              <tr className="hairline"><td className="py-2 text-ink/60">Vacant units</td><td className="py-2 text-right number">{available}</td></tr>
              <tr className="hairline"><td className="py-2 text-ink/60">Active leases</td><td className="py-2 text-right number">{activeLeases.length}</td></tr>
              <tr className="hairline"><td className="py-2 text-ink/60">Move-outs in progress</td><td className="py-2 text-right number">{noticeGiven}</td></tr>
              <tr className="hairline"><td className="py-2 text-ink/60">Open maintenance</td><td className="py-2 text-right number">{openMaintenance.length}</td></tr>
              <tr className="hairline"><td className="py-2 text-ink/60">Documents awaiting review</td><td className="py-2 text-right number">{(pendingDocs ?? []).length}</td></tr>
              <tr className="hairline"><td className="py-2 text-ink/60">Pending invitations</td><td className="py-2 text-right number">{pendingInvitations}</td></tr>
            </tbody>
          </table>
          {available > 0 && <p className="text-xs text-ink/60 mt-4">Vacant: {(units ?? []).filter((unit) => unit.status === "available").map((unit) => unit.unit_number).join(", ")}</p>}
          <div className="flex gap-3 mt-4 text-xs">
            <Link to="/admin/invitations" className="border border-ink/20 px-3 py-1.5 hover:bg-sand transition-colors">Send invitation</Link>
            <Link to="/admin/rent" className="border border-ink/20 px-3 py-1.5 hover:bg-sand transition-colors">Generate rent</Link>
            <Link to="/admin/maintenance" className="border border-ink/20 px-3 py-1.5 hover:bg-sand transition-colors">View maintenance</Link>
          </div>
          <h2 className="font-serif text-xl mt-10 mb-3">Recent notifications</h2>
          <div className="flex flex-col">
            {(notifications ?? []).slice(0, 5).map((notification) => (
              <div key={notification.id} className="hairline py-2 text-sm">
                <span className={notification.is_read ? "text-ink/50" : "text-ink"}>{notification.title}</span>
                <p className="text-xs text-ink/50">{notification.message}</p>
              </div>
            ))}
            {notifications && notifications.length === 0 && <p className="text-sm text-ink/50">No notifications yet.</p>}
          </div>
        </div>
      </div>
    </div>
  );
}
