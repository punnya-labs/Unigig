from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateMediaStorage(FileSystemStorage):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("location", settings.PRIVATE_MEDIA_ROOT)
        super().__init__(*args, **kwargs)


private_media_storage = PrivateMediaStorage()


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ("job_seeker", "Job Seeker"),
        ("employer", "Employer"),
        ("admin", "Admin"),
    ]
    EMPLOYER_TYPE_CHOICES = [
        ("", "Not Applicable"),
        ("company", "Registered Company"),
        ("individual", "Individual Employer"),
    ]
    VERIFICATION_CHOICES = [
        ("unverified", "Unverified"),
        ("pending", "Pending Review"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    STATUS_CHOICES = [
        ("active", "Active"),
        ("suspended", "Suspended"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="job_seeker")
    phone = models.CharField(max_length=24, blank=True)
    employer_type = models.CharField(max_length=20, choices=EMPLOYER_TYPE_CHOICES, blank=True)
    company_name = models.CharField(max_length=160, blank=True)
    company_address = models.TextField(blank=True)
    contact_person = models.CharField(max_length=160, blank=True)
    business_type = models.CharField(max_length=120, blank=True)
    business_registration = models.CharField(max_length=160, blank=True)
    website = models.URLField(max_length=240, blank=True)
    business_description = models.TextField(blank=True)
    skills = models.TextField(blank=True)
    college = models.CharField(max_length=180, blank=True)
    course = models.CharField(max_length=180, blank=True)
    education = models.TextField(blank=True)
    qualifications = models.TextField(blank=True)
    experience = models.TextField(blank=True)
    profile_photo = models.FileField(storage=private_media_storage, upload_to="profile_photos/", blank=True)
    resume = models.FileField(storage=private_media_storage, upload_to="resumes/", blank=True)
    document_label = models.CharField(max_length=120, blank=True)
    document_ref = models.CharField(max_length=180, blank=True)
    verification_status = models.CharField(
        max_length=20, choices=VERIFICATION_CHOICES, default="unverified"
    )
    verification_note = models.TextField(blank=True)
    account_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


def _company_doc_upload_path(instance, filename):
    import uuid
    from pathlib import Path

    ext = Path(filename).suffix.lower()
    if ext not in {".pdf", ".jpg", ".jpeg", ".png"}:
        ext = ".bin"
    return f"company_docs/{uuid.uuid4().hex}{ext}"


class VerificationDocument(models.Model):
    profile = models.ForeignKey(
        UserProfile, on_delete=models.CASCADE, related_name="documents"
    )
    original_name = models.CharField(max_length=255)
    file = models.FileField(storage=private_media_storage, upload_to=_company_doc_upload_path)
    content_type = models.CharField(max_length=120, blank=True)
    file_size = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.original_name} ({self.profile.user.username})"


class StudentDocument(models.Model):
    profile = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="student_documents")
    original_name = models.CharField(max_length=255)
    file = models.FileField(storage=private_media_storage, upload_to="student_documents/")
    content_type = models.CharField(max_length=120, blank=True)
    file_size = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]


class SavedJob(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_jobs"
    )
    gig = models.ForeignKey(
        "Gig", on_delete=models.CASCADE, related_name="saved_by"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "gig"], name="unique_saved_job")
        ]

    def __str__(self):
        return f"{self.user.username} saved {self.gig.title}"


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    description = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Gig(models.Model):
    GIG_TYPE_CHOICES = [
        ("part_time", "Part-Time"),
        ("urgent", "Emergency Gig"),
        ("one_time", "One-Time"),
        ("project", "Skill-Based Project"),
    ]
    WORK_MODE_CHOICES = [
        ("on_site", "On-Site"),
        ("remote", "Remote"),
        ("hybrid", "Hybrid"),
    ]
    STATUS_CHOICES = [
        ("pending_review", "Pending Review"),
        ("open", "Open"),
        ("paused", "Paused"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("closed", "Closed"),
        ("removed", "Removed"),
        ("disputed", "Disputed"),
    ]

    title = models.CharField(max_length=180)
    employer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posted_gigs"
    )
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="gigs"
    )
    gig_type = models.CharField(max_length=20, choices=GIG_TYPE_CHOICES, default="part_time")
    work_mode = models.CharField(max_length=20, choices=WORK_MODE_CHOICES, default="on_site")
    location = models.CharField(max_length=160)
    timing = models.CharField(max_length=160, blank=True)
    pay_amount = models.DecimalField(max_digits=10, decimal_places=2)
    pay_basis = models.CharField(max_length=40, default="per shift")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open")
    description = models.TextField(blank=True)
    requirements = models.TextField(blank=True)
    is_flagged = models.BooleanField(default=False)
    moderation_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"


