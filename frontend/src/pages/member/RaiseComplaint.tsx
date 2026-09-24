import { FormEvent, useState } from "react";
import { api, Complaint } from "../../api/client";
import UrgencyDot from "../../components/ui/UrgencyDot";

export default function RaiseComplaint() {
  const [text, setText] = useState("");
  const [result, setResult] = useState<Complaint | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!text.trim()) return;
    setSubmitting(true);
    try {
      const { data } = await api.post<Complaint>("/complaints", { text });
      setResult(data);
      setText("");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="max-w-lg">
      <h1 className="font-serif text-3xl mb-1">Raise a Complaint</h1>
      <p className="text-ink/60 mb-8">
        Describe the issue in your own words — it's automatically categorized and routed.
      </p>

      <form onSubmit={onSubmit} className="flex flex-col gap-3">
        <textarea
          className="border border-ink/20 bg-white px-3 py-2 min-h-32 focus:outline-none focus:ring-2 focus:ring-forest"
          placeholder="e.g. The kitchen tap has been leaking since yesterday"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <button
          type="submit"
          disabled={submitting}
          className="bg-forest text-paper py-2 hover:bg-forest-dark transition-colors disabled:opacity-50 self-start px-6"
        >
          {submitting ? "Submitting..." : "Submit complaint"}
        </button>
      </form>

      {result && (
        <div className="hairline mt-8 pt-4">
          <p className="text-sm text-ink/60 mb-2">Filed and categorized:</p>
          <div className="flex items-center gap-3">
            <span className="text-sm capitalize">{result.category}</span>
            <UrgencyDot urgency={result.urgency} />
          </div>
        </div>
      )}
    </div>
  );
}
