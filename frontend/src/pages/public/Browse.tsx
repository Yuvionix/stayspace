import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { browseUnits, recommendUnits, RankedUnit } from "../../api/client";

const UNIT_TYPE_LABEL: Record<string, string> = {
  flat: "Flat",
  room: "Room",
  studio: "Studio",
};

export default function Browse() {
  const [budget, setBudget] = useState("15000");
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [wantsAc, setWantsAc] = useState(false);
  const [wantsBath, setWantsBath] = useState(false);
  const [wantsFood, setWantsFood] = useState(false);
  const [showRecs, setShowRecs] = useState(false);

  const { data: allUnits, isLoading: loadingUnits, isError: unitsError, refetch: retryUnits } = useQuery({
    queryKey: ["browse-units"],
    queryFn: () => browseUnits(),
  });

  const { data: recommended, refetch, isFetching, isError: recommendationsError } = useQuery({
    queryKey: ["recommend", budget, wantsAc, wantsBath, wantsFood],
    queryFn: () => recommendUnits({
      budget: Number(budget), wants_ac: wantsAc, wants_attached_bath: wantsBath, wants_food: wantsFood,
    }),
    enabled: false,
  });

  async function onFindUnits() {
    setShowRecs(true);
    await refetch();
  }

  const displayUnits: { unit: any; reasons?: string[] }[] = showRecs
    ? (recommended ?? []).map((r: RankedUnit) => ({ unit: r.unit, reasons: r.reasons }))
    : (allUnits ?? []).map((u) => ({ unit: u }));

  return (
    <div className="min-h-screen bg-paper">
      <header className="border-b border-ink/10 px-5 sm:px-8 py-5 flex items-center justify-between gap-4">
        <Link to="/" className="font-serif text-2xl" aria-label="Yadav Stays home">Yadav Stays</Link>
        <div className="flex items-center gap-4"><Link to="/signup" className="text-sm text-forest-dark underline">Sign up</Link><Link to="/login" className="text-sm border border-ink/20 px-4 py-2 hover:bg-sand transition-colors">
          Sign in
        </Link></div>
      </header>

      <section className="px-5 sm:px-8 py-12 md:py-20 max-w-content mx-auto">
        <p className="text-xs font-medium uppercase tracking-widest text-forest-dark">Find your next place</p>
        <h1 className="font-serif text-4xl md:text-5xl max-w-2xl leading-tight mt-4">
          A place that feels like home.
        </h1>
        <p className="text-ink/60 mt-4 max-w-xl leading-relaxed">
          Explore available rooms and flats, compare monthly rent, and find a place that suits you.
        </p>
        <div className="flex flex-wrap gap-3 mt-7">
          <a href="#available-units" className="bg-forest text-paper px-6 py-3 hover:bg-forest-dark transition-colors">Browse available places</a>
          <button type="button" onClick={() => { setFiltersOpen(true); document.getElementById("preferences")?.scrollIntoView({ behavior: "smooth" }); }} className="border border-ink/20 px-6 py-3 hover:bg-sand transition-colors">Find a better match</button>
        </div>
      </section>

      <section id="preferences" className="px-5 sm:px-8 max-w-content mx-auto mb-10">
        <div className="border border-ink/10 bg-sand/40 p-5 sm:p-6">
          <button type="button" aria-expanded={filtersOpen} aria-controls="preference-fields" onClick={() => setFiltersOpen(!filtersOpen)} className="w-full flex items-center justify-between gap-4 text-left font-medium text-forest-dark">
            <span>Match places to your preferences</span><span aria-hidden="true">{filtersOpen ? "−" : "+"}</span>
          </button>
          <p className="text-sm text-ink/60 mt-1">Optional: set a budget and select amenities.</p>
          {filtersOpen && <div id="preference-fields" className="mt-5 flex flex-col md:flex-row gap-4 md:items-end flex-wrap">
          <label className="text-sm">
            Budget (₹/month)
            <input
              className="mt-1 w-36 border border-ink/20 bg-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-forest"
              value={budget}
              onChange={(e) => setBudget(e.target.value)}
              type="number"
              min="1"
            />
          </label>
          <div className="flex gap-4 text-sm">
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={wantsAc} onChange={(e) => setWantsAc(e.target.checked)} />
              AC
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={wantsBath} onChange={(e) => setWantsBath(e.target.checked)} />
              Attached bath
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={wantsFood} onChange={(e) => setWantsFood(e.target.checked)} />
              Food included
            </label>
          </div>
          <button
            onClick={onFindUnits}
            disabled={isFetching || !Number.isFinite(Number(budget)) || Number(budget) <= 0}
            className="bg-forest text-paper px-6 py-2 hover:bg-forest-dark transition-colors disabled:opacity-50"
          >
            {isFetching ? "Finding..." : "Find matching places"}
          </button>
          {showRecs && (
            <button onClick={() => setShowRecs(false)} className="text-sm text-ink/50 underline">
              Show all units instead
            </button>
          )}
          </div>}
        </div>
      </section>

      <section id="available-units" className="px-5 sm:px-8 max-w-content mx-auto pb-20">
        <h2 className="font-serif text-xl mb-4">{showRecs ? "Places matched to your preferences" : "Available places"}</h2>
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
          {displayUnits.map(({ unit, reasons }) => (
            <Link
              key={unit.id}
              to={`/units/${unit.id}`}
              className="border border-ink/10 p-5 hover:border-forest transition-colors block"
            >
              <p className="text-xs uppercase tracking-wide text-ink/50">{UNIT_TYPE_LABEL[unit.unit_type]}</p>
              <p className="font-serif text-lg mt-1">Unit {unit.unit_number}</p>
              <p className="text-sm text-ink/60 mt-1 line-clamp-2">{unit.description}</p>
              <div className="flex items-baseline gap-3 mt-4">
                <span className="number text-2xl text-forest-dark">₹{unit.monthly_rent.toLocaleString("en-IN")}</span>
                <span className="text-xs text-ink/50">/month</span>
              </div>
              {reasons && (
                <div className="flex flex-wrap gap-1.5 mt-3">
                  {reasons.map((r: string) => (
                    <span key={r} className="text-xs bg-ochre/15 text-ochre px-2 py-0.5">{r}</span>
                  ))}
                </div>
              )}
            </Link>
          ))}
          {(showRecs ? recommendationsError : unitsError) ? (
            <div role="alert" className="text-sm text-urgent">Unable to load units. Please try again. <button className="underline" onClick={() => showRecs ? refetch() : retryUnits()}>Retry</button></div>
          ) : (showRecs ? isFetching : loadingUnits) ? (
            <p role="status" className="text-ink/50 text-sm">Loading units…</p>
          ) : displayUnits.length === 0 && (
            <p className="text-ink/50 text-sm">{showRecs ? "No units match your preferences." : "No units are currently available."}</p>
          )}
        </div>
      </section>
    </div>
  );
}
