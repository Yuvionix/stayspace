import { FormEvent, useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getMyTenantProfile, saveMyTenantProfile } from "../../api/client";

const emptyProfile = {
  full_name: "", phone: "", date_of_birth: "", age: "", origin_city: "",
  permanent_address: "", current_address: "", purpose_of_stay: "Work", occupation: "",
  is_student: false, college_name: "", course: "", year_of_study: "", is_employed: false,
  employer_name: "", designation: "", office_address: "", guardian_name: "", guardian_phone: "",
};

export default function Profile() {
  const { data: profile } = useQuery({ queryKey: ["my-profile"], queryFn: getMyTenantProfile });
  const [form, setForm] = useState(emptyProfile);
  const [message, setMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (profile) setForm({
      ...emptyProfile,
      ...profile,
      phone: profile.phone ?? "",
      date_of_birth: profile.date_of_birth ?? "",
      age: profile.age?.toString() ?? "",
      origin_city: profile.origin_city ?? "",
      permanent_address: profile.permanent_address ?? "",
      current_address: profile.current_address ?? "",
      purpose_of_stay: profile.purpose_of_stay ?? "Work",
      occupation: profile.occupation ?? "",
      college_name: profile.college_name ?? "",
      course: profile.course ?? "",
      year_of_study: profile.year_of_study ?? "",
      employer_name: profile.employer_name ?? "",
      designation: profile.designation ?? "",
      office_address: profile.office_address ?? "",
      guardian_name: profile.guardian_name ?? "",
      guardian_phone: profile.guardian_phone ?? "",
    });
  }, [profile]);

  function update(field: string, value: string | boolean) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setMessage(null);
    try {
      await saveMyTenantProfile({ ...form, age: form.age ? Number(form.age) : null, date_of_birth: form.date_of_birth || null });
      setMessage("Profile saved. You can now use your rental workflows.");
    } catch {
      setMessage("Could not save the profile. Please check the required fields.");
    } finally { setSaving(false); }
  }

  return (
    <div className="max-w-2xl">
      <h1 className="font-serif text-3xl mb-1">My Profile</h1>
      <p className="text-ink/60 mb-8">Complete your renter information before submitting complaints or documents.</p>
      <form onSubmit={onSubmit} className="grid grid-cols-2 gap-3">
        <input required className="border border-ink/20 bg-white px-3 py-2 col-span-2" placeholder="Full name" value={form.full_name} onChange={(e) => update("full_name", e.target.value)} />
        <input className="border border-ink/20 bg-white px-3 py-2" placeholder="Phone" value={form.phone} onChange={(e) => update("phone", e.target.value)} />
        <input type="number" min="16" max="100" className="border border-ink/20 bg-white px-3 py-2" placeholder="Age" value={form.age} onChange={(e) => update("age", e.target.value)} />
        <input className="border border-ink/20 bg-white px-3 py-2" placeholder="Where are you from?" value={form.origin_city} onChange={(e) => update("origin_city", e.target.value)} />
        <select className="border border-ink/20 bg-white px-3 py-2" value={form.purpose_of_stay} onChange={(e) => update("purpose_of_stay", e.target.value)}>
          <option>Work</option><option>Study</option><option>Business</option><option>Other</option>
        </select>
        <input className="border border-ink/20 bg-white px-3 py-2 col-span-2" placeholder="Occupation / course" value={form.occupation} onChange={(e) => update("occupation", e.target.value)} />
        <textarea className="border border-ink/20 bg-white px-3 py-2 col-span-2" placeholder="Permanent address" value={form.permanent_address} onChange={(e) => update("permanent_address", e.target.value)} />
        <textarea className="border border-ink/20 bg-white px-3 py-2 col-span-2" placeholder="Current address" value={form.current_address} onChange={(e) => update("current_address", e.target.value)} />
        <input className="border border-ink/20 bg-white px-3 py-2" placeholder="Guardian / emergency contact" value={form.guardian_name} onChange={(e) => update("guardian_name", e.target.value)} />
        <input className="border border-ink/20 bg-white px-3 py-2" placeholder="Guardian phone" value={form.guardian_phone} onChange={(e) => update("guardian_phone", e.target.value)} />
        <label className="col-span-2 text-sm flex gap-2 items-center"><input type="checkbox" checked={form.is_student} onChange={(e) => update("is_student", e.target.checked)} /> I am a student</label>
        {form.is_student && <><input className="border border-ink/20 bg-white px-3 py-2" placeholder="College / institute" value={form.college_name} onChange={(e) => update("college_name", e.target.value)} /><input className="border border-ink/20 bg-white px-3 py-2" placeholder="Year of study" value={form.year_of_study} onChange={(e) => update("year_of_study", e.target.value)} /></>}
        {message && <p className="col-span-2 text-sm text-forest-dark">{message}</p>}
        <button disabled={saving} className="bg-forest text-paper py-2 px-6 self-start disabled:opacity-50">{saving ? "Saving..." : "Save profile"}</button>
      </form>
    </div>
  );
}