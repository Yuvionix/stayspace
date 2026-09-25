# Yadav Stays — Property & Rental Management Platform

A full property-operations platform for Yadav's flats and lodge rooms:
Property → Building → Floor → Unit → Bed hierarchy, tenant invitations,
leases, rent invoicing with receipts, security deposit settlement,
maintenance ticketing with AI triage, and document verification — built to
the spec in `ARCHITECTURE.md`.

This is a rebuild, not an add-on: the earlier `SocietyOS`/`Yadav Stays`
booking system (Room/Booking/Bill) has been fully replaced. `PLAN.md` is
kept for history; `ARCHITECTURE.md` is the current design document.

## Why this project exists

Yadav Stays is built to run the daily operations of a property business in
one place. The business owns and rents flats, lodge rooms, and shared rooms,
so the important work is not only finding a room. It is keeping the complete
record of who lives where, what they owe, which documents are verified, what
repairs are open, and how a deposit is settled when a tenant leaves.

Before this platform, those activities could be spread across spreadsheets,
chat messages, paper receipts, and separate booking records. That makes it
easy to lose payment history, double-assign a unit, miss a maintenance issue,
or calculate a deposit refund inconsistently. This project turns those manual
processes into traceable workflows with role-based access and a shared source
of truth.

This is an operations system, not a marketplace. Public visitors can browse
available units, but leasing, payments, tenant records, and property
management require authentication and the appropriate role.

## Who uses it

- **Owner/admin:** manages properties, units, tenants, leases, rent,
  deposits, documents, maintenance, and operational decisions.
- **Manager/staff:** handles front-desk and day-to-day work such as tenant
  onboarding, document review, occupancy, maintenance, and complaints.
- **Tenant/member:** views their lease and rent, submits payments or payment
  information, uploads documents, reports issues, and requests move-out.
- **Public visitor:** browses available units and receives recommendations
  without creating an account.

Organization membership is enforced by the backend. Authenticated users only
see property-hierarchy records belonging to their organization, while a
super-admin can operate across organizations when that platform capability is
needed.

## What the platform is used for

The system connects the full rental lifecycle:

1. Create the property structure: property, building, floor, unit, and bed.
2. Configure rent, deposits, unit status, and shared-room availability.
3. Invite a tenant to a specific unit or bed and complete onboarding.
4. Verify tenant documents and activate a lease with overlap protection.
5. Generate rent invoices, record payments, and upload PDF/image payment proof.
6. Track maintenance requests separately from tenant complaints.
7. Follow a request from triage through assignment, repair, and resolution.
8. Receive a move-out request, calculate deductions, and finalize the deposit
   settlement with an immutable record.
9. Use dashboards and AI-assisted suggestions to prioritize work and support
   operational decisions.
10. Review in-app notifications and audit history for important account,
   lease, payment, complaint, maintenance, and document actions.

## Why the main features exist

- **Property hierarchy** prevents units from becoming disconnected records
  and supports both flats and lodge/shared-room operations.
- **Invitations** ensure a tenant is connected to the correct unit before
  account creation and leasing.
- **Leases and overlap checks** prevent two people from being assigned the
  same unit or bed for overlapping dates.
- **Invoices and receipts** provide an auditable rent history instead of
  relying on chat messages or informal payment notes.
- **Payment proof uploads** let renters attach a UPI screenshot, bank receipt,
  or PDF proof to a recorded rent payment.
- **Deposit settlement** makes deductions explainable and preserves the final
  calculation for future reference.
- **Maintenance versus complaints** separates physical repair work from
  service grievances so each can have the right workflow.
- **Document verification** gives staff a controlled review process for tenant
  documents and restricts file access to authorized users.
- **AI assistance** supports classification, prioritization, recommendations,
  and rent-risk signals; it assists staff and does not replace approval or
  financial decisions.
- **Organization isolation** prevents one business or organization from
  accidentally viewing another organization’s property data.
- **Renter onboarding** collects identity, origin, purpose of stay, work or
  study details, addresses, and emergency contact information before private
  renter workflows are used.

## Typical usage

### Owner or manager

Start the backend and frontend, sign in to the admin console, create the
property hierarchy, then invite tenants. Use the tenant, lease, rent,
maintenance, document, and deposit screens to process each lifecycle step.
The API also exposes interactive documentation at `/docs` while the backend
is running.

### Tenant

Open the invitation link, create the account, upload requested documents,
review the lease, and use the tenant portal to view rent, submit maintenance
requests, raise complaints, and request move-out.

### Public visitor

Use the homepage to browse available units and request a recommendation. No
login is required for discovery, but private tenant and operational actions
remain protected by the API.

## What's implemented, tested end-to-end

**56 passing pytest tests**, plus a live curl walkthrough of the exact
scenario in the architecture doc: browse units with no account → owner
invites a tenant to a specific unit → tenant accepts and creates their
account → owner creates and activates the lease (recording the deposit) →
rent invoice generated → tenant pays → receipt available → tenant reports
a leak (AI classifies it *plumbing/high*) → owner advances it through the
repair workflow → tenant requests move-out → owner computes and finalizes
the deposit settlement with correct refund math.

- **Auth & roles** — Owner (`admin`), Manager/receptionist (`staff`),
  Tenant (`member`), and platform-level super-admin support. Organization
  membership is enforced server-side for property, building, floor, and unit
  management; users cannot list or create data across organization boundaries.
- **Property hierarchy** — Property → Building → Floor → Unit → Bed
- **Public discovery** — browse available units and get an AI-ranked
  recommendation with no account, kept deliberately separate from leasing
  itself (per the "don't build a marketplace, build operations" principle)
