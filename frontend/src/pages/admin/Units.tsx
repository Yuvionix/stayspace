import { FormEvent, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  listProperties, createProperty, listBuildings, listFloors, listAllUnits, createUnit, getPricingSuggestion,
  UnitType, Property,
} from "../../api/client";

function UnitRow({ unit }: { unit: any }) {
  const [showPricing, setShowPricing] = useState(false);
  const { data: pricing, refetch, isFetching } = useQuery({
    queryKey: ["pricing", unit.id],
    queryFn: () => getPricingSuggestion(unit.id),
    enabled: false,
  });

  async function onSuggest() {
    setShowPricing(true);
    await refetch();
  }

  return (
    <div className="hairline py-4">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm">Unit {unit.unit_number}</p>
          <p className="text-xs text-ink/50 mt-0.5 capitalize">{unit.unit_type} · {unit.status}</p>
        </div>
        <div className="text-right">
          <p className="number text-sm">₹{unit.monthly_rent.toLocaleString("en-IN")}/mo</p>
        </div>
        <button
          onClick={onSuggest}
          disabled={isFetching}
          className="text-xs border border-ink/20 px-3 py-1.5 hover:bg-sand transition-colors ml-4"
        >
          {isFetching ? "..." : "AI price check"}
        </button>
      </div>
      {showPricing && pricing && (
        <div className="mt-3 text-xs text-ink/60 bg-sand/40 p-3">
          Monthly: suggest <strong className="text-forest-dark">₹{pricing.monthly.suggested_rate}</strong> — {pricing.monthly.reason}
        </div>
      )}
    </div>
  );
}

export default function Units() {
  const queryClient = useQueryClient();
  const { data: units } = useQuery({ queryKey: ["all-units"], queryFn: listAllUnits });
  const { data: properties } = useQuery({ queryKey: ["properties"], queryFn: listProperties });

  const [propertyId, setPropertyId] = useState<number | null>(null);
  const [buildingId, setBuildingId] = useState<number | null>(null);
  const [floorId, setFloorId] = useState<number | null>(null);

  const { data: buildings } = useQuery({
    queryKey: ["buildings", propertyId], queryFn: () => listBuildings(propertyId ?? undefined), enabled: !!propertyId,
  });
  const { data: floors } = useQuery({
    queryKey: ["floors", buildingId], queryFn: () => listFloors(buildingId ?? undefined), enabled: !!buildingId,
  });

  const [form, setForm] = useState({ unit_number: "", unit_type: "room" as UnitType, monthly_rent: "", deposit_amount: "" });
  const [manualPropertyName, setManualPropertyName] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    if (!floorId || !form.unit_number || !form.monthly_rent) return;
    setCreating(true);
    setFormError(null);
    try {
      await createUnit({
        floor_id: floorId, unit_number: form.unit_number, unit_type: form.unit_type,
        monthly_rent: Number(form.monthly_rent), deposit_amount: Number(form.deposit_amount || 0),
      });
      setForm({ unit_number: "", unit_type: "room", monthly_rent: "", deposit_amount: "" });
      queryClient.invalidateQueries({ queryKey: ["all-units"] });
    } catch (err: any) {
      setFormError(err?.response?.data?.detail ?? "Could not add unit.");
    } finally {
      setCreating(false);
    }
  }

  async function onCreateManualProperty() {
    if (!manualPropertyName.trim()) return;
    setFormError(null);
    try {
      const property = await createProperty({ name: manualPropertyName.trim(), property_type: "apartment" });
      setManualPropertyName("");
      await queryClient.invalidateQueries({ queryKey: ["properties"] });
      setPropertyId(property.id);
      setBuildingId(null);
      setFloorId(null);
    } catch (err: any) {
      setFormError(err?.response?.data?.detail ?? "Could not add property.");
    }
  }

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Units</h1>
      <p className="text-ink/60 mb-8">Add units under a floor, and check AI-suggested pricing.</p>

      <div className="grid grid-cols-2 gap-10">
        <div>
          <h2 className="font-serif text-xl mb-3">Add a unit</h2>
          <form onSubmit={onCreate} className="flex flex-col gap-3 max-w-sm">
            <div className="border border-ink/10 bg-sand/30 p-3">
              <p className="text-xs text-ink/60 mb-2">Property not listed?</p>
              <div className="flex gap-2">
                <input className="flex-1 border border-ink/20 bg-white px-3 py-2" placeholder="Write property name" value={manualPropertyName} onChange={(e) => setManualPropertyName(e.target.value)} />
                <button type="button" onClick={onCreateManualProperty} className="text-xs bg-forest text-paper px-3">Add property</button>
              </div>
            </div>
            <select
              className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              value={propertyId ?? ""}
              onChange={(e) => { setPropertyId(Number(e.target.value) || null); setBuildingId(null); setFloorId(null); }}
            >
              <option value="">Select property...</option>
              {(properties ?? []).map((p: Property) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
            <select
              className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest disabled:opacity-50"
              value={buildingId ?? ""}
              onChange={(e) => { setBuildingId(Number(e.target.value) || null); setFloorId(null); }}
              disabled={!propertyId}
            >
              <option value="">Select building...</option>
              {(buildings ?? []).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
            </select>
            <select
              className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest disabled:opacity-50"
              value={floorId ?? ""}
              onChange={(e) => setFloorId(Number(e.target.value) || null)}
              disabled={!buildingId}
            >
              <option value="">Select floor...</option>
              {(floors ?? []).map((f) => <option key={f.id} value={f.id}>{f.label}</option>)}
            </select>

            <input
              className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              placeholder="Unit number (e.g. A-101)"
              value={form.unit_number}
              onChange={(e) => setForm({ ...form, unit_number: e.target.value })}
            />
            <select
              className="border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              value={form.unit_type}
              onChange={(e) => setForm({ ...form, unit_type: e.target.value as UnitType })}
            >
              <option value="flat">Flat</option>
              <option value="room">Room</option>
              <option value="studio">Studio</option>
            </select>
            <div className="flex gap-3">
              <input
                className="border border-ink/20 bg-white px-3 py-2 flex-1 focus:outline-none focus:ring-2 focus:ring-forest"
                placeholder="Monthly rent"
                type="number"
                value={form.monthly_rent}
                onChange={(e) => setForm({ ...form, monthly_rent: e.target.value })}
              />
              <input
                className="border border-ink/20 bg-white px-3 py-2 flex-1 focus:outline-none focus:ring-2 focus:ring-forest"
                placeholder="Deposit"
                type="number"
                value={form.deposit_amount}
                onChange={(e) => setForm({ ...form, deposit_amount: e.target.value })}
              />
            </div>
            <button
              type="submit"
              disabled={creating || !floorId}
              className="bg-forest text-paper py-2 hover:bg-forest-dark transition-colors disabled:opacity-50 self-start px-6"
            >
              {creating ? "Adding..." : "Add unit"}
            </button>
            {formError && <p className="text-urgent text-sm">{formError}</p>}
          </form>
        </div>

        <div>
          <h2 className="font-serif text-xl mb-3">All units</h2>
          <div className="flex flex-col">
            {(units ?? []).map((u) => <UnitRow key={u.id} unit={u} />)}
          </div>
        </div>
      </div>
    </div>
  );
}
