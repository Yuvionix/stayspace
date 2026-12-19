import { Navigate, Route, Routes } from "react-router-dom";
import AppShell from "./components/layout/AppShell";
import Login from "./pages/auth/Login";
import Signup from "./pages/auth/Signup";
import Browse from "./pages/public/Browse";
import UnitDetail from "./pages/public/UnitDetail";
import InvitationAccept from "./pages/public/InvitationAccept";
import AdminDashboard from "./pages/admin/Dashboard";
import Properties from "./pages/admin/Properties";
import Units from "./pages/admin/Units";
import Invitations from "./pages/admin/Invitations";
import Leases from "./pages/admin/Leases";
import Rent from "./pages/admin/Rent";
import Deposits from "./pages/admin/Deposits";
import AdminMaintenance from "./pages/admin/Maintenance";
import AdminComplaints from "./pages/admin/Complaints";
import DocumentVerification from "./pages/admin/DocumentVerification";
import AddUser from "./pages/admin/AddUser";
import Registry from "./pages/admin/Registry";
import MemberDashboard from "./pages/member/Dashboard";
import MemberRent from "./pages/member/Rent";
import MemberMaintenance from "./pages/member/Maintenance";
import RaiseComplaint from "./pages/member/RaiseComplaint";
import Assistant from "./pages/member/Assistant";
import Documents from "./pages/shared/Documents";
import PaymentDetails from "./pages/shared/PaymentDetails";
import TenantProfile from "./pages/member/Profile";
import { currentUser } from "./api/client";
import AccountSecurity from "./pages/shared/AccountSecurity";

function RequireAuth({ children }: { children: JSX.Element }) {
  const user = currentUser();
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <>
    {import.meta.env.VITE_DEMO === "true" && <div role="status" className="bg-amber-100 text-amber-950 text-center text-sm px-4 py-2">Test environment — fictional data only. Do not enter real tenant, identity, or payment details.</div>}
    <Routes>
      {/* Public — discovery only, per the "keep property management
          separate from public discovery" principle. Leasing happens via
          invitation, not self-service booking. */}
      <Route path="/" element={<Browse />} />
      <Route path="/units/:id" element={<UnitDetail />} />
      <Route path="/invite/:token" element={<InvitationAccept />} />
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />

      <Route
        element={
          <RequireAuth>
            <AppShell />
          </RequireAuth>
        }
      >
        {/* Owner / Manager (receptionist) */}
        <Route path="/admin" element={<AdminDashboard />} />
        <Route path="/admin/properties" element={<Properties />} />
        <Route path="/admin/units" element={<Units />} />
        <Route path="/admin/invitations" element={<Invitations />} />
        <Route path="/admin/leases" element={<Leases />} />
        <Route path="/admin/rent" element={<Rent />} />
        <Route path="/admin/deposits" element={<Deposits />} />
        <Route path="/admin/maintenance" element={<AdminMaintenance />} />
        <Route path="/admin/complaints" element={<AdminComplaints />} />
        <Route path="/admin/documents" element={<DocumentVerification />} />
        <Route path="/admin/add-user" element={<AddUser />} />
        <Route path="/admin/registry" element={<Registry />} />

        {/* Tenant */}
        <Route path="/member" element={<MemberDashboard />} />
        <Route path="/member/profile" element={<TenantProfile />} />
        <Route path="/member/rent" element={<MemberRent />} />
        <Route path="/member/maintenance" element={<MemberMaintenance />} />
        <Route path="/member/complaints" element={<RaiseComplaint />} />
        <Route path="/member/documents" element={<Documents />} />
        <Route path="/member/payment-details" element={<PaymentDetails />} />
        <Route path="/member/assistant" element={<Assistant />} />
        <Route path="/account/security" element={<AccountSecurity />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    </>
  );
}
