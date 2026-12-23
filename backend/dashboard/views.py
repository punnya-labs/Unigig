import mimetypes
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db.models import Count, Q, Sum
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from .models import (
    AIMonitorEvent,
    Announcement,
    AuditLog,
    Category,
    Gig,
    Report,
    Review,
    SecurityEvent,
    Transaction,
    UserProfile,
    VerificationDocument,
)

ALLOWED_DOC_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
MAX_DOC_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_COMPANY_DOCS = 5

User = get_user_model()


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def _log_action(actor, action, target_type, target_id, target_label, reason="", before=None, after=None):
    AuditLog.objects.create(
        actor=actor if actor and actor.is_authenticated else None,
        actor_name=actor.username if actor and actor.is_authenticated else "system",
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        target_label=target_label,
        reason=reason,
        before_state=before or {},
        after_state=after or {},
    )


def _log_security(event_type, severity, actor_label, detail, request=None):
    SecurityEvent.objects.create(
        event_type=event_type,
        severity=severity,
        actor_label=actor_label,
        ip_address=_client_ip(request) if request else "",
        detail=detail,
    )


def _format_money(amount):
    return f"{Decimal(amount or 0):.2f}"


def _unique_username(base: str) -> str:
    cleaned = slugify(base).replace("-", "_")[:24] or "user"
    candidate = cleaned
    n = 1
    while User.objects.filter(username__iexact=candidate).exists():
        n += 1
        candidate = f"{cleaned}_{n}"
    return candidate


# ==================== PUBLIC AUTH APIs (/login.html & /signup.html) ====================

@api_view(["GET"])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def auth_csrf(_request):
    return Response({"ok": True})