- **Tenant invitations** — owner invites a specific person to a specific
  unit; they accept via a link and create their account
- **Leases** — with real overlap protection: a unit or a specific bed in a
  shared room can't be double-leased for overlapping dates, and a unit's
  public availability correctly reflects bed-level occupancy in shared rooms
- **Rent** — monthly invoice generation (idempotent), manual payment
  recording (cash/UPI/bank transfer/etc.), receipts, PDF/image payment proof,
  `DD-MM-YYYY` invoice dates, and an overdue-marking endpoint standing in for
  a scheduled job
- **Deposits & settlement** — record deposit, compute refund with required
  reasons for any deduction, finalize (immutable afterward)
- **Maintenance** — AI-classified by category and priority (emergency
  issues surface first), OPEN → ASSIGNED → IN_PROGRESS → RESOLVED → CLOSED
- **Complaints** — kept distinct from maintenance (grievances vs. repairs,
  per the spec)
- **Documents** — upload, staff/admin verification queue, permission-gated
  file access
- **Refund payout details** — tenant-side bank/UPI info for deposit
  refunds, masked to admin/staff view
- **Tenant onboarding** — profile form with personal details, purpose of stay,
  work/study information, address, guardian contact, and lease-linked unit
  context
- **Account security** — authenticated password changes with current-password
  verification and strength validation
- **Operations visibility** — in-app notifications, audit-log API, vacant-unit
  display, overdue renter/unit display, and maintenance/complaint location
  context
- **Property setup** — owners can create properties, buildings, floors, and
  units; a manually entered property is refreshed into the unit selector
- **Production safeguards** — startup schema creation is disabled in favor of
  migrations, runtime configuration is validated, and health/readiness
  endpoints are available for deployment checks. Password changes, in-app
  notifications, and owner-visible audit logs are also implemented.

## AI, where it changes an outcome

- **Payment/rent-default risk** — logistic regression on invoice history
- **Maintenance triage** — TF-IDF classifier + keyword fallback, retrained
  from the earlier complaint-classifier pattern on maintenance categories;
  emergency keywords (fire, gas leak, flooding) force top priority
- **Complaint triage** — same pattern, for grievances
- **Unit recommendation** — ranks available units against a stated budget
  and preferences with a plain-English reason per unit
- **Dynamic pricing suggestion** — explainable, occupancy-driven rule
  (not a black box) for monthly/daily rate suggestions

All models train on **synthetic seed data** (`scripts/seed.py`) — stated
plainly rather than implied to be validated on real history.

## What's deferred (see `ARCHITECTURE.md` §17 for the full roadmap)

The following roadmap items remain: utility
billing, expense tracking, notices/broadcast announcements, a real
notification provider (SMS/WhatsApp/email — only in-app data exists),
CSV/PDF reports, manager financial-visibility permission enforcement in the UI,
and login rate limiting. Also not built: online
payment gateway integration, move-in/move-out inspection checklists with
photos, and inventory-item tracking (the `InventoryItem` model exists but
has no UI yet). Organization isolation is implemented for the current property
hierarchy, but the remaining domain routers still require a complete
cross-organization authorization audit before production deployment.

## Quick start (local, no Docker)

### Backend

**Requires Python 3.12** (not 3.13/3.14) — see the note in `.python-version`;
numpy/pandas/scikit-learn don't have prebuilt wheels for newer Python
releases yet.

```bash
cd backend
python3.12 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
python -m scripts.seed          # creates DB, seeds properties/units/leases, trains AI models
uvicorn app.main:app --reload   # http://localhost:8000, docs at /docs
```

Demo accounts:
- `admin@societyos.dev` / `admin123` — Yadav (owner)
- `staff@societyos.dev` / `staff123` — manager/receptionist
- Seeded tenants: printed to console when you run the seed script
  (e.g. `priya.sharma0@societyos.dev` / `member123`)

### Frontend

```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

The homepage (`/`) is the public unit-discovery page — no login needed.
Leasing starts with the owner sending an invitation from `/admin/invitations`.

## Project structure

```
backend/app/
  models/     User, Property, Building, Floor, Unit, Bed, Lease,
              RentInvoice, Payment, DepositRecord, Settlement,
              MaintenanceRequest, Complaint, Document, TenantInvitation,
              InventoryItem (model only, no UI yet)
  routers/    auth, users, properties, units, leases, rent, deposits,
              maintenance, complaints, documents, payment_details,
              invitations, assistant, community
  services/ai/  risk_model, maintenance_classifier, complaint_classifier,
                pricing, recommender
  scripts/seed.py

frontend/src/pages/
  public/     Browse, UnitDetail, InvitationAccept  (no login required)
  auth/       Login
  admin/      Dashboard, Properties, Units, Invitations, Leases, Rent,
              Deposits, Maintenance, Complaints, DocumentVerification,
              AddUser, Registry
  member/     Dashboard, Profile, Rent, Maintenance, RaiseComplaint, Assistant
  shared/     Documents, PaymentDetails, AccountSecurity

ARCHITECTURE.md   Full design doc: roles, ER model, API, workflows,
                   security, roadmap — read this before extending
PLAN.md            Superseded — kept for history from the earlier
                   booking-system phase
```

## Running the tests

```bash
cd backend
source venv/bin/activate
pytest -q
```

The current verified result is **56 passed**. A clean database can be created
with `alembic upgrade head`; use migrations for deployed environments instead
of relying on local development schema creation.
