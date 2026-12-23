from django.urls import path
from . import views

urlpatterns = [
    path("session/", views.session, name="admin-session"),
    path("overview/", views.overview, name="admin-overview"),
    path("users/", views.users_list, name="admin-users"),
    path("users/<int:profile_id>/action/", views.user_action, name="admin-user-action"),
    path("documents/<int:doc_id>/view/", views.view_verification_document, name="admin-document-view"),
    path("categories/", views.categories_view, name="admin-categories"),
    path("categories/<int:category_id>/", views.category_update, name="admin-category-update"),
    path("gigs/", views.gigs_view, name="admin-gigs"),
    path("gigs/<int:gig_id>/moderate/", views.gig_moderate, name="admin-gig-moderate"),
    path("reports/", views.reports_list, name="admin-reports"),
    path("reports/<int:report_id>/resolve/", views.report_resolve, name="admin-report-resolve"),
    path("reviews/", views.reviews_list, name="admin-reviews"),
    path("reviews/<int:review_id>/moderate/", views.review_moderate, name="admin-review-moderate"),
    path("announcements/", views.announcements_view, name="admin-announcements"),
    path("announcements/<int:announcement_id>/", views.announcement_toggle, name="admin-announcement-toggle"),
    path("activities/", views.platform_activities, name="admin-activities"),
    path("ai-system/", views.ai_system_view, name="admin-ai-system"),
    path("ai-system/<int:event_id>/action/", views.ai_event_action, name="admin-ai-action"),
    path("security/", views.security_view, name="admin-security"),
    path("transactions/", views.transactions_list, name="admin-transactions"),
    path("audit/", views.audit_list, name="admin-audit"),
]
