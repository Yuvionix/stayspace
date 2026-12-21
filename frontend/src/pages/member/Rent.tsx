import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { listInvoices, recordRentPayment, uploadPaymentProof, getReceipt, listMyPendingPayments } from "../../api/client";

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
  const { data: invoices } = useQuery({ queryKey: ["my-invoices"], queryFn: listInvoices });
  const { data: pendingPayments } = useQuery({ queryKey: ["my-pending-payments"], queryFn: listMyPendingPayments });
  const [payingId, setPayingId] = useState<number | null>(null);
  const [receipt, setReceipt] = useState<any>(null);
  const [proofFiles, setProofFiles] = useState<Record<number, File | null>>({});
  const [message, setMessage] = useState<string | null>(null);

  async function onPay(invoiceId: number, amountDue: number) {
    setPayingId(invoiceId);
    try {
      const payment = await recordRentPayment({ invoice_id: invoiceId, amount: amountDue, method: "upi" });
      const proof = proofFiles[invoiceId];
      await queryClient.invalidateQueries({ queryKey: ["my-pending-payments"] });
      if (proof) {
        try {
          await uploadPaymentProof(payment.id, proof);
          setProofFiles((current) => ({ ...current, [invoiceId]: null }));
          await queryClient.invalidateQueries({ queryKey: ["my-pending-payments"] });
        } catch {
          setMessage("Payment reported, but proof upload failed. You can retry the upload below.");
          return;
        }
      }
      setMessage(proof ? "Payment reported and proof uploaded. Awaiting verification." : "Payment reported and awaiting verification.");
      queryClient.invalidateQueries({ queryKey: ["my-invoices"] });
    } catch {
      setMessage("Could not report payment. Check your connection or whether a payment is already pending.");
      await queryClient.invalidateQueries({ queryKey: ["my-pending-payments"] });
    } finally {
      setPayingId(null);
    }
  }

  async function onUploadPending(paymentId: number, invoiceId: number) {
    const proof = proofFiles[invoiceId];
    if (!proof) { setMessage("Choose a proof file first."); return; }
    try {
      await uploadPaymentProof(paymentId, proof);
      setProofFiles(current => ({ ...current, [invoiceId]: null }));
      await queryClient.invalidateQueries({ queryKey: ["my-pending-payments"] });
      setMessage("Proof uploaded. Your payment is awaiting verification.");
    } catch { setMessage("Could not upload proof. Please try again."); }
  }

  async function onViewReceipt(invoiceId: number) {
    const data = await getReceipt(invoiceId);
    setReceipt(data);
  }

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">My Rent</h1>
      <p className="text-ink/60 mb-8">Your invoice history and payments.</p>

      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-ink/50 hairline">
            <th className="py-2 font-normal">Period</th>
            <th className="py-2 font-normal">Amount</th>
            <th className="py-2 font-normal">Status</th>
            <th className="py-2 font-normal"></th>
          </tr>
        </thead>
        <tbody>
          {(invoices ?? []).map((inv) => (
            <tr key={inv.id} className="hairline">
              <td className="py-2">{inv.period}</td>
              <td className="py-2 number">₹{inv.amount.toLocaleString("en-IN")}</td>
              <td className={`py-2 capitalize ${STATUS_COLOR[inv.status]}`}>{inv.status.replace("_", " ")}</td>
              <td className="py-2 flex gap-2">
                {inv.status !== "paid" && inv.status !== "waived" && !pendingPayments?.some(p => p.invoice_id === inv.id && p.proof_filename) && <label className="text-xs border border-ink/20 px-3 py-1 cursor-pointer">Choose proof<input type="file" accept="image/jpeg,image/png,application/pdf" className="hidden" onChange={(e) => setProofFiles((current) => ({ ...current, [inv.id]: e.target.files?.[0] ?? null }))} /></label>}
                {pendingPayments?.filter(p => p.invoice_id === inv.id).map(p => <span key={p.id} className="text-xs">Awaiting verification {p.proof_filename ? "· proof uploaded" : <button className="underline" onClick={() => onUploadPending(p.id, inv.id)}>Upload selected proof</button>}</span>)}
                {inv.status !== "paid" && inv.status !== "waived" && !pendingPayments?.some(p => p.invoice_id === inv.id) && (
                  <button
                    onClick={() => onPay(inv.id, inv.amount_due)}
                    disabled={payingId === inv.id}
                    className="text-xs bg-forest text-paper px-3 py-1 hover:bg-forest-dark transition-colors disabled:opacity-50"
                  >
                    {payingId === inv.id ? "..." : "Report payment"}
                  </button>
                )}
                <button onClick={() => onViewReceipt(inv.id)} className="text-xs border border-ink/20 px-3 py-1 hover:bg-sand transition-colors">
                  Receipt
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {invoices && invoices.length === 0 && <p className="text-ink/50 text-sm py-8">No invoices yet.</p>}
      {message && <p className="text-sm text-forest-dark mt-4">{message}</p>}

      {receipt && (
        <div className="mt-8 border border-ink/10 p-5 max-w-sm">
          <p className="font-serif text-lg mb-2">Receipt — {receipt.period}</p>
          <p className="text-sm">Amount: ₹{receipt.amount.toLocaleString("en-IN")}</p>
          <p className="text-sm">Paid: ₹{receipt.amount_paid.toLocaleString("en-IN")}</p>
          <p className="text-sm capitalize">Status: {receipt.status.replace("_", " ")}</p>
          <div className="mt-3 text-xs text-ink/60">
            {receipt.payments.map((p: any, i: number) => (
              <p key={i}>₹{p.amount} via {p.method} on {new Date(p.paid_at).toLocaleDateString()}</p>
            ))}
          </div>
          <button onClick={() => setReceipt(null)} className="text-xs text-ink/50 underline mt-3">Close</button>
        </div>
      )}
    </div>
  );
}
