# Import all models here so SQLAlchemy can resolve string-based relationship references
from app.models.organization import Organization  # noqa: F401
from app.models.user import User, Role  # noqa: F401
from app.models.tenant_profile import TenantProfile, EmergencyContact, PasswordResetToken  # noqa: F401
from app.models.audit import AuditLog  # noqa: F401
from app.models.complaint import Complaint, ComplaintCategory, ComplaintUrgency, ComplaintStatus  # noqa: F401
from app.models.community import Announcement, Event  # noqa: F401
from app.models.property_hierarchy import Property, Building, Floor, PropertyType, PropertyStatus  # noqa: F401
from app.models.unit import Unit, UnitType, UnitStatus, Bed, BedStatus  # noqa: F401
from app.models.lease import Lease, LeaseStatus, RentalAgreement, AgreementStatus  # noqa: F401
from app.models.move_in_out import MoveInChecklist, MoveOutInspection, DamageAssessment  # noqa: F401
from app.models.rent import RentInvoice, InvoiceStatus, Payment, PaymentMethod, PaymentStatus, PaymentOrder, PaymentWebhookEvent, Receipt  # noqa: F401
from app.models.deposit import DepositRecord, Settlement, RefundRecord, RefundStatus  # noqa: F401
from app.models.document import Document, DocumentType, VerificationStatus, DocumentAccessLog  # noqa: F401
from app.models.utility import Meter, MeterReading, UtilityBill, UtilityType, BillingType, UtilityStatus  # noqa: F401
from app.models.expense import Vendor, Expense, ExpenseCategory  # noqa: F401
from app.models.maintenance import MaintenanceRequest, MaintenanceCategory, MaintenancePriority, MaintenanceStatus, MaintenanceComment, MaintenanceSchedule  # noqa: F401
from app.models.invitation import TenantInvitation, InvitationStatus  # noqa: F401
from app.models.inventory import InventoryItem, ItemCondition  # noqa: F401
from app.models.notification import Notification, NotificationChannel, NotificationType, Notice  # noqa: F401
from app.models.knowledge_base import PropertyRule, PropertyFAQ  # noqa: F401
from app.models.payment_details import PaymentDetails  # noqa: F401
