# Yadav Property & Rental Operations Platform — Architecture (Phase 2)

This is the architecture-first deliverable your spec asked for (sections 53
and 60): roles, journeys, data model, API, workflows, security, and a
phased roadmap — no implementation yet. It builds on **Yadav Stays**, the
working platform from earlier in this project, rather than starting over:
that codebase already has real, tested auth/RBAC, room booking, billing,
complaints, and document verification. This document says what's reused,
what's generalized, and what's genuinely new.

---

## 0. Resolved ambiguity

Confirmed: **Yadav owns every unit and rents all of them out** — flats and
lodge rooms alike. There is no owner-occupier. This removes the `owner`
role from the last build phase (that was a resident-who-owns-their-flat
concept, which doesn't apply here) and replaces it with a single, richer
**Tenant/Renter** role that covers both a flat renter and a lodge/student
renter, distinguished by *what kind of unit they're renting*, not by a
different role. `PaymentDetails` (bank/UPI info) stays, but is repurposed
as **deposit-refund payout details for any tenant**, not an owner-only page.

---

## 1. Product architecture

Four layers, same shape as the current codebase, generalized:

```
Frontend (React + TS + Tailwind)
  Owner/Manager console  |  Tenant portal  |  Public discovery pages
        │
API layer (FastAPI, JWT + RBAC)
  auth · properties · units · tenants · leases · rent · payments
  deposits · maintenance · complaints · documents · notices
  expenses · reports · notifications · audit
        │
Service layer
  pricing/recommendation AI · maintenance classifier AI · rent-forecast AI
  notification dispatcher (pluggable channel) · settlement calculator
        │
Data layer (PostgreSQL via SQLAlchemy, file storage for documents)
```

**What's reused as-is:** JWT auth, bcrypt hashing, RBAC dependency pattern,
document upload/verification pipeline, the complaint-classifier AI pattern
(reused for maintenance), the booking overlap-conflict logic (reused for
lease/unit assignment conflicts).

**What's generalized:** `Room` → `Unit` (flat, room, or bed, under a real
Property > Building > Floor hierarchy). `Booking` → `Lease` (a tenancy, not
just a stay) with a separate `RentInvoice`/`Payment` ledger instead of the
old ad-hoc `Bill`. `Complaint` splits into `MaintenanceRequest` (has a
category, priority, vendor, cost) and `Complaint` (grievance, not a repair).

**What's genuinely new:** Property/Building/Floor hierarchy, tenant
invitation-based onboarding, deposit settlement with inventory, move-in/
move-out inspections, notices, expenses, audit log, reports.

---

## 2. Complete feature list — reused vs. new vs. deferred

| Area | Status |
|---|---|
| Auth, JWT, RBAC, receptionist-adds-user | **Reused as-is** |
| Document upload + verification | **Reused as-is** |
| Room/unit browsing, booking-conflict logic | **Reused, generalized to Unit/Lease** |
| Complaint triage AI | **Reused, generalized to MaintenanceRequest** |
| Payment-risk / cancellation-risk AI | **Reused, reframed as rent-default risk** |
| Property > Building > Floor > Unit > Bed hierarchy | **New** |
| Tenant invitation → onboarding workflow | **New** |
| Lease management (start/end, rent history, renewal) | **New** |
| Rent invoicing (monthly, prorated, late fee) | **New — replaces ad-hoc Bill** |
| Manual payment recording (cash/bank transfer) with receipt | **New** |
| Security deposit tracking + settlement statement | **New** |
| Move-in / move-out checklist + inventory + photos | **New** |
| Utility billing (fixed / meter-based / shared) | **New** |
| Expense tracking (maintenance, vendor, salary, etc.) | **New** |
| Notices (targeted: all / property / building / unit / tenant) | **New** |
| Notification abstraction (reminders, alerts) | **New — provider pluggable later** |
| Reports (rent, occupancy, expense, maintenance) — CSV/PDF export | **New** |
| Audit log | **New** |
| Online payment gateway (Razorpay/UPI) | **Deferred — architecture supports it, not built now** |
| SMS/WhatsApp/email/push delivery | **Deferred — abstraction built, no provider wired** |
| E-signature, KYC-provider integration | **Deferred** |
| Multi-owner SaaS / Super Admin tier | **Deferred — single-business for now** |

---

## 3. User roles & permissions

