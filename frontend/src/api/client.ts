import axios from "axios";

// Each deployment must explicitly choose its API; the relative path is safe
// for local development and cannot accidentally send staging data to production.
const API_BASE_URL = import.meta.env.VITE_API_URL || "/api";

export const api = axios.create({ baseURL: API_BASE_URL });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Auto-refresh the access token once on a 401, instead of forcing a full
// re-login whenever the short-lived access token expires mid-session.
let refreshing: Promise<string | null> | null = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status !== 401 || original._retried) {
      return Promise.reject(error);
    }
    original._retried = true;

    const refreshToken = localStorage.getItem("refresh_token");
    if (!refreshToken) return Promise.reject(error);

    if (!refreshing) {
      refreshing = axios
        .post(`${API_BASE_URL}/auth/refresh`, { refresh_token: refreshToken })
        .then((res) => {
          localStorage.setItem("access_token", res.data.access_token);
          localStorage.setItem("refresh_token", res.data.refresh_token);
          return res.data.access_token as string;
        })
        .catch(() => {
          localStorage.removeItem("access_token");
          localStorage.removeItem("refresh_token");
          localStorage.removeItem("user");
          window.location.href = "/login";
          return null;
        })
        .finally(() => {
          refreshing = null;
        });
    }

    const newToken = await refreshing;
    if (!newToken) return Promise.reject(error);
    original.headers.Authorization = `Bearer ${newToken}`;
    return api(original);
  }
);

// ---------- Auth / users ----------

export type Role = "admin" | "staff" | "member";

export interface User {
  id: number;
  name: string;
  email: string;
  role: Role;
  unit_number: string | null;
  phone: string | null;
  is_student: boolean;
  can_view_financials: boolean;
}

export interface TenantProfile {
  id: number;
  user_id: number;
  full_name: string;
  phone: string | null;
  date_of_birth: string | null;
  age: number | null;
  origin_city: string | null;
  permanent_address: string | null;
  current_address: string | null;
  purpose_of_stay: string | null;
  occupation: string | null;
  is_student: boolean;
  college_name: string | null;
  course: string | null;
  year_of_study: string | null;
  is_employed: boolean;
  employer_name: string | null;
  designation: string | null;
  office_address: string | null;
  guardian_name: string | null;
  guardian_phone: string | null;
  created_at: string;
  updated_at: string;
}

export async function getMyTenantProfile() {
  const { data } = await api.get<TenantProfile | null>("/tenant-profile/me");
  return data;
}

export async function saveMyTenantProfile(payload: Omit<TenantProfile, "id" | "user_id" | "created_at" | "updated_at">) {
  const { data } = await api.put<TenantProfile>("/tenant-profile/me", payload);
  return data;
}

export async function register(payload: { name: string; email: string; password: string; phone?: string }) {
  await api.post("/auth/register", payload);
  return login(payload.email, payload.password);
}

export async function login(email: string, password: string) {
  const { data } = await api.post("/auth/login", { email, password });
  localStorage.setItem("access_token", data.access_token);
  localStorage.setItem("refresh_token", data.refresh_token);
  localStorage.setItem("user", JSON.stringify(data.user));
  return data.user as User;
}

export async function changePassword(current_password: string, new_password: string) {
  const { data } = await api.post<{ message: string }>("/auth/change-password", { current_password, new_password });
  return data;
}

export interface AppNotification {
  id: number;
  notification_type: string;
  channel: string;
  title: string;
  message: string;
  link: string | null;
  is_read: boolean;
  created_at: string;
}

export async function listNotifications() {
  const { data } = await api.get<AppNotification[]>("/notifications");
  return data;
}

export async function markNotificationRead(id: number) {
  await api.patch(`/notifications/${id}/read`);
}

export function logout() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
  localStorage.removeItem("user");
}

export function currentUser(): User | null {
  const raw = localStorage.getItem("user");
  return raw ? JSON.parse(raw) : null;
}

export async function createTenantAccount(payload: { name: string; email: string; password: string; phone?: string; unit_number?: string }) {
  const { data } = await api.post<User>("/auth/staff/create-guest", { ...payload, role: "member" });
  return data;
}

// ---------- Properties / Buildings / Floors ----------

