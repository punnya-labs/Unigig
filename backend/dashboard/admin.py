from django.contrib import admin
from .models import (
    AIMonitorEvent,
    Announcement,
    AuditLog,
    Category,
    Gig,
    Report,
    Review,
    SavedJob,
    SecurityEvent,
    StudentDocument,
    Transaction,
    UserProfile,
    VerificationDocument,
)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "employer_type", "company_name", "document_label", "verification_status", "account_status", "created_at")
    list_filter = ("role", "employer_type", "verification_status", "account_status")
    search_fields = ("user__username", "user__email", "company_name", "phone")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "sort_order")
    list_filter = ("is_active",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Gig)
class GigAdmin(admin.ModelAdmin):
    list_display = ("title", "employer", "category", "gig_type", "status", "pay_amount", "is_flagged", "created_at")
    list_filter = ("status", "gig_type", "work_mode", "is_flagged", "category")
    search_fields = ("title", "employer__username", "location")


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("target_label", "target_type", "reporter_name", "status", "created_at")
    list_filter = ("target_type", "status")
    search_fields = ("target_label", "reporter_name", "reason")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("reference_id", "tx_type", "gross_amount", "commission_amount", "net_amount", "currency", "status", "created_at")
    list_filter = ("tx_type", "status", "currency")
    search_fields = ("reference_id", "note")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("actor_name", "action", "target_type", "target_label", "created_at")
    list_filter = ("target_type", "action")
    search_fields = ("actor_name", "action", "target_label", "reason")
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("reviewer_name", "target_label", "rating", "status", "created_at")
    list_filter = ("status", "rating")
    search_fields = ("reviewer_name", "target_label", "comment")


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "audience", "priority", "is_active", "created_at")
    list_filter = ("audience", "priority", "is_active")
    search_fields = ("title", "message")


@admin.register(AIMonitorEvent)
class AIMonitorEventAdmin(admin.ModelAdmin):
    list_display = ("component", "model_version", "status", "is_flagged", "latency_ms", "created_at")
    list_filter = ("component", "status", "is_flagged")


@admin.register(SecurityEvent)
class SecurityEventAdmin(admin.ModelAdmin):
    list_display = ("event_type", "severity", "actor_label", "ip_address", "created_at")
    list_filter = ("event_type", "severity")
    readonly_fields = [f.name for f in SecurityEvent._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ("user", "gig", "created_at")
    search_fields = ("user__username", "gig__title")


@admin.register(VerificationDocument)
class VerificationDocumentAdmin(admin.ModelAdmin):
    list_display = ("original_name", "profile", "file_size", "content_type", "uploaded_at")
    search_fields = ("original_name", "profile__user__username", "profile__company_name")
    readonly_fields = ("uploaded_at",)