class Application(models.Model):
    STATUS_CHOICES = [
        ("submitted", "Submitted"),
        ("shortlisted", "Shortlisted"),
        ("rejected", "Rejected"),
        ("interview", "Interview Scheduled"),
        ("offer_sent", "Offer Sent"),
        ("hired", "Hired"),
        ("completed", "Completed"),
        ("withdrawn", "Withdrawn"),
    ]

    gig = models.ForeignKey(Gig, on_delete=models.CASCADE, related_name="applications")
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="gig_applications")
    cover_note = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="submitted")
    employer_note = models.TextField(blank=True)
    hours_worked = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [models.UniqueConstraint(fields=["gig", "applicant"], name="unique_gig_application")]

    def __str__(self):
        return f"{self.applicant.username} -> {self.gig.title} ({self.status})"


class Interview(models.Model):
    STATUS_CHOICES = [("scheduled", "Scheduled"), ("completed", "Completed"), ("cancelled", "Cancelled")]
    RESPONSE_CHOICES = [("pending", "Pending"), ("accepted", "Accepted"), ("change_requested", "Change Requested")]
    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="interview")
    scheduled_at = models.DateTimeField()
    instructions = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="scheduled")
    applicant_response = models.CharField(max_length=20, choices=RESPONSE_CHOICES, default="pending")
    change_request = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheduled_at"]


class JobOffer(models.Model):
    STATUS_CHOICES = [("pending", "Pending"), ("accepted", "Accepted"), ("declined", "Declined")]
    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="offer")
    pay_amount = models.DecimalField(max_digits=10, decimal_places=2)
    pay_basis = models.CharField(max_length=40, default="per shift")
    details = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)


class GigInvitation(models.Model):
    STATUS_CHOICES = [("sent", "Sent"), ("applied", "Applied"), ("declined", "Declined")]
    gig = models.ForeignKey(Gig, on_delete=models.CASCADE, related_name="invitations")
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="gig_invitations")
    message = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="sent")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["gig", "applicant"], name="unique_gig_invitation")]


class Attendance(models.Model):
    STATUS_CHOICES = [("expected", "Expected"), ("joined", "Joined"), ("present", "Present"), ("absent", "Absent")]
    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="attendance")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="expected")
    otp_hash = models.CharField(max_length=256, blank=True)
    otp_expires_at = models.DateTimeField(null=True, blank=True)
    otp_attempts = models.PositiveSmallIntegerField(default=0)
    joined_at = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=240, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class Report(models.Model):
    TARGET_TYPE_CHOICES = [
        ("gig", "Gig"),
        ("user", "User"),
        ("review", "Review"),
    ]
    STATUS_CHOICES = [
        ("open", "Open"),
        ("investigating", "Investigating"),
        ("resolved", "Resolved"),
        ("dismissed", "Dismissed"),
    ]

    reporter_name = models.CharField(max_length=120)
    target_type = models.CharField(max_length=20, choices=TARGET_TYPE_CHOICES)
    target_label = models.CharField(max_length=180)
    gig = models.ForeignKey(
        Gig, on_delete=models.SET_NULL, null=True, blank=True, related_name="reports"
    )
    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reports_received"
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reports_submitted"
    )
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open")
    resolution_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.target_label} ({self.get_status_display()})"