export interface Property {
  id: number;
  name: string;
  property_type: string;
  address: string | null;
  city: string | null;
  state: string | null;
  pincode: string | null;
  status: string;
}

export interface Building {
  id: number;
  property_id: number;
  name: string;
}

export interface Floor {
  id: number;
  building_id: number;
  label: string;
}

export async function listProperties() {
  const { data } = await api.get<Property[]>("/properties");
  return data;
}

export async function createProperty(payload: { name: string; property_type: string; address?: string; city?: string }) {
  const { data } = await api.post<Property>("/properties", payload);
  return data;
}

export async function listBuildings(propertyId?: number) {
  const { data } = await api.get<Building[]>("/properties/buildings", { params: { property_id: propertyId } });
  return data;
}

export async function createBuilding(propertyId: number, name: string) {
  const { data } = await api.post<Building>("/properties/buildings", { property_id: propertyId, name });
  return data;
}

export async function listFloors(buildingId?: number) {
  const { data } = await api.get<Floor[]>("/properties/floors", { params: { building_id: buildingId } });
  return data;
}

export async function createFloor(buildingId: number, label: string) {
  const { data } = await api.post<Floor>("/properties/floors", { building_id: buildingId, label });
  return data;
}

// ---------- Units / Beds ----------

export type UnitType = "flat" | "room" | "studio";

export interface Unit {
  id: number;
  floor_id: number;
  unit_number: string;
  unit_type: UnitType;
  description: string | null;
  bedrooms: number;
  bathrooms: number;
  furnished: boolean;
  monthly_rent: number;
  daily_rate: number | null;
  deposit_amount: number;
  has_ac: boolean;
  has_attached_bath: boolean;
  food_included: boolean;
  wifi_included: boolean;
  max_occupancy: number;
  status: string;
}

export interface Bed {
  id: number;
  unit_id: number;
  label: string;
  status: string;
}

export interface RankedUnit {
  unit: Unit;
  score: number;
  reasons: string[];
}

export async function browseUnits(params?: { maxPrice?: number; unitType?: UnitType }) {
  const { data } = await api.get<Unit[]>("/units", { params: { max_price: params?.maxPrice, unit_type: params?.unitType } });
  return data;
}

export async function listAllUnits() {
  const { data } = await api.get<Unit[]>("/units/all");
  return data;
}

export async function getUnit(id: number) {
  const { data } = await api.get<Unit>(`/units/${id}`);
  return data;
}

export async function recommendUnits(payload: { budget: number; wants_ac: boolean; wants_attached_bath: boolean; wants_food: boolean }) {
  const { data } = await api.post<RankedUnit[]>("/units/recommendations", null, { params: payload });
  return data;
}

export async function createUnit(payload: Partial<Unit> & { floor_id: number; unit_number: string; monthly_rent: number }) {
  const { data } = await api.post<Unit>("/units", payload);
  return data;
}

export async function addBed(unitId: number, label: string) {
  const { data } = await api.post<Bed>("/units/beds", { unit_id: unitId, label });
  return data;
}

export async function listBeds(unitId: number) {
  const { data } = await api.get<Bed[]>(`/units/${unitId}/beds`);
  return data;
}

export interface PricingSuggestion {
  monthly: { suggested_rate: number; reason: string };
  daily?: { suggested_rate: number; reason: string };
}

export async function getPricingSuggestion(unitId: number) {
  const { data } = await api.get<PricingSuggestion>(`/units/${unitId}/pricing-suggestion`);
  return data;
}

// ---------- Invitations ----------

export interface Invitation {
  id: number;
  token: string;
  name: string;
  email: string;
  unit_id: number;
  monthly_rent: number | null;
  status: string;
  created_at: string;
  expires_at: string;
}

export async function createInvitation(payload: { name: string; email: string; unit_id: number; monthly_rent?: number }) {
  const { data } = await api.post<Invitation>("/invitations", payload);
  return data;
}

export async function listInvitations() {
  const { data } = await api.get<Invitation[]>("/invitations");
  return data;
}

export async function getInvitation(token: string) {
  const { data } = await api.get<Invitation>(`/invitations/${token}`);
  return data;
}

