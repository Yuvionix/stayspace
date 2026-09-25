import { FormEvent, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  listProperties, createProperty, listBuildings, createBuilding, listFloors, createFloor, Property,
} from "../../api/client";

export default function Properties() {
  const queryClient = useQueryClient();
  const { data: properties } = useQuery({ queryKey: ["properties"], queryFn: listProperties });
  const [selectedProperty, setSelectedProperty] = useState<number | null>(null);
  const [selectedBuilding, setSelectedBuilding] = useState<number | null>(null);

  const { data: buildings } = useQuery({
    queryKey: ["buildings", selectedProperty],
    queryFn: () => listBuildings(selectedProperty ?? undefined),
    enabled: !!selectedProperty,
  });
  const { data: floors } = useQuery({
    queryKey: ["floors", selectedBuilding],
    queryFn: () => listFloors(selectedBuilding ?? undefined),
    enabled: !!selectedBuilding,
  });

  const [propertyName, setPropertyName] = useState("");
  const [buildingName, setBuildingName] = useState("");
  const [floorLabel, setFloorLabel] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function onCreateProperty(e: FormEvent) {
    e.preventDefault();
    if (!propertyName) return;
    try { await createProperty({ name: propertyName, property_type: "apartment" }); setPropertyName(""); queryClient.invalidateQueries({ queryKey: ["properties"] }); setError("Property added successfully."); }
    catch (err: any) { setError(err?.response?.data?.detail ?? "Only an owner/admin can create properties."); }
  }

  async function onCreateBuilding(e: FormEvent) {
    e.preventDefault();
    if (!buildingName || !selectedProperty) return;
    try { await createBuilding(selectedProperty, buildingName); setBuildingName(""); queryClient.invalidateQueries({ queryKey: ["buildings", selectedProperty] }); }
    catch (err: any) { setError(err?.response?.data?.detail ?? "Could not add building."); }
  }

  async function onCreateFloor(e: FormEvent) {
    e.preventDefault();
    if (!floorLabel || !selectedBuilding) return;
    try { await createFloor(selectedBuilding, floorLabel); setFloorLabel(""); queryClient.invalidateQueries({ queryKey: ["floors", selectedBuilding] }); }
    catch (err: any) { setError(err?.response?.data?.detail ?? "Could not add floor."); }
  }

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Properties</h1>
      <p className="text-ink/60 mb-8">Property &gt; Building &gt; Floor — units are added under a floor.</p>
      {error && <p className="text-urgent text-sm mb-4">{error}</p>}

      <div className="grid grid-cols-3 gap-8">
        <div>
          <h2 className="font-serif text-lg mb-3">Properties</h2>
          <form onSubmit={onCreateProperty} className="flex gap-2 mb-4">
            <input
              className="flex-1 border border-ink/20 bg-white px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-forest"
              placeholder="New property name"
              value={propertyName}
              onChange={(e) => setPropertyName(e.target.value)}
            />
            <button className="text-xs bg-forest text-paper px-3">Add</button>
          </form>
          <div className="flex flex-col gap-1">
            {(properties ?? []).map((p: Property) => (
              <button
                key={p.id}
                onClick={() => { setSelectedProperty(p.id); setSelectedBuilding(null); }}
                className={`text-left text-sm px-2 py-1.5 ${selectedProperty === p.id ? "bg-forest text-paper" : "hover:bg-sand"}`}
              >
                {p.name}
              </button>
            ))}
          </div>
        </div>

        <div>
          <h2 className="font-serif text-lg mb-3">Buildings</h2>
          {selectedProperty ? (
            <>
              <form onSubmit={onCreateBuilding} className="flex gap-2 mb-4">
                <input
                  className="flex-1 border border-ink/20 bg-white px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-forest"
                  placeholder="New building name"
                  value={buildingName}
                  onChange={(e) => setBuildingName(e.target.value)}
                />
                <button className="text-xs bg-forest text-paper px-3">Add</button>
              </form>
              <div className="flex flex-col gap-1">
                {(buildings ?? []).map((b) => (
                  <button
                    key={b.id}
                    onClick={() => setSelectedBuilding(b.id)}
                    className={`text-left text-sm px-2 py-1.5 ${selectedBuilding === b.id ? "bg-forest text-paper" : "hover:bg-sand"}`}
                  >
                    {b.name}
                  </button>
                ))}
              </div>
            </>
          ) : (
            <p className="text-sm text-ink/40">Select a property first.</p>
          )}
        </div>

        <div>
          <h2 className="font-serif text-lg mb-3">Floors</h2>
          {selectedBuilding ? (
            <>
              <form onSubmit={onCreateFloor} className="flex gap-2 mb-4">
                <input
                  className="flex-1 border border-ink/20 bg-white px-2 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-forest"
                  placeholder="e.g. 1st Floor"
                  value={floorLabel}
                  onChange={(e) => setFloorLabel(e.target.value)}
                />
                <button className="text-xs bg-forest text-paper px-3">Add</button>
              </form>
              <div className="flex flex-col gap-1">
                {(floors ?? []).map((f) => (
                  <p key={f.id} className="text-sm px-2 py-1.5 text-ink/70">{f.label}</p>
                ))}
              </div>
            </>
          ) : (
            <p className="text-sm text-ink/40">Select a building first.</p>
          )}
        </div>
      </div>
    </div>
  );
}
