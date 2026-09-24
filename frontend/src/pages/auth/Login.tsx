import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { login } from "../../api/client";

export default function Login() {
  const [email, setEmail] = useState("admin@societyos.dev");
  const [password, setPassword] = useState("admin123");
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const user = await login(email, password);
      navigate(user.role === "member" ? "/member" : "/admin");
    } catch {
      setError("Incorrect email or password.");
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-paper px-6">
      <div className="w-full max-w-sm">
        <Link to="/" className="font-serif text-3xl mb-1 block">Yadav Stays</Link>
        <p className="text-ink/60 mb-8">Sign in to manage your rental or your properties</p>

        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <label className="text-sm">
            Email
            <input
              className="mt-1 w-full border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              type="email"
            />
          </label>
          <label className="text-sm">
            Password
            <input
              className="mt-1 w-full border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              type="password"
            />
          </label>
          {error && <p className="text-urgent text-sm">{error}</p>}
          <button
            type="submit"
            className="bg-forest text-paper py-2 hover:bg-forest-dark transition-colors"
          >
            Sign in
          </button>
        </form>

        <p className="text-sm text-ink/60 mt-4">
          Looking for a place?{" "}
          <Link to="/" className="text-forest-dark underline">
            Browse available units
          </Link>{" "}
          — no account needed to look around. Leasing happens through an invitation from the office.
        </p>

        <div className="hairline mt-8 pt-4 text-xs text-ink/50 leading-relaxed">
          Demo accounts (from the seed script):<br />
          admin@societyos.dev / admin123 (Yadav — owner)<br />
          staff@societyos.dev / staff123 (manager / receptionist)<br />
          a seeded tenant / member123 (see backend seed output)
        </div>
      </div>
    </div>
  );
}
