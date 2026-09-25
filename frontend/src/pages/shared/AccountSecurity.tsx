import { FormEvent, useState } from "react";
import { changePassword } from "../../api/client";

export default function AccountSecurity() {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setMessage(null);
    setError(null);
    if (newPassword !== confirmation) return setError("New passwords do not match.");
    if (newPassword.length < 8 || !/[A-Z]/.test(newPassword) || !/[0-9]/.test(newPassword)) {
      return setError("Use at least 8 characters, one uppercase letter, and one number.");
    }
    try {
      const result = await changePassword(currentPassword, newPassword);
      setMessage(result.message);
      setCurrentPassword(""); setNewPassword(""); setConfirmation("");
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Could not change the password.");
    }
  }

  return (
    <div className="max-w-md">
      <h1 className="font-serif text-3xl mb-1">Account security</h1>
      <p className="text-ink/60 mb-8">Change your password regularly and never share it with another person.</p>
      <form onSubmit={onSubmit} className="flex flex-col gap-3">
        <input required type="password" className="border border-ink/20 bg-white px-3 py-2" placeholder="Current password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} />
        <input required type="password" className="border border-ink/20 bg-white px-3 py-2" placeholder="New password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
        <input required type="password" className="border border-ink/20 bg-white px-3 py-2" placeholder="Confirm new password" value={confirmation} onChange={(e) => setConfirmation(e.target.value)} />
        {error && <p className="text-urgent text-sm">{error}</p>}
        {message && <p className="text-forest-dark text-sm">{message}</p>}
        <button className="bg-forest text-paper py-2 px-6 self-start">Change password</button>
      </form>
    </div>
  );
}