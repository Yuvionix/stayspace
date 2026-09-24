import { FormEvent, useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getMyPaymentDetails, savePaymentDetails } from "../../api/client";

export default function PaymentDetails() {
  const { data: existing, isLoading } = useQuery({
    queryKey: ["my-payment-details"],
    queryFn: getMyPaymentDetails,
    retry: false,
  });

  const [form, setForm] = useState({
    account_holder_name: "", bank_name: "", account_number: "", ifsc_code: "", upi_id: "",
  });
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (existing) {
      setForm({
        account_holder_name: existing.account_holder_name,
        bank_name: existing.bank_name,
        account_number: existing.account_number,
        ifsc_code: existing.ifsc_code,
        upi_id: existing.upi_id ?? "",
      });
    }
  }, [existing]);

  async function onSave(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    try {
      await savePaymentDetails({ ...form, upi_id: form.upi_id || undefined });
      setSaved(true);
    } finally {
      setSaving(false);
    }
  }

  if (isLoading) return null;

  return (
    <div className="max-w-md">
      <h1 className="font-serif text-3xl mb-1">Refund Payout Details</h1>
      <p className="text-ink/60 mb-8">
        Bank details used when your security deposit is refunded at move-out. Only you and
        Yadav Stays staff can see this — your full account number is masked everywhere except here.
      </p>

      <form onSubmit={onSave} className="flex flex-col gap-3">
        <label className="text-sm">
          Account holder name
          <input
            className="mt-1 w-full border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
            value={form.account_holder_name}
            onChange={(e) => setForm({ ...form, account_holder_name: e.target.value })}
          />
        </label>
        <label className="text-sm">
          Bank name
          <input
            className="mt-1 w-full border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
            value={form.bank_name}
            onChange={(e) => setForm({ ...form, bank_name: e.target.value })}
          />
        </label>
        <label className="text-sm">
          Account number
          <input
            className="mt-1 w-full border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
            value={form.account_number}
            onChange={(e) => setForm({ ...form, account_number: e.target.value })}
          />
        </label>
        <label className="text-sm">
          IFSC code
          <input
            className="mt-1 w-full border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
            value={form.ifsc_code}
            onChange={(e) => setForm({ ...form, ifsc_code: e.target.value })}
          />
        </label>
        <label className="text-sm">
          UPI ID (optional)
          <input
            className="mt-1 w-full border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
            value={form.upi_id}
            onChange={(e) => setForm({ ...form, upi_id: e.target.value })}
          />
        </label>

        {saved && <p className="text-forest-dark text-sm">Saved.</p>}
        <button
          type="submit"
          disabled={saving}
          className="bg-forest text-paper py-2 hover:bg-forest-dark transition-colors disabled:opacity-50 self-start px-6"
        >
          {saving ? "Saving..." : "Save payout details"}
        </button>
      </form>
    </div>
  );
}
