import { useQuery } from "@tanstack/react-query";
import { api, User } from "../../api/client";

const ROLE_LABEL: Record<string, string> = {
  admin: "Owner",
  staff: "Manager",
  member: "Tenant",
};

export default function Registry() {
  const { data: users } = useQuery({
    queryKey: ["users"],
    queryFn: async () => (await api.get<User[]>("/users")).data,
  });

  return (
    <div>
      <h1 className="font-serif text-3xl mb-1">Registry</h1>
      <p className="text-ink/60 mb-8">Everyone with an account — owner, managers, and tenants.</p>

      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-ink/50 hairline">
            <th className="py-2 font-normal">Name</th>
            <th className="py-2 font-normal">Unit</th>
            <th className="py-2 font-normal">Role</th>
            <th className="py-2 font-normal">Contact</th>
          </tr>
        </thead>
        <tbody>
          {(users ?? []).map((u) => (
            <tr key={u.id} className="hairline">
              <td className="py-2">{u.name}</td>
              <td className="py-2 text-ink/60">{u.unit_number ?? "—"}</td>
              <td className="py-2">{ROLE_LABEL[u.role]}</td>
              <td className="py-2 text-ink/60">{u.phone ?? u.email}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
