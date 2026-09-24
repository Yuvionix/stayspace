import { FormEvent, useState } from "react";
import { createTenantAccount } from "../../api/client";

export default function AddUser() {
  const [form, setForm] = useState({ name: "", email: "", password: "", phone: "" });
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setResult(null);
    try {
      const user = await createTenantAccount({ ...form, phone: form.phone || undefined });
      setResult(`Account created for ${user.name} (${user.email}). Share the password with them directly, then send them a unit invitation.`);
      setForm({ name: "", email: "", password: "", phone: "" });
    } catch {
      setError("Couldn't create the account — check the email isn't already registered.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="max-w-md">
      <h1 className="font-serif text-3xl mb-1">Add User</h1>
      <p className="text-ink/60 mb-8">
        For a walk-in tenant without a device handy — create their account directly instead of
        the invitation flow, then send them a unit invitation from the Invitations page.
      </p>

      <form onSubmit={onSubmit} className="flex flex-col gap-3">
        <input
          className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
          placeholder="Full name"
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
        <input
          className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
          placeholder="Temporary password"
          value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
        />
        <input
          className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
          placeholder="Phone (optional)"
          value={form.phone}
          onChange={(e) => setForm({ ...form, phone: e.target.value })}
        />

        {error && <p className="text-urgent text-sm">{error}</p>}
        {result && <p className="text-forest-dark text-sm">{result}</p>}

        <button
          type="submit"
          disabled={submitting}
          className="bg-forest text-paper py-2 hover:bg-forest-dark transition-colors disabled:opacity-50 self-start px-6"
        >
          {submitting ? "Creating..." : "Create account"}
        </button>
      </form>
    </div>
  );
}
