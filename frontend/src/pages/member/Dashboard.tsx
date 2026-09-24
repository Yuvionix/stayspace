import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { listLeases, listInvoices, listMaintenanceRequests } from "../../api/client";

const LEASE_STATUS_LABEL: Record<string, string> = {
  draft: "Pending move-in",
  active: "Active",
  notice_given: "Move-out in progress",
  terminated: "Ended",
};

export default function Dashboard() {
  const { data: leases } = useQuery({ queryKey: ["my-leases"], queryFn: listLeases });
  const { data: invoices } = useQuery({ queryKey: ["my-invoices"], queryFn: listInvoices });
  const { data: maintenance } = useQuery({ queryKey: ["my-maintenance"], queryFn: listMaintenanceRequests });

  const currentLease = (leases ?? []).find((l) => l.status === "active" || l.status === "notice_given") ?? leases?.[0];
  const pendingInvoice = (invoices ?? []).find((i) => i.status !== "paid" && i.status !== "waived");
  const openMaintenance = (maintenance ?? []).filter((m) => !["resolved", "closed"].includes(m.status));

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">My Rental</h1>

      {currentLease ? (
        <div className="border border-ink/10 bg-sand/40 px-5 py-4 mb-6">
          <p className="text-xs uppercase tracking-wide text-ink/50">Lease status</p>
          <p className="font-serif text-xl mt-1">{LEASE_STATUS_LABEL[currentLease.status]}</p>
          <p className="text-sm text-ink/60 mt-1">
            Since {currentLease.start_date} · ₹{currentLease.monthly_rent.toLocaleString("en-IN")}/month
          </p>
        </div>
      ) : (
        <p className="text-ink/50 text-sm mb-6">No lease on file yet — check with the Yadav Stays office.</p>
      )}

      <div className="border border-ink/10 px-5 py-4 mb-8">
        <p className="text-xs uppercase tracking-wide text-ink/50">Rent</p>
        {pendingInvoice ? (
          <>
            <p className="font-serif text-xl mt-1 text-urgent">₹{pendingInvoice.amount_due.toLocaleString("en-IN")} due</p>
            <p className="text-sm text-ink/60 mt-1">{pendingInvoice.period} — due {pendingInvoice.due_date}</p>
          </>
        ) : (
          <p className="font-serif text-xl mt-1 text-forest-dark">All caught up</p>
        )}
        <Link to="/member/rent" className="inline-block mt-3 text-xs bg-forest text-paper px-4 py-2 hover:bg-forest-dark transition-colors">
          View rent &amp; pay
        </Link>
      </div>

      <div className="grid grid-cols-3 gap-3">
        <Link to="/member/maintenance" className="border border-ink/10 px-4 py-3 hover:border-forest transition-colors">
          <p className="text-sm">Raise maintenance</p>
          {openMaintenance.length > 0 && <p className="text-xs text-ochre mt-1">{openMaintenance.length} open</p>}
        </Link>
        <Link to="/member/complaints" className="border border-ink/10 px-4 py-3 hover:border-forest transition-colors">
          <p className="text-sm">Raise a complaint</p>
        </Link>
        <Link to="/member/documents" className="border border-ink/10 px-4 py-3 hover:border-forest transition-colors">
          <p className="text-sm">My documents</p>
        </Link>
      </div>
    </div>
  );
}
