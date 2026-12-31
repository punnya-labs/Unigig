import mimetypes
from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, Http404, JsonResponse
from django.urls import include, path

from dashboard.views import (
    admin_login_page,
    admin_logout_action,
    admin_panel_page,
    auth_csrf,
    auth_login,
    auth_register,
    company_dashboard_page,
    company_dashboard_data,
    company_dashboard_status,
    company_documents,
    company_generate_checkin_code,
    company_application_action,
    company_application_resume,
    company_attendance,
    company_job_detail,
    company_job_invite,
    company_job_matches,
    company_jobs,
    company_profile,
    company_report_student,
    job_seeker_checkin,
    job_seeker_applications,
    job_seeker_avatar,
    job_seeker_change_password,
    job_seeker_dashboard_page,
    job_seeker_document_view,
    job_seeker_documents,
    job_seeker_interview_response,
    job_seeker_invitations,
    job_seeker_invitation_action,
    job_seeker_notifications,
    job_seeker_offer_response,
    job_seeker_profile,
    job_seeker_report,
    job_seeker_resume_suggestions,
    job_seeker_resume_view,
    job_seeker_review_company,
    job_seeker_saved_jobs,
    job_seeker_work_passport,
    public_apply_to_gig,
    public_categories,
    public_announcements,
    public_gigs,
)

ALLOWED_WEB_EXTENSIONS = {".html", ".css", ".js", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".ico"}


def api_status(_request):
    db_engine = settings.DATABASES["default"]["ENGINE"].rsplit(".", 1)[-1]
    return JsonResponse({
        "service": "UniGig Backend API",
        "status": "ok",
        "database_engine": db_engine,
        "endpoints": {
            "landing_page": "/",
            "login_page": "/login.html",
            "signup_page": "/signup.html",
            "admin_login": "/admin-login/",
            "admin_panel": "/admin-panel/",
            "django_admin": "/django-admin/",
            "admin_session": "/api/admin/session/",
            "admin_overview": "/api/admin/overview/",
        },
        "frontend_dev_url": "http://localhost:5173/",
    })


def _serve_web_file(relative_path: str):
    web_root: Path = settings.WEB_DIR.resolve()
    target = (web_root / relative_path).resolve()

    if web_root not in target.parents or not target.is_file():
        raise Http404("Page not found")
    if target.suffix.lower() not in ALLOWED_WEB_EXTENSIONS:
        raise Http404("File type not allowed")

    content_type, _ = mimetypes.guess_type(str(target))
    return FileResponse(target.open("rb"), content_type=content_type or "application/octet-stream")


def landing_page(_request):
    return _serve_web_file("index.html")


def web_page(_request, page_name: str):
    return _serve_web_file(page_name)


def web_asset(_request, asset_path: str):
    return _serve_web_file(asset_path)


urlpatterns = [
    path("", landing_page, name="landing-page"),
    path("admin-login/", admin_login_page, name="admin-login"),
    path("admin-panel/", admin_panel_page, name="admin-panel"),
    path("admin-logout/", admin_logout_action, name="admin-logout"),
    path("company-dashboard/", company_dashboard_page, name="company-dashboard"),
    path("job-seeker-dashboard/", job_seeker_dashboard_page, name="job-seeker-dashboard"),
    path("api/", api_status, name="api-status"),
    path("django-admin/", admin.site.urls),
    path("api/auth/csrf/", auth_csrf, name="auth-csrf"),
    path("api/auth/login/", auth_login, name="auth-login"),
    path("api/auth/register/", auth_register, name="auth-register"),
    path("api/company/dashboard-status/", company_dashboard_status, name="company-dashboard-status"),
    path("api/company/dashboard/", company_dashboard_data, name="company-dashboard-data"),
    path("api/company/profile/", company_profile, name="company-profile"),
    path("api/company/documents/", company_documents, name="company-documents"),
    path("api/company/documents/<int:document_id>/", company_documents, name="company-document-detail"),
    path("api/company/jobs/", company_jobs, name="company-jobs"),
    path("api/company/jobs/<int:gig_id>/", company_job_detail, name="company-job-detail"),
    path("api/company/jobs/<int:gig_id>/matches/", company_job_matches, name="company-job-matches"),
    path("api/company/jobs/<int:gig_id>/invite/", company_job_invite, name="company-job-invite"),
    path("api/company/applications/<int:application_id>/action/", company_application_action, name="company-application-action"),
    path("api/company/applications/<int:application_id>/resume/", company_application_resume, name="company-application-resume"),
    path("api/company/applications/<int:application_id>/check-in-code/", company_generate_checkin_code, name="company-check-in-code"),
    path("api/applications/<int:application_id>/check-in/", job_seeker_checkin, name="job-seeker-check-in"),
    path("api/company/attendance/", company_attendance, name="company-attendance"),
    path("api/company/reports/", company_report_student, name="company-report-student"),
    path("api/job-seeker/profile/", job_seeker_profile, name="job-seeker-profile"),
    path("api/job-seeker/avatar/", job_seeker_avatar, name="job-seeker-avatar"),
    path("api/job-seeker/resume/view/", job_seeker_resume_view, name="job-seeker-resume-view"),
    path("api/job-seeker/documents/", job_seeker_documents, name="job-seeker-documents"),
    path("api/job-seeker/documents/<int:document_id>/", job_seeker_documents, name="job-seeker-document-detail"),
    path("api/job-seeker/documents/<int:document_id>/view/", job_seeker_document_view, name="job-seeker-document-view"),
    path("api/job-seeker/saved-jobs/", job_seeker_saved_jobs, name="job-seeker-saved-jobs"),
    path("api/job-seeker/saved-jobs/<int:gig_id>/", job_seeker_saved_jobs, name="job-seeker-saved-job-detail"),
    path("api/job-seeker/notifications/", job_seeker_notifications, name="job-seeker-notifications"),
    path("api/job-seeker/settings/password/", job_seeker_change_password, name="job-seeker-change-password"),
    path("api/job-seeker/resume-suggestions/", job_seeker_resume_suggestions, name="job-seeker-resume-suggestions"),
    path("api/job-seeker/work-passport/", job_seeker_work_passport, name="job-seeker-work-passport"),
    path("api/job-seeker/reports/", job_seeker_report, name="job-seeker-report"),
    path("api/applications/", job_seeker_applications, name="job-seeker-applications"),
    path("api/applications/<int:application_id>/interview-response/", job_seeker_interview_response, name="job-seeker-interview-response"),
    path("api/applications/<int:application_id>/review/", job_seeker_review_company, name="job-seeker-review-company"),
    path("api/applications/<int:application_id>/offer-response/", job_seeker_offer_response, name="job-seeker-offer-response"),
    path("api/invitations/", job_seeker_invitations, name="job-seeker-invitations"),
    path("api/invitations/<int:invitation_id>/action/", job_seeker_invitation_action, name="job-seeker-invitation-action"),
    path("api/public/gigs/<int:gig_id>/apply/", public_apply_to_gig, name="public-apply-to-gig"),
    path("api/public/gigs/", public_gigs, name="public-gigs"),
    path("api/public/categories/", public_categories, name="public-categories"),
    path("api/public/announcements/", public_announcements, name="public-announcements"),
    path("api/admin/", include("dashboard.urls")),
    path("<slug:page_name>.html", lambda req, page_name: web_page(req, f"{page_name}.html")),
    path("css/<path:asset_name>", lambda req, asset_name: web_asset(req, f"css/{asset_name}")),
    path("js/<path:asset_name>", lambda req, asset_name: web_asset(req, f"js/{asset_name}")),
]