export async function acceptInvitation(token: string, password: string) {
  const { data } = await api.post(`/invitations/${token}/accept`, { password });
  localStorage.setItem("access_token", data.access_token);
  localStorage.setItem("refresh_token", data.refresh_token);
  localStorage.setItem("user", JSON.stringify(data.user));
  return data.user as User;
}

// ---------- Leases ----------

export interface Lease {
  id: number;
  unit_id: number;
  bed_id: number | null;
  tenant_id: number;
  start_date: string;
  end_date: string | null;
  monthly_rent: number;
  deposit_amount: number;
  notice_period_days: number;
  status: "draft" | "active" | "notice_given" | "terminated" | "settlement_pending";
  move_out_requested_at: string | null;
}

export async function createLease(payload: {
  unit_id: number; tenant_id: number; start_date: string; monthly_rent: number;
  deposit_amount?: number; bed_id?: number;
}) {
  const { data } = await api.post<Lease>("/leases", payload);
  return data;
}

export async function listLeases() {
  const { data } = await api.get<Lease[]>("/leases");
  return data;
}

export async function updateLeaseStatus(id: number, status: string) {
  const { data } = await api.patch<Lease>(`/leases/${id}/status`, { status });
  return data;
}

export async function requestMoveOut(id: number) {
  const { data } = await api.post<Lease>(`/leases/${id}/request-move-out`);
  return data;
}

// ---------- Rent ----------

export interface RentInvoice {
  id: number;
  lease_id: number | null;
  period: string;
  tenant_name: string | null;
  unit_number: string | null;
  amount: number;
  late_fee: number;
  due_date: string;
  status: "upcoming" | "due" | "partially_paid" | "paid" | "overdue" | "waived";
  amount_paid: number;
  amount_due: number;
}

export async function generateInvoices(payload: { period: string; tenant_name?: string; unit_id?: number; amount?: number; due_day?: number }) {
  const { data } = await api.post<RentInvoice[]>("/rent/invoices/generate", payload);
  return data;
}

export async function markOverdueInvoices() {
  const { data } = await api.post<RentInvoice[]>("/rent/invoices/mark-overdue");
  return data;
}

export async function listInvoices() {
  const { data } = await api.get<RentInvoice[]>("/rent/invoices");
  return data;
}

export async function recordRentPayment(payload: { invoice_id: number; amount: number; method?: string; reference?: string }) {
  const { data } = await api.post("/rent/payments", payload);
  return data;
}

export interface PendingPayment {
  id: number; invoice_id: number; amount: number; method: string;
  status: string; reference: string | null; proof_filename: string | null;
}

export async function listPendingPayments() {
  return (await api.get<PendingPayment[]>("/rent/payments")).data;
}

export async function listMyPendingPayments() {
  return (await api.get<PendingPayment[]>("/rent/payments/mine")).data;
}

export async function verifyPayment(id: number) {
  return (await api.post(`/rent/payments/${id}/verify`)).data;
}

export async function rejectPayment(id: number, reason: string) {
  return (await api.post(`/rent/payments/${id}/reject`, { reason })).data;
}

export async function paymentProofUrl(id: number) {
  const { data } = await api.get(`/rent/payments/${id}/proof`, { responseType: "blob" });
  return URL.createObjectURL(data);
}

export async function uploadPaymentProof(paymentId: number, file: File) {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post(`/rent/payments/${paymentId}/proof`, form, { headers: { "Content-Type": "multipart/form-data" } });
  return data;
}

export async function getReceipt(invoiceId: number) {
  const { data } = await api.get(`/rent/invoices/${invoiceId}/receipt`);
  return data;
}

export async function getDefaultRisk(leaseId: number) {
  const { data } = await api.get<{ risk_score: number }>(`/rent/default-risk/${leaseId}`);
  return data;
}

// ---------- Deposits / Settlement ----------

export interface DepositRecord {
  id: number;
  lease_id: number;
  amount: number;
  refund_status: "held" | "settled";
}

export interface Settlement {
  id: number;
  deposit_record_id: number;
  deposit_amount: number;
  outstanding_rent: number;
  damage_deductions: number;
  deduction_notes: string | null;
  refund_amount: number;
  finalized: boolean;
}

export async function recordDeposit(leaseId: number) {
  const { data } = await api.post<DepositRecord>(`/deposits/leases/${leaseId}/record`);
  return data;
}

