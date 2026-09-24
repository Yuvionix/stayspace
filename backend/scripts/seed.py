"""
Seeds the database with a realistic property/unit/lease structure and
trains the AI models on synthetic-but-plausible data, since there's no
real production history yet. Run with:

    python -m scripts.seed

from the backend/ directory (with the venv active).
"""
import random
from datetime import date, timedelta

import pandas as pd

from app.db.database import Base, engine, SessionLocal
from app.models.user import User, Role
from app.models.property_hierarchy import Property, Building, Floor, PropertyType
from app.models.unit import Unit, UnitType, UnitStatus, Bed, BedStatus
from app.models.lease import Lease, LeaseStatus
from app.models.rent import RentInvoice, InvoiceStatus, Payment, PaymentMethod
from app.models.maintenance import MaintenanceRequest
from app.core.security import hash_password
from app.services.ai import risk_model, complaint_classifier, maintenance_classifier

random.seed(42)

FIRST_NAMES = ["Aarav", "Priya", "Rohan", "Ishita", "Kabir", "Meera", "Vikram", "Anya", "Dev", "Nisha"]
LAST_NAMES = ["Sharma", "Iyer", "Patel", "Nair", "Reddy", "Gupta", "Menon", "Rao", "Singh", "Das"]

COMPLAINT_SAMPLES = [
    ("The security guard was not at the gate this morning", "security"),
    ("Unauthorized person seen loitering near block B", "security"),
    ("Garbage was not collected for three days", "housekeeping"),
    ("Cockroaches in the stairwell near block A", "housekeeping"),
    ("Common area smells bad near the waste disposal", "housekeeping"),
    ("Requesting a change to the visitor parking policy", "other"),
    ("Asking about the annual maintenance meeting schedule", "other"),
]

MAINTENANCE_SAMPLES = [
    ("Bathroom leak", "There is a water leak from the ceiling in the bathroom", "plumbing"),
    ("Dripping tap", "Kitchen tap is dripping continuously", "plumbing"),
    ("Blocked drain", "Drain in the parking area is blocked, water pooling", "plumbing"),
    ("Socket sparking", "Power socket in the living room sparked yesterday", "electrical"),
    ("Lights out", "Common area lights on floor 3 are not working", "electrical"),
    ("WiFi down", "Internet has been down since this morning", "internet"),
    ("No water", "No water supply since last night", "water"),
    ("AC not cooling", "The AC is running but not cooling the room", "ac"),
    ("Fridge not working", "Refrigerator stopped cooling", "appliance"),
    ("Broken chair", "One of the chairs in the room is broken", "furniture"),
    ("Ceiling crack", "There's a visible crack forming on the bedroom ceiling", "structural"),
    ("Door lock stuck", "The main door lock is stuck and hard to open", "security"),
]

UNITS_PLAN = [
    # (building, floor, unit_number, unit_type, rent, deposit, beds)
    ("Block A", "1st Floor", "A-101", UnitType.flat, 22000, 44000, None),
    ("Block A", "1st Floor", "A-102", UnitType.flat, 18000, 36000, None),
    ("Block A", "2nd Floor", "A-201", UnitType.studio, 15000, 30000, None),
    ("Block B", "Ground Floor", "B-G01", UnitType.room, 8000, 16000, 2),   # double-sharing
    ("Block B", "Ground Floor", "B-G02", UnitType.room, 6500, 13000, 3),   # triple-sharing
    ("Block B", "1st Floor", "B-101", UnitType.room, 12000, 24000, None),  # single
]


def build_synthetic_risk_dataset(n=300) -> pd.DataFrame:
    rows = []
    for _ in range(n):
        months = random.randint(1, 60)
        bills = min(6, max(1, months))
        missed = random.choices([0, 1, 2, 3], weights=[70, 15, 10, 5])[0]
        missed = min(missed, bills)
        late = random.choices([0, 1, 2], weights=[60, 25, 15])[0]
        late = min(late, bills - missed)
        on_time = max(0, bills - missed - late)
        avg_days_late = round(late * random.uniform(2, 10), 1)

        risk_signal = missed * 2 + late * 0.5
        defaulted_next = 1 if risk_signal >= 2 and random.random() < 0.8 else (1 if random.random() < 0.05 else 0)

        rows.append({
            "months_as_member": months, "bills_last_6": bills,
            "on_time_payments_last_6": on_time, "late_payments_last_6": late,
            "missed_payments_last_6": missed, "avg_days_late": avg_days_late,
            "defaulted_next": defaulted_next,
        })
    return pd.DataFrame(rows)


def train_ai_models():
    print("Training rent-default risk model on synthetic data...")
    df = build_synthetic_risk_dataset()
    metrics = risk_model.train(df)
    print(f"  risk model -> {metrics}")

    print("Training complaint classifier on seed complaint text...")
    texts = [t for t, _ in COMPLAINT_SAMPLES]
    labels = [c for _, c in COMPLAINT_SAMPLES]
    metrics = complaint_classifier.train(texts, labels)
    print(f"  complaint classifier -> {metrics}")

    print("Training maintenance classifier on seed maintenance text...")
    texts = [f"{t}. {d}" for t, d, _ in MAINTENANCE_SAMPLES]
    labels = [c for _, _, c in MAINTENANCE_SAMPLES]
    metrics = maintenance_classifier.train(texts, labels)
    print(f"  maintenance classifier -> {metrics}")


