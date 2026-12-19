import { FormEvent, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { listInvoices, generateInvoices, markOverdueInvoices, recordRentPayment, listLeases, listAllUnits, listPendingPayments, verifyPayment, rejectPayment, paymentProofUrl, api, User } from "../../api/client";

const STATUS_COLOR: Record<string, string> = {
  upcoming: "text-ink/50",
  due: "text-ochre",
  partially_paid: "text-ochre",
  paid: "text-forest-dark",
  overdue: "text-urgent",
  waived: "text-ink/40",
};

export default function Rent() {
  const queryClient = useQueryClient();
  const { data: invoices } = useQuery({ queryKey: ["all-invoices"], queryFn: listInvoices });
  const { data: pendingPayments } = useQuery({ queryKey: ["pending-payments"], queryFn: listPendingPayments });
  const [paymentMessage, setPaymentMessage] = useState("");
  const [reviewingId, setReviewingId] = useState<number | null>(null);
  const { data: leases } = useQuery({ queryKey: ["all-leases"], queryFn: listLeases });
  const { data: units } = useQuery({ queryKey: ["all-units"], queryFn: listAllUnits });
  const { data: users } = useQuery({ queryKey: ["users"], queryFn: async () => (await api.get<User[]>("/users")).data });

  const leaseById = new Map((leases ?? []).map((l) => [l.id, l]));
  const userById = new Map((users ?? []).map((u) => [u.id, u]));

  const [period, setPeriod] = useState("");
  const [tenantName, setTenantName] = useState("");
  const [amount, setAmount] = useState("");
  const [unitId, setUnitId] = useState("");
  const [generating, setGenerating] = useState(false);
  const [genMsg, setGenMsg] = useState<string | null>(null);

  async function onGenerate(e: FormEvent) {
    e.preventDefault();
    if (!period) return;
    setGenerating(true);
    try {
      const created = await generateInvoices({
        period,
        tenant_name: tenantName || undefined,
        amount: amount ? Number(amount) : undefined,
        unit_id: unitId ? Number(unitId) : undefined,
      });
      setGenMsg(created.length > 0 ? `Generated ${created.length} invoice(s) for ${period}.` : `All active leases already had an invoice for ${period}.`);
      queryClient.invalidateQueries({ queryKey: ["all-invoices"] });
    } finally {
      setGenerating(false);
    }
  }

  async function onMarkOverdue() {
    await markOverdueInvoices();
    queryClient.invalidateQueries({ queryKey: ["all-invoices"] });
  }

  async function onRecordPayment(invoiceId: number) {
    const amountStr = window.prompt("Amount received:");
    if (!amountStr) return;
    await recordRentPayment({ invoice_id: invoiceId, amount: Number(amountStr), method: "cash" });
    queryClient.invalidateQueries({ queryKey: ["all-invoices"] });
  }

  async function onVerify(id: number) {
    if (!window.confirm("Have you checked your bank or cash records and confirmed this payment was received?")) return;
    setReviewingId(id); setPaymentMessage("");
    try {
      await verifyPayment(id);
      await Promise.all([queryClient.invalidateQueries({ queryKey: ["pending-payments"] }), queryClient.invalidateQueries({ queryKey: ["all-invoices"] })]);
      setPaymentMessage("Payment verified.");
    } catch { setPaymentMessage("Could not verify payment. Refresh and try again."); }
    finally { setReviewingId(null); }
  }

  async function onProof(id: number) {
    try {
      const url = await paymentProofUrl(id);
      const anchor = document.createElement("a");
      anchor.href = url; anchor.download = "payment-proof"; anchor.click();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch { setPaymentMessage("Could not open payment proof."); }
  }

  async function onReject(id: number) {
    const reason = window.prompt("Why could this payment not be verified? This will be shown to the tenant.");
    if (!reason?.trim()) return;
    setReviewingId(id); setPaymentMessage("");
    try {
      await rejectPayment(id, reason.trim());
      await queryClient.invalidateQueries({ queryKey: ["pending-payments"] });
      setPaymentMessage("Payment report rejected. The tenant can submit it again.");
    } catch { setPaymentMessage("Could not reject the payment. Refresh and try again."); }
    finally { setReviewingId(null); }
  }

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Rent</h1>
      <p className="text-ink/60 mb-8">Generate monthly invoices and record payments as they come in.</p>

      <section className="mb-8" aria-labelledby="pending-payments">
        <h2 id="pending-payments" className="font-serif text-xl mb-2">Payments awaiting verification</h2>
        {paymentMessage && <p role="status" className="text-sm mb-2">{paymentMessage}</p>}
        {pendingPayments?.length === 0 && <p className="text-sm text-ink/60">No payments awaiting verification.</p>}
        {(pendingPayments ?? []).map(payment => <div key={payment.id} className="border border-ink/10 p-3 mb-2 flex flex-wrap items-center gap-3 text-sm">
          <span>Invoice #{payment.invoice_id} · ₹{payment.amount.toLocaleString("en-IN")} · {payment.method}</span>
          {payment.reference && <span>Reference: {payment.reference}</span>}
          {payment.proof_filename && <button className="underline" onClick={() => onProof(payment.id)}>Download proof</button>}
          <button disabled={reviewingId !== null} className="bg-forest text-paper px-3 py-1 disabled:opacity-50" onClick={() => onVerify(payment.id)}>{reviewingId === payment.id ? "Verifying…" : "Mark verified"}</button>
          <button disabled={reviewingId !== null} className="border border-ink/20 px-3 py-1 disabled:opacity-50" onClick={() => onReject(payment.id)}>Reject</button>
        </div>)}
      </section>

      <div className="flex flex-wrap items-end gap-4 mb-10">
        <form onSubmit={onGenerate} className="flex items-end gap-2">
          <label className="text-sm">
            Invoice date (DD-MM-YYYY)
            <input
              className="mt-1 border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              placeholder="05-11-2026"
              value={period}
              onChange={(e) => setPeriod(e.target.value)}
            />
          </label>
          <label className="text-sm">
            Renter name (optional for all active leases)
            <input className="mt-1 border border-ink/20 bg-white px-3 py-2" placeholder="Aarav Iyer" value={tenantName} onChange={(e) => setTenantName(e.target.value)} />
          </label>
          <label className="text-sm">
            Amount for manual invoice
            <input className="mt-1 border border-ink/20 bg-white px-3 py-2 w-36" type="number" min="0" placeholder="22000" value={amount} onChange={(e) => setAmount(e.target.value)} />
          </label>
          <label className="text-sm">
            Flat / room
            <select className="mt-1 border border-ink/20 bg-white px-3 py-2" value={unitId} onChange={(e) => setUnitId(e.target.value)}>
              <option value="">Any / manual</option>
              {(units ?? []).map((unit) => <option key={unit.id} value={unit.id}>{unit.unit_number}</option>)}
            </select>
          </label>
          <button type="submit" disabled={generating} className="bg-forest text-paper py-2 px-4 hover:bg-forest-dark transition-colors disabled:opacity-50">
            {generating ? "Generating..." : "Generate invoices"}
          </button>
        </form>
        <button onClick={onMarkOverdue} className="text-sm border border-ink/20 px-4 py-2 hover:bg-sand transition-colors">
          Mark overdue invoices
        </button>
        {genMsg && <p className="text-sm text-ink/60">{genMsg}</p>}
      </div>

      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-ink/50 hairline">
            <th className="py-2 font-normal">Tenant</th>
            <th className="py-2 font-normal">Period</th>
            <th className="py-2 font-normal">Amount</th>
            <th className="py-2 font-normal">Status</th>
            <th className="py-2 font-normal"></th>
          </tr>
        </thead>
        <tbody>
          {(invoices ?? []).map((inv) => {
            const lease = inv.lease_id ? leaseById.get(inv.lease_id) : undefined;
            const tenant = lease ? userById.get(lease.tenant_id) : null;
            return (
              <tr key={inv.id} className="hairline">
                <td className="py-2">{tenant?.name ?? `Lease #${inv.lease_id}`}</td>
                <td className="py-2">{inv.period}</td>
                <td className="py-2 number">₹{inv.amount_due.toLocaleString("en-IN")} due</td>
                <td className={`py-2 capitalize ${STATUS_COLOR[inv.status]}`}>{inv.status.replace("_", " ")}</td>
                <td className="py-2">
                  {inv.status !== "paid" && inv.status !== "waived" && (
                    <button onClick={() => onRecordPayment(inv.id)} className="text-xs border border-ink/20 px-3 py-1 hover:bg-sand transition-colors">
                      Record payment
                    </button>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {invoices && invoices.length === 0 && <p className="text-ink/50 text-sm py-8">No invoices generated yet.</p>}
    </div>
  );
}
