import { NavLink, Link } from "react-router-dom";
import { currentUser, logout } from "../../api/client";

const ADMIN_LINKS = [
  { to: "/admin", label: "Dashboard" },
  { to: "/admin/properties", label: "Properties" },
  { to: "/admin/units", label: "Units" },
  { to: "/admin/invitations", label: "Invitations" },
  { to: "/admin/leases", label: "Leases" },
  { to: "/admin/rent", label: "Rent" },
  { to: "/admin/deposits", label: "Deposits" },
  { to: "/admin/maintenance", label: "Maintenance" },
  { to: "/admin/complaints", label: "Complaints" },
  { to: "/admin/documents", label: "Document Verification" },
  { to: "/admin/add-user", label: "Add User" },
  { to: "/admin/registry", label: "Registry" },
  { to: "/account/security", label: "Account security" },
];

const MEMBER_LINKS = [
  { to: "/member", label: "My Rental" },
  { to: "/member/profile", label: "My Profile" },
  { to: "/member/rent", label: "My Rent" },
  { to: "/member/maintenance", label: "Maintenance" },
  { to: "/member/complaints", label: "Raise a Complaint" },
  { to: "/member/documents", label: "Document Verification" },
  { to: "/member/payment-details", label: "Refund Payout Details" },
  { to: "/member/assistant", label: "Ask Yadav Stays" },
  { to: "/account/security", label: "Account security" },
];

export default function Sidebar() {
  const user = currentUser();
  const links = user?.role === "member" ? MEMBER_LINKS : ADMIN_LINKS;

  return (
    <aside className="w-60 shrink-0 border-r border-ink/10 min-h-screen px-6 py-8 flex flex-col">
      <div className="mb-10">
        <Link to="/" className="font-serif text-2xl">Yadav Stays</Link>
        {user && (
          <p className="text-sm text-ink/60 mt-1">
            {user.name} · {user.role === "admin" ? "Owner" : user.role === "staff" ? "Manager" : "Tenant"}
          </p>
        )}
      </div>
      <nav className="flex flex-col gap-1 flex-1 overflow-y-auto">
        {links.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            end
            className={({ isActive }) =>
              `px-3 py-2 rounded-sm text-sm ${
                isActive ? "bg-forest text-paper" : "hover:bg-sand"
              }`
            }
          >
            {link.label}
          </NavLink>
        ))}
      </nav>
      <button
        onClick={() => {
          logout();
          window.location.href = "/login";
        }}
        className="text-sm text-ink/60 hover:text-urgent text-left px-3 py-2"
      >
        Sign out
      </button>
    </aside>
  );
}