def seed_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if db.query(User).count() > 0:
        print("Database already has users — skipping data seed (models will still retrain).")
        db.close()
        train_ai_models()
        return

    admin = User(name="Yadav (Owner)", email="admin@societyos.dev",
                 hashed_password=hash_password("admin123"), role=Role.admin)
    staff = User(name="Ramesh (Manager)", email="staff@societyos.dev",
                 hashed_password=hash_password("staff123"), role=Role.staff, can_view_financials=True)
    db.add_all([admin, staff])
    db.commit()

    # Property hierarchy
    prop = Property(name="Green Valley Residency", property_type=PropertyType.apartment,
                     address="MG Road", city="Bengaluru", state="Karnataka", pincode="560001")
    db.add(prop)
    db.commit()

    buildings: dict[str, Building] = {}
    floors: dict[tuple, Floor] = {}
    units = []
    for b_name, f_label, unit_no, unit_type, rent, deposit, bed_count in UNITS_PLAN:
        if b_name not in buildings:
            b = Building(property_id=prop.id, name=b_name)
            db.add(b)
            db.commit()
            buildings[b_name] = b
        building = buildings[b_name]

        key = (b_name, f_label)
        if key not in floors:
            f = Floor(building_id=building.id, label=f_label)
            db.add(f)
            db.commit()
            floors[key] = f
        floor = floors[key]

        unit = Unit(
            floor_id=floor.id, unit_number=unit_no, unit_type=unit_type,
            monthly_rent=rent, deposit_amount=deposit,
            bedrooms=2 if unit_type == UnitType.flat else 1,
            has_ac=random.random() > 0.4, has_attached_bath=unit_type != UnitType.room or bed_count is None,
            food_included=unit_type == UnitType.room, max_occupancy=bed_count or 1,
            status=UnitStatus.available,
        )
        db.add(unit)
        db.commit()
        units.append((unit, bed_count))

        if bed_count:
            for i in range(bed_count):
                db.add(Bed(unit_id=unit.id, label=f"Bed {chr(65 + i)}"))
            db.commit()

    print(f"Seeded 1 property, {len(buildings)} buildings, {len(units)} units.")

    # Tenants + leases + invoices
    members = []
    today = date.today()
    for i in range(10):
        fn, ln = random.choice(FIRST_NAMES), random.choice(LAST_NAMES)
        m = User(
            name=f"{fn} {ln}", email=f"{fn.lower()}.{ln.lower()}{i}@societyos.dev",
            hashed_password=hash_password("member123"), role=Role.member,
            phone=f"9{random.randint(100000000, 999999999)}",
            is_student=random.random() < 0.4,
        )
        members.append(m)
    db.add_all(members)
    db.commit()

    leases = []
    for i, member in enumerate(members[:6]):
        unit, bed_count = units[i % len(units)]
        bed = None
        if bed_count:
            available_bed = db.query(Bed).filter(Bed.unit_id == unit.id, Bed.status == BedStatus.available).first()
            if available_bed:
                bed = available_bed
                bed.status = BedStatus.occupied

        start = today - timedelta(days=random.randint(30, 200))
        lease = Lease(
            unit_id=unit.id, bed_id=bed.id if bed else None, tenant_id=member.id,
            start_date=start, monthly_rent=unit.monthly_rent, deposit_amount=unit.deposit_amount,
            status=LeaseStatus.active,
        )
        db.add(lease)
        db.commit()
        leases.append(lease)

        if not bed:
            unit.status = UnitStatus.occupied
    db.commit()
    print(f"Seeded {len(leases)} active leases.")

    for lease in leases:
        for months_ago in range(4):
            period_date = (today.replace(day=1) - timedelta(days=30 * months_ago))
            period = period_date.strftime("%Y-%m")
            due = period_date.replace(day=5)
            status = random.choices(
                [InvoiceStatus.paid, InvoiceStatus.due, InvoiceStatus.overdue], weights=[75, 15, 10],
            )[0]
            invoice = RentInvoice(lease_id=lease.id, period=period, amount=lease.monthly_rent, due_date=due, status=status)
            db.add(invoice)
            db.flush()
            if status == InvoiceStatus.paid:
                db.add(Payment(invoice_id=invoice.id, amount=lease.monthly_rent,
                                method=random.choice([PaymentMethod.upi, PaymentMethod.cash, PaymentMethod.bank_transfer])))
    db.commit()
    print(f"Seeded rent invoices with 4 months of history per lease.")

    for lease in leases[:3]:
        title, desc, _ = random.choice(MAINTENANCE_SAMPLES)
        req = MaintenanceRequest(lease_id=lease.id, tenant_id=lease.tenant_id, title=title, description=desc)
        db.add(req)
    db.commit()
    print("Seeded a few sample maintenance requests (uncategorized until AI training runs below).")

    db.close()
    train_ai_models()


if __name__ == "__main__":
    seed_db()
