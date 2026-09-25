# SocietyOS — Historical Plan

> This document describes the original SocietyOS/community-management
> project. Yadav Stays is now governed by [ARCHITECTURE.md](ARCHITECTURE.md)
> and [PRODUCTION_AUDIT.md](PRODUCTION_AUDIT.md). Do not use the old
> SocietyOS phase list as the current implementation checklist.

## Synopsis

Residential societies and apartment complexes in India are still largely run on
WhatsApp groups, paper registers, and — at best — dated PHP portals like the one
this project started from. Maintenance defaults go unnoticed until they've
piled up for months, complaints sit uncategorized in someone's inbox, and
committees have no forward-looking view of their own finances.

**SocietyOS** rebuilds the original Society/Housing Management System as a
modern, AI-assisted platform for the three people who actually run a society:
the **admin/committee**, **staff**, and **residents (members)**. It keeps the
original's core value — billing, announcements, events, member/staff records —
and adds a thin, genuinely useful layer of applied ML on top, rather than
bolting on AI for its own sake:

1. **Payment default risk scoring** — flags members likely to miss their next
   maintenance payment *before* it happens, based on their payment history,
   so the committee can follow up early instead of chasing arrears.
2. **Complaint triage (NLP)** — residents write complaints in free text;
   the system auto-categorizes them (plumbing / electrical / security /
   housekeeping / other) and flags urgency, so nothing sits unread in a queue.
3. **Collections forecasting** — a short-horizon forecast of next month's
   expected collections vs. dues, so the committee can plan maintenance work
   and vendor payments with actual numbers instead of guesswork.
4. **Resident assistant (grounded FAQ bot)** — answers common questions
   ("when is my bill due", "how do I raise a complaint", "what are the society
   rules on visitor parking") by grounding answers in the society's own bylaws
   and the resident's own account data — not a generic chatbot bolted on top.

This gives the project a genuine "why does this matter" story for a resume or
demo, beyond being CRUD-on-a-database: it's a small, coherent case study in
applying ML to a real operational problem, with clear before/after impact
(faster complaint resolution, earlier default intervention, predictable cash
flow).

## Why rebuild rather than patch

The original PHP app had real structural problems worth fixing at the root
rather than patching: plaintext password comparisons, three duplicate
login tables instead of one role-based user model, hand-duplicated code
between `admin/Members/*` and `members/Members/*`, and a registration flow
that inserted into a table the schema didn't even define. A clean rebuild
lets the data model, auth, and UI be designed once, correctly — and gives
room to add the AI layer without fighting inherited structure.

## Target stack

| Layer | Choice | Why |
|---|---|---|
| Backend | FastAPI (Python 3.11) | Matches your existing SOC/SIEM dashboard stack; async, typed, auto-generates OpenAPI docs |
| ORM / DB | SQLAlchemy 2.0 + PostgreSQL (SQLite for local dev) | Real relational integrity, easy Alembic migrations |
| Auth | JWT (access + refresh) + bcrypt via passlib | Stateless, standard, no session-table hacks |
| ML | scikit-learn (risk scoring, complaint classifier), pandas | Lightweight, explainable, no GPU/hosting burden |
| Assistant | Rule-grounded retrieval over society data + optional LLM call | Keeps answers accurate to *this* society's actual data instead of hallucinating policy |
| Frontend | React 18 + TypeScript + Vite | Fast dev loop, typed API contracts |
| Styling | Tailwind CSS, custom design tokens (see below) | Full control over a distinctive look, not default SaaS-card styling |
| State/data | React Query | Server-state caching, avoids manual loading/error boilerplate |
| Deployment | Docker Compose (api + db + web) | One command to run the whole stack anywhere |

## Design direction (UI/UX)

A society platform isn't a generic SaaS dashboard — it should feel civic and
grounded rather than like a startup analytics tool. Design tokens:

- **Color:** warm paper background `#FAF7F2`, deep forest-teal primary
  `#2F5D50` (trust, structure), ink text `#1F2A24`, marigold/ochre accent
  `#C97A2B` (used sparingly — action items, risk flags), sand surface
  `#EFE8DC` for cards/panels, a muted red `#B3492C` reserved only for
  overdue/urgent states.
- **Type:** *Fraunces* (serif, warm, a little characterful) for headings and
  numerals that matter (dues amounts, dashboard stats); *IBM Plex Sans* for
  UI chrome and body text — it reads as civic/technical without being cold.
- **Layout:** left sidebar navigation per role, content left-aligned with a
  max content width (no centered marketing-style hero blocks), bordered
  sections with a single hairline rule rather than stacked drop-shadow cards.
- **Principle:** numbers earn the serif treatment; everything structural
  (nav, tables, forms) stays in the sans. Risk/urgency is communicated by a
  small colored dot + label, never a full-card color wash.

## Data model (high level)

- `User` — id, name, email, hashed_password, role (`admin` / `staff` /
  `member`), unit_number, phone, created_at
- `Bill` — id, member_id, period, amount, due_date, status, generated_at
- `Payment` — id, bill_id, amount, paid_at, method
- `Complaint` — id, member_id, text, category (AI-assigned), urgency
  (AI-assigned), status, created_at
- `Announcement` — id, author_id, title, body, created_at
- `Event` — id, title, description, date, location
- `RiskScore` — id, member_id, score, computed_at (output of the ML model,
  recomputed periodically — not stored redundantly on the user)

## Build phases

1. **Data model & backend scaffold** — SQLAlchemy models, Alembic, FastAPI
   app structure, health check.
2. **Auth & RBAC** — register/login, JWT issuance, `require_role()`
   dependency, replacing the original's three-table login entirely.
3. **Core CRUD** — members/staff, billing + payments, announcements, events.
4. **AI layer** —
   - train the default-risk model on (seeded, synthetic-for-now) payment
     history; expose `/ai/risk/{member_id}`
   - TF-IDF + classifier for complaint categorization, wired into
     `POST /complaints`
   - simple forecast endpoint for next-period collections
   - resident assistant endpoint grounded in the member's own bill/complaint
     data
5. **Frontend** — design tokens in Tailwind config, auth pages, role-scoped
   dashboards (admin: stats + risk list + complaint queue; member: bills +
   complaint form + assistant; staff: registry).
6. **Tests & seed data** — pytest for auth/CRUD, a seed script with
   realistic sample members/bills/complaints so the ML features have
   something to train/demo on.
7. **Containerize & document** — Docker Compose, README with setup and a
   short "what's AI here and why" section for anyone evaluating the project.

## What's genuinely demo-able vs. what's a documented stretch goal

To be direct about scope: the risk model and complaint classifier are
trained on **seeded/synthetic data** in this scaffold, since there's no real
production history yet — that's normal and worth stating plainly in the
README rather than implying real-world validation. The architecture is built
so that swapping in real data later is just a retraining step, not a redesign.
Face recognition for visitor entry and a full LLM-backed assistant (vs. the
grounded rule-based version above) are noted as stretch goals, not built in
this pass — they'd need infra (webcam/edge inference, an LLM API key) beyond
what a scaffold should assume you want to pay for by default.