export async function listDeposits() {
  const { data } = await api.get<DepositRecord[]>("/deposits");
  return data;
}

export async function getDeposit(leaseId: number) {
  const { data } = await api.get<DepositRecord>(`/deposits/leases/${leaseId}`);
  return data;
}

export async function computeSettlement(leaseId: number, payload: { outstanding_rent: number; damage_deductions: number; deduction_notes?: string }) {
  const { data } = await api.post<Settlement>(`/deposits/leases/${leaseId}/settle`, payload);
  return data;
}

export async function finalizeSettlement(settlementId: number) {
  const { data } = await api.post<Settlement>(`/deposits/settlements/${settlementId}/finalize`);
  return data;
}

// ---------- Maintenance ----------

export interface MaintenanceRequest {
  id: number;
  lease_id: number;
  tenant_id: number;
  title: string;
  description: string;
  category: string;
  priority: "normal" | "high" | "urgent" | "emergency";
  status: "open" | "assigned" | "in_progress" | "waiting_for_parts" | "resolved" | "closed";
  assigned_vendor: string | null;
  cost: number | null;
  unit_number: string | null;
  property_name: string | null;
}

export async function createMaintenanceRequest(payload: { lease_id: number; title: string; description: string }) {
  const { data } = await api.post<MaintenanceRequest>("/maintenance", payload);
  return data;
}

export async function listMaintenanceRequests() {
  const { data } = await api.get<MaintenanceRequest[]>("/maintenance");
  return data;
}

export async function advanceMaintenanceStatus(id: number) {
  const { data } = await api.post<MaintenanceRequest>(`/maintenance/${id}/advance`);
  return data;
}

// ---------- Documents ----------

export type DocumentType = "aadhar" | "pan_card" | "passport" | "student_id" | "driving_license" | "other";
export type DocumentStatus = "pending" | "verified" | "rejected";

export interface AppDocument {
  id: number;
  user_id: number;
  doc_type: DocumentType;
  original_filename: string;
  status: DocumentStatus;
  rejection_reason: string | null;
  uploaded_at: string;
  reviewed_at: string | null;
}

export async function uploadDocument(docType: DocumentType, file: File) {
  const form = new FormData();
  form.append("doc_type", docType);
  form.append("file", file);
  const { data } = await api.post<AppDocument>("/documents/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function listMyDocuments() {
  const { data } = await api.get<AppDocument[]>("/documents/me");
  return data;
}

export async function listAllDocuments(status?: DocumentStatus) {
  const { data } = await api.get<AppDocument[]>("/documents", { params: { status } });
  return data;
}

export async function updateDocumentStatus(id: number, status: DocumentStatus, rejectionReason?: string) {
  const { data } = await api.patch<AppDocument>(`/documents/${id}/status`, {
    status,
    rejection_reason: rejectionReason,
  });
  return data;
}

export async function fetchDocumentBlobUrl(id: number) {
  const { data } = await api.get(`/documents/${id}/file`, { responseType: "blob" });
  return URL.createObjectURL(data);
}

// ---------- Payment details (deposit refund payout info) ----------

export interface PaymentDetails {
  account_holder_name: string;
  bank_name: string;
  account_number: string;
  ifsc_code: string;
  upi_id: string | null;
  updated_at: string;
}

export async function getMyPaymentDetails() {
  const { data } = await api.get<PaymentDetails>("/payment-details/me");
  return data;
}

export async function savePaymentDetails(payload: {
  account_holder_name: string;
  bank_name: string;
  account_number: string;
  ifsc_code: string;
  upi_id?: string;
}) {
  const { data } = await api.put<PaymentDetails>("/payment-details/me", payload);
  return data;
}

// ---------- Complaints (grievances — distinct from Maintenance repairs) ----------

export interface Complaint {
  id: number;
  member_id: number;
  text: string;
  category: string;
  urgency: "low" | "medium" | "high";
  status: string;
  created_at: string;
  lease_id: number | null;
  unit_number: string | null;
  property_name: string | null;
}

export async function updateComplaintStatus(id: number, status: string) {
  const { data } = await api.patch<Complaint>(`/complaints/${id}/status`, { status });
  return data;
}
