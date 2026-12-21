"""Organization scoping for records associated with a rental lease."""
from sqlalchemy.orm import Session

from app.models.lease import Lease
from app.models.property_hierarchy import Building, Floor, Property
from app.models.unit import Unit
from app.models.user import User


def organization_lease_ids(db: Session, user: User):
    query = (db.query(Lease.id)
             .join(Unit, Lease.unit_id == Unit.id)
             .join(Floor, Unit.floor_id == Floor.id)
             .join(Building, Floor.building_id == Building.id)
             .join(Property, Building.property_id == Property.id))
    if user.organization_id is None:
        return query.filter(False)
    return query.filter(Property.organization_id == user.organization_id)
