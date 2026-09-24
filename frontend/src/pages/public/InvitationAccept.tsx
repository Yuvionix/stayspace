import { FormEvent, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { getInvitation, acceptInvitation } from "../../api/client";

export default function InvitationAccept() {
  const { token } = useParams();
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const { data: invitation, isLoading, isError } = useQuery({
    queryKey: ["invitation", token],
    queryFn: () => getInvitation(token!),
    retry: false,
  });

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords don't match.");
      return;
    }
    setSubmitting(true);
    try {
      await acceptInvitation(token!, password);
      navigate("/member");
    } catch {
      setError("Couldn't accept this invitation — it may have expired or already been used.");
    } finally {
      setSubmitting(false);
    }
  }

  if (isLoading) return null;

  if (isError || !invitation) {
    return (
      <div className="min-h-screen bg-paper flex items-center justify-center px-6">
        <div className="max-w-sm text-center">
          <p className="font-serif text-2xl mb-2">Invitation not found</p>
          <p className="text-ink/60 text-sm">This link may be invalid. Check with the Yadav Stays office.</p>
          <Link to="/" className="text-forest-dark underline text-sm mt-4 inline-block">Back to home</Link>
        </div>
      </div>
    );
  }

  if (invitation.status !== "pending") {
    return (
      <div className="min-h-screen bg-paper flex items-center justify-center px-6">
        <div className="max-w-sm text-center">
          <p className="font-serif text-2xl mb-2">
            This invitation is {invitation.status}
          </p>
          <p className="text-ink/60 text-sm">
            {invitation.status === "accepted" ? "Sign in with the account you already created." : "Ask the office to send a new invitation."}
          </p>
          <Link to="/login" className="text-forest-dark underline text-sm mt-4 inline-block">Go to sign in</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-paper flex items-center justify-center px-6">
      <div className="w-full max-w-sm">
        <p className="font-serif text-3xl mb-1">Welcome, {invitation.name.split(" ")[0]}</p>
        <p className="text-ink/60 mb-8">
          Yadav Stays has reserved a unit for you. Set a password to finish creating your account.
        </p>

        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <label className="text-sm">
            Password
            <input
              className="mt-1 w-full border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          <label className="text-sm">
            Confirm password
            <input
              className="mt-1 w-full border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
            />
          </label>
          {error && <p className="text-urgent text-sm">{error}</p>}
          <button
            type="submit"
            disabled={submitting}
            className="bg-forest text-paper py-2 hover:bg-forest-dark transition-colors disabled:opacity-50"
          >
            {submitting ? "Creating account..." : "Accept & create account"}
          </button>
        </form>
      </div>
    </div>
  );
}