class Transaction(models.Model):
    TYPE_CHOICES = [
        ("payment", "Gig Payment"),
        ("commission", "Commission"),
        ("credit_purchase", "Credit Purchase"),
        ("refund", "Refund"),
        ("payout", "Payout"),
    ]
    STATUS_CHOICES = [
        ("completed", "Completed"),
        ("pending", "Pending"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
        ("disputed", "Disputed"),
    ]

    reference_id = models.CharField(max_length=40, unique=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="transactions"
    )
    gig = models.ForeignKey(
        Gig, on_delete=models.SET_NULL, null=True, blank=True, related_name="transactions"
    )
    tx_type = models.CharField(max_length=24, choices=TYPE_CHOICES)
    gross_amount = models.DecimalField(max_digits=12, decimal_places=2)
    commission_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=6, default="INR")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    note = models.CharField(max_length=220, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference_id} - {self.gross_amount} {self.currency}"


class AuditLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="audit_events"
    )
    actor_name = models.CharField(max_length=120)
    action = models.CharField(max_length=120)
    target_type = models.CharField(max_length=40)
    target_id = models.CharField(max_length=60, blank=True)
    target_label = models.CharField(max_length=180)
    reason = models.TextField(blank=True)
    before_state = models.JSONField(default=dict, blank=True)
    after_state = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.actor_name}: {self.action} ({self.target_label})"


class Review(models.Model):
    STATUS_CHOICES = [
        ("visible", "Visible"),
        ("flagged", "Flagged"),
        ("hidden", "Hidden"),
        ("removed", "Removed"),
    ]

    reviewer_name = models.CharField(max_length=120)
    target_label = models.CharField(max_length=180)
    gig = models.ForeignKey(
        Gig, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviews"
    )
    application = models.OneToOneField(
        Application, on_delete=models.SET_NULL, null=True, blank=True, related_name="review"
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviews_written"
    )
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviews_received"
    )
    rating = models.PositiveSmallIntegerField(default=5)
    comment = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="visible")
    moderation_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reviewer_name} -> {self.target_label} ({self.rating}/5)"


class Announcement(models.Model):
    AUDIENCE_CHOICES = [
        ("all", "All Users"),
        ("job_seekers", "Job Seekers (Students)"),
        ("employers", "Companies / Employers"),
    ]
    PRIORITY_CHOICES = [
        ("info", "Info"),
        ("important", "Important"),
        ("urgent", "Urgent"),
    ]

    title = models.CharField(max_length=180)
    message = models.TextField()
    audience = models.CharField(max_length=20, choices=AUDIENCE_CHOICES, default="all")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="info")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="announcements"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.get_audience_display()})"


class AIMonitorEvent(models.Model):
    COMPONENT_CHOICES = [
        ("gig_matching", "Gig Matching & Ranking"),
        ("fraud_screening", "Suspicious Listing Detection"),
        ("resume_parser", "Resume Parsing Service"),
    ]
    STATUS_CHOICES = [
        ("healthy", "Healthy"),
        ("degraded", "Degraded"),
        ("fallback", "Non-AI Fallback Active"),
    ]

    component = models.CharField(max_length=40, choices=COMPONENT_CHOICES)
    model_version = models.CharField(max_length=60, default="baseline-v1.0")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="fallback")
    summary = models.TextField()
    is_flagged = models.BooleanField(default=False)
    latency_ms = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_component_display()} ({self.status})"


class SecurityEvent(models.Model):
    EVENT_TYPES = [
        ("failed_login", "Failed Login"),
        ("admin_login", "Admin Sign In"),
        ("account_suspended", "Account Suspended"),
        ("suspicious_gig", "Suspicious Gig Flagged"),
        ("signup", "New Account Registration"),
        ("logout", "Admin Sign Out"),
    ]
    SEVERITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
    ]

    event_type = models.CharField(max_length=32, choices=EVENT_TYPES)
    severity = models.CharField(max_length=12, choices=SEVERITY_CHOICES, default="low")
    actor_label = models.CharField(max_length=120, blank=True)
    ip_address = models.CharField(max_length=64, blank=True)
    detail = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.severity}] {self.event_type}: {self.actor_label}"
