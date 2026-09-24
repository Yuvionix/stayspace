interface Props {
  label: string;
  value: string;
  tone?: "default" | "urgent";
}

export default function StatCard({ label, value, tone = "default" }: Props) {
  return (
    <div className="border border-ink/10 bg-sand/40 px-5 py-4">
      <p className="text-xs uppercase tracking-wide text-ink/50">{label}</p>
      <p
        className={`number text-3xl mt-1 ${
          tone === "urgent" ? "text-urgent" : "text-forest-dark"
        }`}
      >
        {value}
      </p>
    </div>
  );
}
