const COLORS: Record<string, string> = {
  low: "bg-forest",
  medium: "bg-ochre",
  high: "bg-urgent",
};

export default function UrgencyDot({ urgency }: { urgency: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-sm">
      <span className={`w-2 h-2 rounded-full ${COLORS[urgency] ?? "bg-ink/30"}`} />
      {urgency}
    </span>
  );
}
