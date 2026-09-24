import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { getUnit } from "../../api/client";

const UNIT_TYPE_LABEL: Record<string, string> = {
  flat: "Flat",
  room: "Room",
  studio: "Studio",
};

export default function UnitDetail() {
  const { id } = useParams();
  const { data: unit } = useQuery({
    queryKey: ["unit", id],
    queryFn: () => getUnit(Number(id)),
  });

  if (!unit) return null;

  return (
    <div className="min-h-screen bg-paper">
      <header className="border-b border-ink/10 px-8 py-6">
        <Link to="/" className="font-serif text-2xl">Yadav Stays</Link>
      </header>

      <div className="max-w-content mx-auto px-8 py-10 grid md:grid-cols-2 gap-10">
        <div>
          <p className="text-xs uppercase tracking-wide text-ink/50">{UNIT_TYPE_LABEL[unit.unit_type]}</p>
          <h1 className="font-serif text-3xl mt-1">Unit {unit.unit_number}</h1>
          <p className="text-ink/60 mt-3">{unit.description}</p>

          <div className="flex flex-wrap gap-2 mt-5">
            {unit.has_ac && <span className="text-xs border border-ink/15 px-2.5 py-1">AC</span>}
            {unit.has_attached_bath && <span className="text-xs border border-ink/15 px-2.5 py-1">Attached bath</span>}
            {unit.food_included && <span className="text-xs border border-ink/15 px-2.5 py-1">Food included</span>}
            {unit.wifi_included && <span className="text-xs border border-ink/15 px-2.5 py-1">WiFi</span>}
            <span className="text-xs border border-ink/15 px-2.5 py-1">{unit.bedrooms} bed · {unit.bathrooms} bath</span>
          </div>
        </div>

        <div className="border border-ink/10 p-6 h-fit">
          <div className="flex items-baseline gap-3 mb-6">
            <span className="number text-3xl text-forest-dark">₹{unit.monthly_rent.toLocaleString("en-IN")}</span>
            <span className="text-ink/50 text-sm">/ month</span>
          </div>
          <p className="text-sm text-ink/60 mb-4">
            Deposit: <span className="number">₹{unit.deposit_amount.toLocaleString("en-IN")}</span>
          </p>
          <p className="text-sm text-ink/60 leading-relaxed">
            Interested in this unit? Leasing is handled directly by the Yadav Stays office —
            they'll verify your documents and send an invitation to complete onboarding.
            Reach out to the office to express interest.
          </p>
        </div>
      </div>
    </div>
  );
}
