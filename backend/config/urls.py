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
    company_dashboard_status,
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
    path("api/", api_status, name="api-status"),
    path("django-admin/", admin.site.urls),
    path("api/auth/csrf/", auth_csrf, name="auth-csrf"),
    path("api/auth/login/", auth_login, name="auth-login"),
    path("api/auth/register/", auth_register, name="auth-register"),
    path("api/company/dashboard-status/", company_dashboard_status, name="company-dashboard-status"),
    path("api/public/gigs/", public_gigs, name="public-gigs"),
    path("api/public/announcements/", public_announcements, name="public-announcements"),
    path("api/admin/", include("dashboard.urls")),
    path("<slug:page_name>.html", lambda req, page_name: web_page(req, f"{page_name}.html")),
    path("css/<path:asset_name>", lambda req, asset_name: web_asset(req, f"css/{asset_name}")),
    path("js/<path:asset_name>", lambda req, asset_name: web_asset(req, f"js/{asset_name}")),
]
