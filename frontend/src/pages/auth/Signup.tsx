import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../../api/client";
import axios from "axios";

export default function Signup() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const navigate = useNavigate();

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!name.trim()) { setError("Please enter your name."); return; }
    if (password.length < 8 || !/[A-Z]/.test(password) || !/\d/.test(password)) {
      setError("Use at least 8 characters, including an uppercase letter and a number."); return;
    }
    if (password !== confirmation) { setError("Passwords do not match."); return; }
    setPending(true); setError("");
    try {
      await api.post("/auth/register", { name: name.trim(), email: email.trim(), password });
      navigate("/login", { state: { registered: true } });
    } catch (err) {
      const detail = axios.isAxiosError(err) ? err.response?.data?.detail : null;
      setError(typeof detail === "string" ? detail : "Could not create your account. Please try again.");
    } finally { setPending(false); }
  }

  const input = "mt-1 w-full border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest";
  return <div className="min-h-screen flex items-center justify-center bg-paper px-6 py-10">
    <div className="w-full max-w-sm">
      <Link to="/" className="font-serif text-3xl mb-1 block">Yadav Stays</Link>
      <h1 className="text-ink/60 mb-6">Create your account</h1>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <label className="text-sm">Name<input className={input} value={name} onChange={e => setName(e.target.value)} autoComplete="name" required /></label>
        <label className="text-sm">Email<input className={input} type="email" value={email} onChange={e => setEmail(e.target.value)} autoComplete="email" required /></label>
        <label className="text-sm">Password<input className={input} type="password" value={password} onChange={e => setPassword(e.target.value)} autoComplete="new-password" required /><span className="block text-ink/60 mt-1">At least 8 characters, one uppercase letter and one number.</span></label>
        <label className="text-sm">Confirm password<input className={input} type="password" value={confirmation} onChange={e => setConfirmation(e.target.value)} autoComplete="new-password" required /></label>
        {error && <p role="alert" className="text-urgent text-sm">{error}</p>}
        <button disabled={pending} className="bg-forest text-paper py-2 hover:bg-forest-dark disabled:opacity-50">{pending ? "Creating account…" : "Create account"}</button>
      </form>
      <p className="mt-5 text-sm">Already have an account? <Link to="/login" className="text-forest-dark underline">Sign in</Link></p>
      <p className="mt-4 text-sm text-ink/60">If you have a tenant invitation, use the invitation link to create your account instead.</p>
    </div>
  </div>;
}
