import { FormEvent, useState } from "react";
import { api } from "../../api/client";

interface Exchange {
  question: string;
  answer: string;
}

export default function Assistant() {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState<Exchange[]>([]);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    setLoading(true);
    try {
      const { data } = await api.post("/assistant/ask", { question });
      setHistory((h) => [...h, { question, answer: data.answer }]);
      setQuestion("");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-lg">
      <h1 className="font-serif text-3xl mb-1">Ask Yadav Stays</h1>
      <p className="text-ink/60 mb-8">
        Answers are grounded in your own booking, bills, and complaints — not a generic chatbot.
      </p>

      <div className="flex flex-col gap-4 mb-6">
        {history.map((ex, i) => (
          <div key={i} className="hairline pt-4">
            <p className="text-sm text-ink/50">{ex.question}</p>
            <p className="text-sm mt-1 whitespace-pre-line">{ex.answer}</p>
          </div>
        ))}
      </div>

      <form onSubmit={onSubmit} className="flex gap-2">
        <input
          className="flex-1 border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
          placeholder="e.g. when is my bill due?"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button
          type="submit"
          disabled={loading}
          className="bg-forest text-paper px-5 hover:bg-forest-dark transition-colors disabled:opacity-50"
        >
          Ask
        </button>
      </form>
    </div>
  );
}
