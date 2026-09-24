import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";

interface Point {
  period: string;
  collected: number;
}

export default function CollectionsChart({ data }: { data: Point[] }) {
  if (data.length === 0) {
    return <p className="text-sm text-ink/50">No collections recorded yet.</p>;
  }

  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
        <CartesianGrid stroke="#1F2A24" strokeOpacity={0.08} vertical={false} />
        <XAxis
          dataKey="period"
          tick={{ fontSize: 12, fill: "#1F2A2499" }}
          axisLine={{ stroke: "#1F2A2422" }}
          tickLine={false}
        />
        <YAxis
          tick={{ fontSize: 12, fill: "#1F2A2499" }}
          axisLine={false}
          tickLine={false}
          tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`}
        />
        <Tooltip
          formatter={(value) => [`₹${Number(value).toLocaleString("en-IN")}`, "Collected"]}
          contentStyle={{ border: "1px solid #1F2A2422", borderRadius: 0, fontSize: 13 }}
        />
        <Line type="monotone" dataKey="collected" stroke="#2F5D50" strokeWidth={2} dot={{ r: 3 }} />
      </LineChart>
    </ResponsiveContainer>
  );
}
