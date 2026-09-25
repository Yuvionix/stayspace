import { FormEvent, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { listLeases, listDeposits, recordDeposit, computeSettlement, finalizeSettlement, api, User, Settlement } from "../../api/client";

function SettlementPanel({ leaseId }: { leaseId: number }) {
  const [outstandingRent, setOutstandingRent] = useState("0");
  const [deductions, setDeductions] = useState("0");
  const [notes, setNotes] = useState("");
  const [settlement, setSettlement] = useState<Settlement | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function onCompute(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const result = await computeSettlement(leaseId, {
        outstanding_rent: Number(outstandingRent),
        damage_deductions: Number(deductions),
        deduction_notes: notes || undefined,
      });
      setSettlement(result);
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Couldn't compute settlement.");
    }
  }

  async function onFinalize() {
    if (!settlement) return;
    const result = await finalizeSettlement(settlement.id);
    setSettlement(result);
  }

  return (
    <div className="border border-ink/10 p-4 mt-2">
      <form onSubmit={onCompute} className="flex flex-wrap items-end gap-3">
        <label className="text-xs">
          Outstanding rent
          <input className="mt-1 block w-28 border border-ink/20 bg-white px-2 py-1 text-sm" type="number"
                 value={outstandingRent} onChange={(e) => setOutstandingRent(e.target.value)} />
        </label>
        <label className="text-xs">
          Damage deductions
          <input className="mt-1 block w-28 border border-ink/20 bg-white px-2 py-1 text-sm" type="number"
                 value={deductions} onChange={(e) => setDeductions(e.target.value)} />
        </label>
        <label className="text-xs flex-1 min-w-[10rem]">
          Reason (required if deducting)
          <input className="mt-1 block w-full border border-ink/20 bg-white px-2 py-1 text-sm"
                 value={notes} onChange={(e) => setNotes(e.target.value)} />
        </label>
        <button className="text-xs bg-forest text-paper px-3 py-1.5">Compute</button>
      </form>
      {error && <p className="text-urgent text-xs mt-2">{error}</p>}
      {settlement && (
        <div className="mt-3 text-sm">
          <p>Refund: <span className="number text-forest-dark">₹{settlement.refund_amount.toLocaleString("en-IN")}</span></p>
          {!settlement.finalized ? (
            <button onClick={onFinalize} className="text-xs bg-urgent text-paper px-3 py-1.5 mt-2">
              Finalize (locks the settlement)
            </button>
          ) : (
            <p className="text-xs text-forest-dark mt-1">Finalized — refund ready to pay out.</p>
          )}
        </div>
      )}
    </div>
  );
}

export default function Deposits() {
  const { data: leases } = useQuery({ queryKey: ["all-leases"], queryFn: listLeases });
  const { data: deposits, refetch: refetchDeposits } = useQuery({ queryKey: ["all-deposits"], queryFn: listDeposits });
  const { data: users } = useQuery({ queryKey: ["users"], queryFn: async () => (await api.get<User[]>("/users")).data });
  const [openFor, setOpenFor] = useState<number | null>(null);

  const userById = new Map((users ?? []).map((u) => [u.id, u]));
  const depositByLease = new Map((deposits ?? []).map((deposit) => [deposit.lease_id, deposit]));
  const eligibleLeases = (leases ?? []).filter((lease) => ["active", "notice_given", "terminated", "settlement_pending"].includes(lease.status));

  async function onRecord(leaseId: number) {
    await recordDeposit(leaseId);
    await refetchDeposits();
  }

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Deposits &amp; Settlement</h1>
      <p className="text-ink/60 mb-8">Record deposits when a lease starts, then compute and finalize refunds when a renter leaves.</p>

      <div className="flex flex-col">
        {eligibleLeases.map((lease) => {
          const deposit = depositByLease.get(lease.id);
          return (
          <div key={lease.id} className="hairline py-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm">{userById.get(lease.tenant_id)?.name ?? `Tenant #${lease.tenant_id}`}</p>
                <p className="text-xs text-ink/50">Deposit: ₹{lease.deposit_amount.toLocaleString("en-IN")} · {deposit ? deposit.refund_status : "not recorded"}</p>
              </div>
              <div className="flex gap-2">
                {!deposit && <button onClick={() => onRecord(lease.id)} className="text-xs bg-forest text-paper px-3 py-1.5">Record deposit</button>}
                {deposit && (lease.status === "notice_given" || lease.status === "terminated" || lease.status === "settlement_pending") && <button onClick={() => setOpenFor(openFor === lease.id ? null : lease.id)} className="text-xs border border-ink/20 px-3 py-1.5 hover:bg-sand transition-colors">{openFor === lease.id ? "Hide" : "Settle deposit"}</button>}
              </div>
            </div>
            {openFor === lease.id && <SettlementPanel leaseId={lease.id} />}
          </div>
          );
        })}
        {eligibleLeases.length === 0 && <p className="text-ink/50 text-sm py-8">No active leases found.</p>}
      </div>
    </div>
  );
}