Four roles, not five — Super Admin is deferred since this is a single
business, not a multi-tenant SaaS yet (the data model won't block adding
it later, it's just not built now, per your own "don't build unneeded
future features" rule).

| Role | Who | Can see financials? | Key abilities |
|---|---|---|---|
| **Owner** (was `admin`) | Yadav | Everything | Full control: properties, units, leases, rent, expenses, reports, staff |
| **Manager** (was `staff`) | Receptionist/front desk | **Only if granted** (`can_view_financials` flag, off by default) | Manage tenants, maintenance, complaints, documents, notices, occupancy — not rent/expense figures unless permitted |
| **Tenant** (was `member`) | Anyone renting a unit | Only their own | View lease, pay rent, view deposit, upload documents, raise maintenance/complaints, view notices |
| *(sub-type)* **Student tenant** | Tenant renting a room/bed | Same as Tenant | Same, plus optional fields: mess charges, roommate info, curfew/visitor rules — configurable per property, not hardcoded |

The `owner` role and `PaymentDetails`-as-owner-page from the last phase are
removed; `PaymentDetails` becomes **"Refund payout details"**, attached to
any tenant, used at move-out settlement.

---

## 4. User journeys

**Owner (Yadav), end to end:**
Register → create Property → add Building/Floor → add Units → set
rent/deposit per unit → invite a tenant → verify their documents → confirm
lease → tenant moves in → rent auto-generates monthly → follow up on
overdue via dashboard → handle a maintenance ticket → tenant requests
move-out → inspect → settle deposit → unit goes vacant again.

**Tenant, end to end:**
Receive invitation → create account → upload documents → get verified →
accept lease → move in → get a rent reminder → pay → download receipt →
report a leak → track it to resolved → later, request move-out → get final
settlement.

**Student tenant:** same shape, plus sees mess/electricity/WiFi charges
broken out if the property has them configured.

---

## 5. Database ER model

```
Owner (Yadav's own account — reuses existing User/admin row)
  └── Property (name, type, address, amenities, status)
        └── Building (name)
              └── Floor (label)
                    └── Unit (unit_number, type: flat|room|bed,
                               area, bedrooms/bathrooms, furnished,
                               monthly_rent, deposit_amount, status)
                          └── Bed (optional, only for shared rooms)

User (role: owner | manager | tenant)
  └── TenantProfile (extends User when role=tenant: emergency_contact,
                      is_student, move_in_date)
        └── Lease (unit_id, tenant_id, start_date, end_date, rent,
                    deposit, notice_period_days, status)
              ├── RentInvoice (period, amount, due_date, late_fee, status)
              │     └── Payment (amount, method, reference, paid_at, receipt)
              ├── DepositRecord (amount, received_at, refund_status)
              │     └── Settlement (deductions[], refund_amount, finalized_at)
              ├── UtilityBill (utility_type, billing_model, amount, period)
              ├── MoveInInspection (checklist, photos, meter_reading)
              └── MoveOutInspection (checklist, photos, meter_reading, damage_notes)

MaintenanceRequest (unit_id, tenant_id, category, priority, status,
                     assigned_vendor, cost, resolved_at)
Complaint (tenant_id, category, status)   -- grievances, not repairs
Document (user_id, doc_type, status, stored_path)   -- reused as-is
InventoryItem (unit_id, name, quantity, condition)
Expense (property_id, category, amount, vendor, date)
Notice (title, body, target_scope: all|property|building|unit|tenant)
Notification (user_id, type, channel, sent_at, read_at)
AuditLog (user_id, action, entity_type, entity_id, before, after, at)
```

Key constraints (from your section 42 business rules): a `Unit` can have
at most one **active** `Lease` unless it's explicitly a shared unit
(double/triple room — multiple active leases point at the same unit, each
tied to a `Bed`); `Lease` end/renewal preserves rent history rather than
overwriting it; `Payment` records are never hard-deleted; `Settlement` is
immutable once finalized.

---

## 6. API architecture (resource groups)

```
/auth            register, login, refresh, staff/create-tenant
/properties      CRUD (owner/manager)
/units           CRUD, availability, search/filter (public for discovery)
/leases          create (from invitation), renew, terminate
/rent-invoices   list, generate (monthly job), mark-paid (manual)
/payments        record, list, receipt (PDF)
/deposits        record, settlement (compute + finalize)
/maintenance     create, list, assign, status transitions
/complaints      create, list, status transitions        (reused)
/documents       upload, list, verify                    (reused)
/notices         create (targeted), list
/expenses        CRUD, by-property report
/reports         rent, occupancy, expense, maintenance (CSV/PDF)
/notifications   list (in-app), mark-read
/audit           list (owner-only)
```

Every write to `RentInvoice`, `Payment`, `Lease`, and `Settlement` writes an
`AuditLog` row — this is the one place I'd add middleware rather than
hand-write it into every handler, to guarantee nothing gets missed.

---

## 7. Frontend page structure

```
Public:        /                         (unit discovery, no login)
                /units/:id                (detail + apply/book)
Auth:           /login, /invite/:token    (tenant accepts invitation)
Owner console:  /owner                    (the 10-question dashboard, §9)
                /owner/properties
                /owner/units
                /owner/tenants
                /owner/leases
                /owner/rent
                /owner/maintenance
                /owner/complaints
                /owner/documents
                /owner/expenses
                /owner/notices
                /owner/reports
                /owner/add-user
Manager console: same tree, financial figures hidden unless permitted
Tenant portal:  /tenant                   (rent, quick actions, §10)
                /tenant/lease
                /tenant/documents
                /tenant/maintenance
                /tenant/complaints
                /tenant/notices
```

---

## 8. Owner dashboard — answers the 10 questions from your §51

One screen, four zones: **Financial overview** (expected vs. collected vs.
overdue this month), **Occupancy** (occupied/vacant/maintenance per
property), **Attention-needed list** (overdue rent, expiring leases,
pending documents, unresolved maintenance — ranked, not buried in tabs),
**Recent activity** feed. No chart is shown without the number it's based
on also being visible as text, per your "no fake statistics" rule.

## 9. Tenant dashboard — mobile-first, per your §7/§40/§50

Single-column, in this order: current rent status + Pay button → quick
actions (maintenance, complaint, documents) → recent activity → notices.
Nothing below the fold that a phone user would have to hunt for.

---

## 10. Maintenance workflow

```
OPEN → ASSIGNED → IN_PROGRESS → WAITING_FOR_PARTS → RESOLVED → CLOSED
```
Priority (NORMAL/HIGH/URGENT/EMERGENCY) reuses the existing
complaint-classifier pattern, retrained on maintenance categories
(plumbing/electrical/internet/water/AC/appliance/furniture/structural/
security/other) instead of the current 5-category complaint set — same
architecture, different label set.

## 11. Rent/payment workflow

```
UPCOMING → DUE → (PARTIALLY_PAID | PAID | OVERDUE) → (WAIVED, rare)
```
A scheduled job generates the next period's `RentInvoice` per active lease;
reminders fire at -7 days, on due date, and on overdue (via the
notification abstraction — no provider wired yet, so in-app only for now).

## 12. Deposit & settlement workflow

`DepositRecord` created at lease start → at move-out, `MoveOutInspection`
records condition + damage → owner enters deductions with a required
reason each → `Settlement` computes `deposit − deductions − outstanding
rent/utilities = refund`, generates a statement, and locks once finalized.

## 13. Move-in / move-out

Move-in: verify docs → confirm deposit → record `MoveInInspection`
(checklist + photos + meter reading) → lease goes ACTIVE. Move-out: tenant
submits request → owner checks notice period → final meter reading →
`MoveOutInspection` → settlement (above) → unit → VACANT.

---

## 14. Security architecture

**Already true today** (carried over): bcrypt hashing, JWT access+refresh,
RBAC on every write route, document files served through a permission
check rather than a static folder, no secrets in the frontend bundle.

**Added this phase:** `AuditLog` on every financial/lease mutation;
`can_view_financials` permission flag for managers; rate limiting on
`/auth/login` (currently absent — a real gap worth closing regardless of
this phase, since brute-force login attempts aren't currently throttled).

## 15. Notification architecture

A `NotificationService` interface with one method — `send(user, type,
payload)` — and a single `InAppChannel` implementation for now. Adding
SMS/WhatsApp/email later is a new class implementing the same interface,
not a rewrite. This is deliberately the boring, correct way to keep a
provider swap from becoming a migration.

## 16. Tech stack

Unchanged from Yadav Stays — FastAPI, SQLAlchemy, PostgreSQL, React, TS,
Tailwind, Docker Compose — because it's already proven out and rewriting
the stack now would cost time without solving anything the current one
can't. Additions: **APScheduler** (in-process, no new infra) for the
monthly rent-generation and reminder jobs; document storage stays local
disk for now, with the code shaped so swapping in S3-compatible storage
later is a config change, not a rewrite.

---

## 17. Roadmap (builds on what's shipped, doesn't restart)

1. **Data model migration** — Property/Building/Floor/Unit/Bed, Lease,
   RentInvoice, migrate existing Room/Booking data into it
2. **Tenant invitation + onboarding** flow
3. **Rent engine** — generation job, manual payment recording, receipts
4. **Deposit + settlement** — inventory, inspections, statement
5. **Maintenance** split out from Complaints, priority AI retrained
6. **Utilities + expenses**
7. **Notices + notification abstraction**
8. **Reports** (CSV/PDF export)
9. **Audit log + manager permission flags + login rate limiting**
10. **Testing pass** — same bar as before: every phase gets pytest
    coverage and a live smoke test before it's called done

## 18. MVP (phases 1–4) vs. later (phases 5–9)

MVP is the part that directly answers "who owes me money and who's moving
in/out" — data model, onboarding, rent, deposits. Maintenance/utilities/
notices/reports matter but don't block the platform being usable day one.

## 19. Edge cases this design accounts for

Partial/late/overpayment on rent (invoice status handles all three);
shared units (multiple active leases per unit via Bed); tenant leaves
early (lease `TERMINATED` status, not deleted); rent changes mid-lease
(history preserved, not overwritten); duplicate payment entries (each
`Payment` is its own row against an invoice, total is computed not stored
redundantly); property archived, not deleted, once it has financial
history.