@api_view(["POST"])
@permission_classes([AllowAny])
def auth_register(request):
    account_type = (request.data.get("account_type") or "").strip().lower()
    if account_type in {"job seeker", "job_seeker", "student"}:
        role = "job_seeker"
        employer_type = ""
    elif account_type in {"company", "employer"}:
        role = "employer"
        employer_type = "company"
    else:
        return Response(
            {"detail": "Invalid account type. Public registration is only allowed for Job Seeker or Company."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    email = (request.data.get("email") or "").strip().lower()
    phone = (request.data.get("phone") or "").strip()
    password = request.data.get("password") or ""
    confirm_password = request.data.get("confirm_password") or ""

    if not email or "@" not in email:
        return Response({"detail": "A valid email address is required."}, status=status.HTTP_400_BAD_REQUEST)
    if User.objects.filter(email__iexact=email).exists():
        return Response({"detail": "An account with this email address already exists."}, status=status.HTTP_400_BAD_REQUEST)
    if not phone or len("".join(c for c in phone if c.isdigit())) < 7:
        return Response({"detail": "A valid phone number is required."}, status=status.HTTP_400_BAD_REQUEST)
    if len(password) < 6:
        return Response({"detail": "Password must be at least 6 characters."}, status=status.HTTP_400_BAD_REQUEST)
    if password != confirm_password:
        return Response({"detail": "Passwords do not match."}, status=status.HTTP_400_BAD_REQUEST)

    if role == "job_seeker":
        full_name = (request.data.get("full_name") or "").strip()
        if not full_name:
            return Response({"detail": "Full name is required."}, status=status.HTTP_400_BAD_REQUEST)
        parts = full_name.split(" ", 1)
        first_name = parts[0][:30]
        last_name = parts[1][:150] if len(parts) > 1 else ""
        company_name = ""
        company_address = ""
        doc_label = "Student / ID Verification"
        doc_ref = "Pending upload"
        username_seed = email.split("@")[0]
    else:
        company_name = (request.data.get("company_name") or "").strip()
        company_address = (request.data.get("company_address") or "").strip()
        if not company_name or not company_address:
            return Response({"detail": "Company name and address are required."}, status=status.HTTP_400_BAD_REQUEST)
        first_name = company_name[:30]
        last_name = ""
        uploaded_docs = request.FILES.getlist("documents")
        if len(uploaded_docs) > MAX_COMPANY_DOCS:
            return Response(
                {"detail": f"You can upload up to {MAX_COMPANY_DOCS} documents."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        for f in uploaded_docs:
            ext = Path(f.name).suffix.lower()
            if ext not in ALLOWED_DOC_EXTENSIONS:
                return Response(
                    {"detail": f"Unsupported file type for '{f.name}'. Allowed: PDF, JPG, JPEG, PNG."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if f.size > MAX_DOC_SIZE_BYTES:
                return Response(
                    {"detail": f"File '{f.name}' exceeds the 5 MB limit."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        doc_label = "Company Verification Documents"
        doc_ref = f"{len(uploaded_docs)} file(s) uploaded" if uploaded_docs else "No documents uploaded yet"
        username_seed = company_name

    username = _unique_username(username_seed)
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        is_staff=False,
        is_superuser=False,
    )
    profile = UserProfile.objects.create(
        user=user,
        role=role,
        phone=phone,
        employer_type=employer_type,
        company_name=company_name,
        company_address=company_address,
        document_label=doc_label,
        document_ref=doc_ref,
        verification_status="pending",
        account_status="active",
    )
    if role == "employer":
        for f in uploaded_docs:
            ctype, _ = mimetypes.guess_type(f.name)
            VerificationDocument.objects.create(
                profile=profile,
                original_name=Path(f.name).name[:255],
                file=f,
                content_type=f.content_type or ctype or "application/octet-stream",
                file_size=f.size,
            )
    _log_security(
        "signup",
        "low",
        email,
        f"New {role} account registered ({company_name or full_name}). Queued for verification.",
        request=request,
    )
    return Response(
        {
            "created": True,
            "username": user.username,
            "email": user.email,
            "role": role,
            "documents_uploaded": len(uploaded_docs) if role == "employer" else 0,
            "verification_status": "pending",
            "message": "Account created successfully and queued for admin verification. You can now log in.",
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def auth_login(request):
    identifier = (request.data.get("identifier") or request.data.get("email") or request.data.get("username") or "").strip()
    password = request.data.get("password") or ""

    if not identifier or not password:
        return Response(
            {"detail": "Username/email and password are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    username = identifier
    if "@" in identifier:
        matched_user = User.objects.filter(email__iexact=identifier).first()
        if matched_user:
            username = matched_user.username

    user = authenticate(request, username=username, password=password)
    if user is None:
        _log_security(
            "failed_login",
            "medium",
            identifier,
            "Failed login attempt (invalid credentials).",
            request=request,
        )
        return Response(
            {"detail": "Invalid email/username or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    if not user.is_active:
        _log_security(
            "failed_login",
            "high",
            user.username,
            "Blocked login attempt from suspended/inactive account.",
            request=request,
        )
        return Response(
            {"detail": "This account is currently suspended. Please contact support."},
            status=status.HTTP_403_FORBIDDEN,
        )

    login(request, user)
    if user.is_staff:
        _log_action(user, "signed in to admin console via /login.html", "session", user.pk, user.username)
        _log_security("admin_login", "low", user.username, "Administrator signed in successfully.", request=request)
        return Response({
            "authenticated": True,
            "username": user.username,
            "role": "admin",
            "redirect": "/admin-panel/",
        })

    profile = getattr(user, "profile", None)
    role = profile.role if profile else "job_seeker"
    return Response({
        "authenticated": True,
        "username": user.username,
        "role": role,
        "verification_status": profile.verification_status if profile else "unverified",
        "redirect": "/company-dashboard/" if role == "employer" else "/",
    })


# ==================== PUBLIC MARKETPLACE APIs (LANDING PAGE) ====================

@api_view(["GET"])
@permission_classes([AllowAny])
def public_gigs(_request):
    qs = Gig.objects.select_related("employer", "employer__profile", "category").filter(
        status="open",
        employer__profile__role="employer",
        employer__profile__verification_status="approved",
    )
    results = []
    for g in qs:
        employer_name = getattr(getattr(g.employer, "profile", None), "company_name", "") or g.employer.username
        results.append({
            "id": f"db-{g.pk}",
            "title": g.title,
            "company": employer_name,
            "location": g.location,
            "category": g.category.name,
            "gig_type": g.gig_type,
            "type": f"{g.get_gig_type_display()} • {g.get_work_mode_display()}",
            "salary": f"₹{_format_money(g.pay_amount)} {g.pay_basis}",
            "timing": g.timing or "Flexible schedule",
            "description": g.description or "Verified listing posted on UNIGIG.",
        })
    return Response({"results": results})


@api_view(["GET"])
@permission_classes([AllowAny])
def public_announcements(_request):
    qs = Announcement.objects.filter(is_active=True)[:3]
    return Response({
        "results": [
            {
                "id": a.pk,
                "title": a.title,
                "message": a.message,
                "priority": a.priority,
                "audience": a.get_audience_display(),
            }
            for a in qs
        ]
    })


# ==================== ADMIN WEB PAGES (SESSION AUTH) ====================

def admin_login_page(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("admin-panel")
    return redirect("/login.html")


@ensure_csrf_cookie
def admin_panel_page(request):
    if not (request.user.is_authenticated and request.user.is_staff):
        return redirect("/login.html")
    return render(request, "dashboard/admin_panel.html", {"admin_user": request.user})


@ensure_csrf_cookie
def company_dashboard_page(request):
    if not request.user.is_authenticated:
        return redirect("/login.html?next=/company-dashboard/")
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "employer":
        return redirect("/")
    return render(request, "dashboard/company_dashboard.html", {"company_profile": profile})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def company_dashboard_status(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "employer":
        return Response({"detail": "A company account is required."}, status=status.HTTP_403_FORBIDDEN)
    return Response({
        "company_name": profile.company_name or request.user.username,
        "verification_status": profile.verification_status,
        "verification_note": profile.verification_note,
        "is_public": profile.verification_status == "approved",
    })


@require_POST
def admin_logout_action(request):
    if request.user.is_authenticated:
        _log_action(request.user, "signed out of admin console", "session", request.user.pk, request.user.username)
        _log_security("logout", "low", request.user.username, "Administrator signed out.", request=request)
    logout(request)
    return redirect("/login.html")


# ==================== ADMIN REST APIs (IS_ADMIN_USER) ====================

@api_view(["GET"])
@permission_classes([IsAdminUser])
def session(request):
    return Response({
        "authenticated": True,
        "username": request.user.username,
        "email": request.user.email,
        "role": "admin",
        "is_superuser": request.user.is_superuser,
    })


@api_view(["GET"])
@permission_classes([IsAdminUser])
def overview(_request):
    since = timezone.now() - timedelta(days=30)

    total_users = User.objects.filter(is_staff=False).count()
    total_employers = UserProfile.objects.filter(role="employer").count()
    open_gigs = Gig.objects.filter(status="open").count()
    total_tx = Transaction.objects.count()

    pending_verifications = UserProfile.objects.filter(verification_status="pending").exclude(role="admin").count()
    flagged_gigs = Gig.objects.filter(Q(is_flagged=True) | Q(status="pending_review")).count()
    open_reports = Report.objects.filter(status__in=["open", "investigating"]).count()
    flagged_reviews = Review.objects.filter(status="flagged").count()
    active_announcements = Announcement.objects.filter(is_active=True).count()
    ai_alerts = AIMonitorEvent.objects.filter(Q(is_flagged=True) | Q(status="degraded")).count()
    high_security = SecurityEvent.objects.filter(severity__in=["medium", "high"], created_at__gte=since).count()

    audit_qs = AuditLog.objects.all()[:8]
    audit = [
        {
            "id": e.pk,
            "actor": e.actor_name,
            "action": e.action,
            "target_type": e.target_type,
            "target": e.target_label,
            "reason": e.reason,
            "time": timezone.localtime(e.created_at).strftime("%d %b, %I:%M %p"),
        }
        for e in audit_qs
    ]

    return Response({
        "totals": [
            {"label": "Total users", "value": total_users, "change": "Live", "icon": "users"},
            {"label": "Employers", "value": total_employers, "change": "Live", "icon": "building"},
            {"label": "Open gigs", "value": open_gigs, "change": "Live", "icon": "gigs"},
            {"label": "Transactions", "value": total_tx, "change": "Ledger", "icon": "wallet"},
        ],
        "activity": [
            {"label": "Pending verifications", "value": pending_verifications, "change": "Queue"},
            {"label": "Flagged / review gigs", "value": flagged_gigs, "change": "Moderation"},
            {"label": "Active announcements", "value": active_announcements, "change": "Published"},
            {"label": "Security alerts (30d)", "value": high_security, "change": "Monitor"},
        ],
        "pending": [
            {"key": "verify", "title": "Verify User Accounts", "description": "Students & companies awaiting document check", "count": pending_verifications},
            {"key": "gigs", "title": "Manage Job Postings", "description": "Fake/suspicious or pending listings", "count": flagged_gigs},
            {"key": "reports", "title": "Reports & Complaints", "description": "Open user complaints awaiting resolution", "count": open_reports},
            {"key": "reviews", "title": "Feedback & Reviews", "description": "Flagged reviews requiring moderation", "count": flagged_reviews},
            {"key": "ai", "title": "AI System Alerts", "description": "Flagged or degraded AI monitor events", "count": ai_alerts},
            {"key": "security", "title": "Platform Security", "description": "Medium/high severity events (30 days)", "count": high_security},
        ],
        "audit": audit,
    })


@api_view(["GET"])
@permission_classes([IsAdminUser])
def users_list(request):
    q = request.GET.get("q", "").strip()
    role = request.GET.get("role", "").strip()
    verification = request.GET.get("verification", "").strip()
    account_status = request.GET.get("status", "").strip()

    profiles = UserProfile.objects.select_related("user").prefetch_related("documents").all().order_by("-created_at")
    if role:
        profiles = profiles.filter(role=role)
    if verification:
        profiles = profiles.filter(verification_status=verification)
    if account_status:
        profiles = profiles.filter(account_status=account_status)
    if q:
        profiles = profiles.filter(
            Q(user__username__icontains=q)
            | Q(user__email__icontains=q)
            | Q(user__first_name__icontains=q)
            | Q(user__last_name__icontains=q)
            | Q(company_name__icontains=q)
            | Q(phone__icontains=q)
        )

    items = []
    for p in profiles:
        full_name = f"{p.user.first_name} {p.user.last_name}".strip() or p.user.username
        items.append({
            "id": p.pk,
            "user_id": p.user_id,
            "username": p.user.username,
            "name": full_name,
            "email": p.user.email,
            "phone": p.phone,
            "role": p.role,
            "role_label": p.get_role_display(),
            "employer_type": p.get_employer_type_display() if p.employer_type else "—",
            "company_name": p.company_name,
            "company_address": p.company_address,
            "document_label": p.document_label or "No document label",
            "document_ref": p.document_ref or "Not uploaded",
            "documents": [
                {
                    "id": doc.pk,
                    "name": doc.original_name,
                    "size": doc.file_size,
                    "content_type": doc.content_type,
                    "view_url": f"/api/admin/documents/{doc.pk}/view/",
                }
                for doc in p.documents.all()
            ],
            "verification_status": p.verification_status,
            "verification_note": p.verification_note,
            "account_status": p.account_status,
            "created_at": timezone.localtime(p.created_at).strftime("%d %b %Y"),
        })
    return Response({"results": items, "count": len(items)})


@api_view(["GET"])
@permission_classes([IsAdminUser])
def view_verification_document(request, doc_id):
    try:
        doc = VerificationDocument.objects.select_related("profile", "profile__user").get(pk=doc_id)
    except VerificationDocument.DoesNotExist:
        raise Http404("Document not found")

    private_root = Path(settings.PRIVATE_MEDIA_ROOT).resolve()
    file_path = Path(doc.file.path).resolve()
    if private_root not in file_path.parents or not file_path.is_file():
        raise Http404("Document file unavailable")

    _log_action(
        request.user,
        "viewed verification document",
        "document",
        doc.pk,
        f"{doc.original_name} ({doc.profile.company_name or doc.profile.user.username})",
    )

    ctype = doc.content_type or mimetypes.guess_type(doc.original_name)[0] or "application/octet-stream"
    safe_name = Path(doc.original_name).name.replace('"', "")
    response = FileResponse(file_path.open("rb"), content_type=ctype)
    response["Content-Disposition"] = f'inline; filename="{safe_name}"'
    response["X-Content-Type-Options"] = "nosniff"
    return response


@api_view(["POST"])
@permission_classes([IsAdminUser])
def user_action(request, profile_id):
    try:
        profile = UserProfile.objects.select_related("user").get(pk=profile_id)
    except UserProfile.DoesNotExist:
        return Response({"detail": "User profile not found."}, status=status.HTTP_404_NOT_FOUND)

    action = (request.data.get("action") or "").strip()
    reason = (request.data.get("reason") or "").strip()

    if action in {"reject", "suspend"} and not reason:
        return Response(
            {"detail": f"A reason is required to {action} an account."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    before = {
        "verification_status": profile.verification_status,
        "account_status": profile.account_status,
        "is_active": profile.user.is_active,
    }

    if action == "approve":
        profile.verification_status = "approved"
        profile.verification_note = reason or "Approved by administrator."
        label = "approved verification for"
    elif action == "reject":
        profile.verification_status = "rejected"
        profile.verification_note = reason
        label = "rejected verification for"
    elif action == "suspend":
        if profile.user.is_superuser:
            return Response({"detail": "Superuser accounts cannot be suspended here."}, status=status.HTTP_400_BAD_REQUEST)
        profile.account_status = "suspended"
        profile.verification_note = reason
        profile.user.is_active = False
        profile.user.save(update_fields=["is_active"])
        label = "suspended/blocked account"
        _log_security("account_suspended", "high", profile.user.username, f"Suspended by {request.user.username}: {reason}", request=request)
    elif action == "reactivate":
        profile.account_status = "active"
        profile.user.is_active = True
        profile.user.save(update_fields=["is_active"])
        label = "reactivated account"
    else:
        return Response({"detail": "Unsupported action."}, status=status.HTTP_400_BAD_REQUEST)

    profile.save()
    after = {
        "verification_status": profile.verification_status,
        "account_status": profile.account_status,
        "is_active": profile.user.is_active,
    }
    _log_action(
        request.user,
        label,
        "user",
        profile.pk,
        profile.company_name or profile.user.username,
        reason=reason,
        before=before,
        after=after,
    )
    return Response({"detail": "Action applied.", "state": after})


@api_view(["GET", "POST"])
@permission_classes([IsAdminUser])
def categories_view(request):
    if request.method == "GET":
        qs = Category.objects.annotate(gig_count=Count("gigs")).order_by("sort_order", "name")
        return Response({
            "results": [
                {
                    "id": c.pk,
                    "name": c.name,
                    "slug": c.slug,
                    "description": c.description,
                    "is_active": c.is_active,
                    "sort_order": c.sort_order,
                    "gig_count": c.gig_count,
                }
                for c in qs
            ]
        })

    name = (request.data.get("name") or "").strip()
    description = (request.data.get("description") or "").strip()
    if not name:
        return Response({"detail": "Category name is required."}, status=status.HTTP_400_BAD_REQUEST)
    if Category.objects.filter(name__iexact=name).exists():
        return Response({"detail": "Category already exists."}, status=status.HTTP_400_BAD_REQUEST)

    base_slug = slugify(name) or "category"
    slug = base_slug
    counter = 1
    while Category.objects.filter(slug=slug).exists():
        counter += 1
        slug = f"{base_slug}-{counter}"

    cat = Category.objects.create(
        name=name,
        slug=slug,
        description=description,
        sort_order=Category.objects.count() + 1,
    )
    _log_action(request.user, "created category", "category", cat.pk, cat.name, after={"is_active": True})
    return Response({"id": cat.pk, "name": cat.name, "slug": cat.slug, "is_active": cat.is_active}, status=status.HTTP_201_CREATED)


@api_view(["PATCH"])
@permission_classes([IsAdminUser])
def category_update(request, category_id):
    try:
        cat = Category.objects.get(pk=category_id)
    except Category.DoesNotExist:
        return Response({"detail": "Category not found."}, status=status.HTTP_404_NOT_FOUND)

    before = {"name": cat.name, "is_active": cat.is_active}
    if "is_active" in request.data:
        cat.is_active = bool(request.data["is_active"])
    cat.save()
    after = {"name": cat.name, "is_active": cat.is_active}
    _log_action(request.user, "updated category", "category", cat.pk, cat.name, before=before, after=after)
    return Response({"detail": "Category updated.", "state": after})


@api_view(["GET", "POST"])
@permission_classes([IsAdminUser])
def gigs_view(request):
    if request.method == "GET":
        q = request.GET.get("q", "").strip()
        gig_status = request.GET.get("status", "").strip()
        gig_type = request.GET.get("gig_type", "").strip()

        qs = Gig.objects.select_related("employer", "category").annotate(report_count=Count("reports"))
        if gig_status:
            qs = qs.filter(status=gig_status)
        if gig_type:
            qs = qs.filter(gig_type=gig_type)
        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(location__icontains=q)
                | Q(employer__username__icontains=q)
                | Q(category__name__icontains=q)
            )

        items = [
            {
                "id": g.pk,
                "title": g.title,
                "employer": getattr(getattr(g.employer, "profile", None), "company_name", "") or g.employer.username,
                "category": g.category.name,
                "gig_type_label": g.get_gig_type_display(),
                "location": g.location,
                "pay_amount": _format_money(g.pay_amount),
                "pay_basis": g.pay_basis,
                "status": g.status,
                "status_label": g.get_status_display(),
                "is_flagged": g.is_flagged,
                "moderation_reason": g.moderation_reason,
                "report_count": g.report_count,
                "created_at": timezone.localtime(g.created_at).strftime("%d %b %Y"),
            }
            for g in qs
        ]
        return Response({"results": items, "count": len(items)})

    title = (request.data.get("title") or "").strip()
    location = (request.data.get("location") or "").strip()
    category_id = request.data.get("category_id")
    pay_raw = request.data.get("pay_amount")
    if not title or not location or not category_id or pay_raw in (None, ""):
        return Response({"detail": "Title, category, location, and pay amount are required."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        category = Category.objects.get(pk=category_id)
    except Category.DoesNotExist:
        return Response({"detail": "Invalid category."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        pay_amount = Decimal(str(pay_raw))
        if pay_amount <= 0:
            raise InvalidOperation
    except InvalidOperation:
        return Response({"detail": "Pay amount must be a positive number."}, status=status.HTTP_400_BAD_REQUEST)

    gig_type = request.data.get("gig_type") if request.data.get("gig_type") in dict(Gig.GIG_TYPE_CHOICES) else "part_time"
    work_mode = request.data.get("work_mode") if request.data.get("work_mode") in dict(Gig.WORK_MODE_CHOICES) else "on_site"

    gig = Gig.objects.create(
        title=title,
        employer=request.user,
        category=category,
        gig_type=gig_type,
        work_mode=work_mode,
        location=location,
        timing=(request.data.get("timing") or "").strip(),
        pay_amount=pay_amount,
        pay_basis=(request.data.get("pay_basis") or "per shift").strip(),
        description=(request.data.get("description") or "").strip(),
        status="open",
    )
    _log_action(request.user, "created gig", "gig", gig.pk, gig.title, after={"status": gig.status})
    return Response({"id": gig.pk, "title": gig.title, "status": gig.status}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAdminUser])
def gig_moderate(request, gig_id):
    try:
        gig = Gig.objects.get(pk=gig_id)
    except Gig.DoesNotExist:
        return Response({"detail": "Gig not found."}, status=status.HTTP_404_NOT_FOUND)

    action = (request.data.get("action") or "").strip()
    reason = (request.data.get("reason") or "").strip()
    allowed_actions = {
        "approve": ("open", False, "approved gig"),
        "open": ("open", False, "reopened gig"),
        "pause": ("paused", False, "paused gig"),
        "close": ("closed", False, "closed gig"),
        "remove": ("removed", False, "rejected/removed suspicious gig"),
        "flag": (gig.status, True, "flagged gig as suspicious"),
    }
    if action not in allowed_actions:
        return Response({"detail": "Unsupported moderation action."}, status=status.HTTP_400_BAD_REQUEST)
    if action in {"pause", "close", "remove", "flag"} and not reason:
        return Response({"detail": f"A reason is required to {action} a gig."}, status=status.HTTP_400_BAD_REQUEST)

    new_status, new_flagged, label = allowed_actions[action]
    before = {"status": gig.status, "is_flagged": gig.is_flagged}
    gig.status = new_status
    gig.is_flagged = new_flagged
    if reason:
        gig.moderation_reason = reason
    gig.save()
    after = {"status": gig.status, "is_flagged": gig.is_flagged}

    if action in {"flag", "remove"}:
        _log_security("suspicious_gig", "medium", request.user.username, f"{label}: {gig.title} — {reason}", request=request)

    _log_action(request.user, label, "gig", gig.pk, gig.title, reason=reason, before=before, after=after)
    return Response({"detail": "Moderation updated.", "state": after})


@api_view(["GET"])
@permission_classes([IsAdminUser])
def reports_list(request):
    status_filter = request.GET.get("status", "").strip()
    qs = Report.objects.all()
    if status_filter:
        qs = qs.filter(status=status_filter)
    return Response({
        "results": [
            {
                "id": r.pk,
                "reporter_name": r.reporter_name,
                "target_type": r.get_target_type_display(),
                "target_label": r.target_label,
                "reason": r.reason,
                "status": r.status,
                "status_label": r.get_status_display(),
                "resolution_note": r.resolution_note,
                "created_at": timezone.localtime(r.created_at).strftime("%d %b %Y"),
            }
            for r in qs
        ]
    })


@api_view(["POST"])
@permission_classes([IsAdminUser])
def report_resolve(request, report_id):
    try:
        report = Report.objects.get(pk=report_id)
    except Report.DoesNotExist:
        return Response({"detail": "Report not found."}, status=status.HTTP_404_NOT_FOUND)

    action = (request.data.get("action") or "").strip()
    note = (request.data.get("reason") or "").strip()
    if action not in {"investigating", "resolved", "dismissed"}:
        return Response({"detail": "Unsupported report status."}, status=status.HTTP_400_BAD_REQUEST)
    if action in {"resolved", "dismissed"} and not note:
        return Response({"detail": "A resolution note is required."}, status=status.HTTP_400_BAD_REQUEST)

    before = {"status": report.status}
    report.status = action
    report.resolution_note = note
    if action in {"resolved", "dismissed"}:
        report.resolved_at = timezone.now()
    report.save()
    _log_action(request.user, f"marked report as {action}", "report", report.pk, report.target_label, reason=note, before=before, after={"status": action})
    return Response({"detail": "Report updated.", "status": report.status})


# 6. Manage Feedback & Reviews
@api_view(["GET"])
@permission_classes([IsAdminUser])
def reviews_list(request):
    status_filter = request.GET.get("status", "").strip()
    qs = Review.objects.all()
    if status_filter:
        qs = qs.filter(status=status_filter)
    return Response({
        "results": [
            {
                "id": r.pk,
                "reviewer_name": r.reviewer_name,
                "target_label": r.target_label,
                "rating": r.rating,
                "comment": r.comment,
                "status": r.status,
                "status_label": r.get_status_display(),
                "moderation_note": r.moderation_note,
                "created_at": timezone.localtime(r.created_at).strftime("%d %b %Y"),
            }
            for r in qs
        ]
    })


@api_view(["POST"])
@permission_classes([IsAdminUser])
def review_moderate(request, review_id):
    try:
        review = Review.objects.get(pk=review_id)
    except Review.DoesNotExist:
        return Response({"detail": "Review not found."}, status=status.HTTP_404_NOT_FOUND)

    action = (request.data.get("action") or "").strip()
    note = (request.data.get("reason") or "").strip()
    if action not in {"visible", "flagged", "hidden", "removed"}:
        return Response({"detail": "Unsupported review moderation status."}, status=status.HTTP_400_BAD_REQUEST)
    if action in {"hidden", "removed"} and not note:
        return Response({"detail": "A reason is required to hide or remove a review."}, status=status.HTTP_400_BAD_REQUEST)

    before = {"status": review.status}
    review.status = action
    review.moderation_note = note
    review.save()
    _log_action(request.user, f"set review status to {action}", "review", review.pk, review.target_label, reason=note, before=before, after={"status": action})
    return Response({"detail": "Review updated.", "status": review.status})


# 7. Manage Notifications & Announcements
@api_view(["GET", "POST"])
@permission_classes([IsAdminUser])
def announcements_view(request):
    if request.method == "GET":
        qs = Announcement.objects.all()
        return Response({
            "results": [
                {
                    "id": a.pk,
                    "title": a.title,
                    "message": a.message,
                    "audience": a.audience,
                    "audience_label": a.get_audience_display(),
                    "priority": a.priority,
                    "is_active": a.is_active,
                    "created_at": timezone.localtime(a.created_at).strftime("%d %b %Y, %I:%M %p"),
                }
                for a in qs
            ]
        })

    title = (request.data.get("title") or "").strip()
    message = (request.data.get("message") or "").strip()
    audience = request.data.get("audience") if request.data.get("audience") in dict(Announcement.AUDIENCE_CHOICES) else "all"
    priority = request.data.get("priority") if request.data.get("priority") in dict(Announcement.PRIORITY_CHOICES) else "info"

    if not title or not message:
        return Response({"detail": "Title and message are required."}, status=status.HTTP_400_BAD_REQUEST)

    ann = Announcement.objects.create(
        title=title,
        message=message,
        audience=audience,
        priority=priority,
        created_by=request.user,
        is_active=True,
    )
    _log_action(request.user, "published announcement", "announcement", ann.pk, ann.title, after={"audience": audience, "priority": priority})
    return Response({"id": ann.pk, "title": ann.title}, status=status.HTTP_201_CREATED)


@api_view(["PATCH"])
@permission_classes([IsAdminUser])
def announcement_toggle(request, announcement_id):
    try:
        ann = Announcement.objects.get(pk=announcement_id)
    except Announcement.DoesNotExist:
        return Response({"detail": "Announcement not found."}, status=status.HTTP_404_NOT_FOUND)
    before = {"is_active": ann.is_active}
    ann.is_active = bool(request.data.get("is_active", not ann.is_active))
    ann.save()
    _log_action(request.user, "toggled announcement visibility", "announcement", ann.pk, ann.title, before=before, after={"is_active": ann.is_active})
    return Response({"id": ann.pk, "is_active": ann.is_active})


# 8. Monitor Platform Activities
@api_view(["GET"])
@permission_classes([IsAdminUser])
def platform_activities(_request):
    since = timezone.now() - timedelta(days=30)
    db_engine = settings.DATABASES["default"]["ENGINE"].rsplit(".", 1)[-1]
    gigs_by_status = list(Gig.objects.values("status").annotate(count=Count("id")).order_by("status"))
    users_by_role = list(UserProfile.objects.values("role").annotate(count=Count("id")).order_by("role"))
    recent_events = [
        {
            "actor": e.actor_name,
            "action": e.action,
            "target": e.target_label,
            "time": timezone.localtime(e.created_at).strftime("%d %b, %I:%M %p"),
        }
        for e in AuditLog.objects.all()[:12]
    ]
    return Response({
        "metrics": {
            "database": db_engine,
            "total_users": User.objects.count(),
            "active_sessions_gigs": Gig.objects.filter(status__in=["open", "in_progress"]).count(),
            "signups_30d": User.objects.filter(date_joined__gte=since).count(),
            "gigs_30d": Gig.objects.filter(created_at__gte=since).count(),
            "reports_open": Report.objects.filter(status__in=["open", "investigating"]).count(),
            "reviews_total": Review.objects.count(),
        },
        "gigs_by_status": gigs_by_status,
        "users_by_role": users_by_role,
        "recent_events": recent_events,
    })


# 9. Monitor & Maintain AI System
@api_view(["GET"])
@permission_classes([IsAdminUser])
def ai_system_view(_request):
    qs = AIMonitorEvent.objects.all()
    return Response({
        "summary": {
            "total_events": qs.count(),
            "flagged_count": qs.filter(is_flagged=True).count(),
            "degraded_count": qs.filter(status="degraded").count(),
            "fallback_count": qs.filter(status="fallback").count(),
        },
        "note": "Transparent baseline monitoring: AI recommendations are decision-support only and never auto-reject candidates.",
        "results": [
            {
                "id": e.pk,
                "component": e.get_component_display(),
                "model_version": e.model_version,
                "status": e.status,
                "status_label": e.get_status_display(),
                "summary": e.summary,
                "is_flagged": e.is_flagged,
                "latency_ms": e.latency_ms,
                "time": timezone.localtime(e.created_at).strftime("%d %b %Y, %I:%M %p"),
            }
            for e in qs
        ],
    })


@api_view(["POST"])
@permission_classes([IsAdminUser])
def ai_event_action(request, event_id):
    try:
        ev = AIMonitorEvent.objects.get(pk=event_id)
    except AIMonitorEvent.DoesNotExist:
        return Response({"detail": "AI monitor event not found."}, status=status.HTTP_404_NOT_FOUND)

    action = (request.data.get("action") or "").strip()
    reason = (request.data.get("reason") or "").strip()
    if action == "fallback":
        ev.status = "fallback"
        ev.is_flagged = False
    elif action == "healthy":
        ev.status = "healthy"
        ev.is_flagged = False
    elif action == "flag":
        ev.is_flagged = True
    else:
        return Response({"detail": "Unsupported AI action."}, status=status.HTTP_400_BAD_REQUEST)
    ev.save()
    _log_action(request.user, f"set AI component to {action}", "ai", ev.pk, ev.get_component_display(), reason=reason)
    return Response({"detail": "AI monitor updated.", "status": ev.status, "is_flagged": ev.is_flagged})


# 10. Maintain Platform Security
@api_view(["GET"])
@permission_classes([IsAdminUser])
def security_view(_request):
    since = timezone.now() - timedelta(days=30)
    qs = SecurityEvent.objects.all()
    return Response({
        "summary": {
            "failed_logins_30d": qs.filter(event_type="failed_login", created_at__gte=since).count(),
            "suspended_accounts": UserProfile.objects.filter(account_status="suspended").count(),
            "high_severity_30d": qs.filter(severity="high", created_at__gte=since).count(),
            "csrf_enabled": True,
            "password_hasher": "PBKDF2-SHA256 (Django default)",
        },
        "results": [
            {
                "id": s.pk,
                "event_type": s.get_event_type_display(),
                "severity": s.severity,
                "actor_label": s.actor_label or "—",
                "ip_address": s.ip_address or "—",
                "detail": s.detail,
                "time": timezone.localtime(s.created_at).strftime("%d %b %Y, %I:%M %p"),
            }
            for s in qs[:80]
        ],
    })


@api_view(["GET"])
@permission_classes([IsAdminUser])
def transactions_list(request):
    status_filter = request.GET.get("status", "").strip()
    qs = Transaction.objects.select_related("user", "gig").all()
    if status_filter:
        qs = qs.filter(status=status_filter)

    summary_qs = Transaction.objects.all()
    completed_sum = summary_qs.filter(status="completed").aggregate(s=Sum("gross_amount"))["s"] or Decimal("0")
    commission_sum = summary_qs.filter(status="completed").aggregate(s=Sum("commission_amount"))["s"] or Decimal("0")
    pending_sum = summary_qs.filter(status="pending").aggregate(s=Sum("gross_amount"))["s"] or Decimal("0")
    exceptions_count = summary_qs.filter(status__in=["disputed", "refunded", "failed"]).count()

    return Response({
        "summary": {
            "completed_gross": _format_money(completed_sum),
            "commission_total": _format_money(commission_sum),
            "pending_gross": _format_money(pending_sum),
            "exceptions_count": exceptions_count,
            "currency": "INR",
        },
        "results": [
            {
                "id": t.pk,
                "reference_id": t.reference_id,
                "user": t.user.username if t.user else "—",
                "gig": t.gig.title if t.gig else "—",
                "tx_type_label": t.get_tx_type_display(),
                "gross_amount": _format_money(t.gross_amount),
                "commission_amount": _format_money(t.commission_amount),
                "net_amount": _format_money(t.net_amount),
                "currency": t.currency,
                "status": t.status,
                "status_label": t.get_status_display(),
                "created_at": timezone.localtime(t.created_at).strftime("%d %b %Y, %I:%M %p"),
            }
            for t in qs
        ],
    })


@api_view(["GET"])
@permission_classes([IsAdminUser])
def audit_list(request):
    target_type = request.GET.get("target_type", "").strip()
    qs = AuditLog.objects.all()
    if target_type:
        qs = qs.filter(target_type=target_type)
    return Response({
        "results": [
            {
                "id": e.pk,
                "actor": e.actor_name,
                "action": e.action,
                "target_type": e.target_type,
                "target": e.target_label,
                "reason": e.reason,
                "time": timezone.localtime(e.created_at).strftime("%d %b %Y, %I:%M %p"),
            }
            for e in qs[:100]
        ]
    })
