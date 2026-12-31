import mimetypes
import json
import os
import urllib.error
import urllib.request
import re
import secrets
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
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
    Application,
    Attendance,
    AuditLog,
    Category,
    Gig,
    GigInvitation,
    Interview,
    JobOffer,
    Report,
    Review,
    SavedJob,
    SecurityEvent,
    StudentDocument,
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
    redirect_to = "/company-dashboard/" if role == "employer" else "/job-seeker-dashboard/"
    if role == "employer":
        login(request, user)
    return Response(
        {
            "created": True,
            "username": user.username,
            "email": user.email,
            "role": role,
            "documents_uploaded": len(uploaded_docs) if role == "employer" else 0,
            "verification_status": "pending",
            "message": "Company account created. Your dashboard is ready; job publishing will unlock after admin verification." if role == "employer" else "Account created successfully. You can now log in.",
            "redirect": redirect_to if role == "employer" else "/login.html",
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
        "redirect": "/company-dashboard/" if role == "employer" else "/job-seeker-dashboard/" if role == "job_seeker" else "/",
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
    query = (_request.GET.get("q") or _request.GET.get("title") or "").strip()
    location = _request.GET.get("location", "").strip()
    category = _request.GET.get("category", "").strip()
    if query:
        qs = qs.filter(Q(title__icontains=query) | Q(description__icontains=query) | Q(requirements__icontains=query))
    if location:
        qs = qs.filter(location__icontains=location)
    if category:
        qs = qs.filter(category_id=int(category)) if category.isdigit() else qs.filter(category__slug=slugify(category))
    try:
        min_pay = _request.GET.get("pay_min", "").strip()
        max_pay = _request.GET.get("pay_max", "").strip()
        if min_pay:
            minimum = Decimal(min_pay)
            if not minimum.is_finite() or minimum < 0:
                raise InvalidOperation
            qs = qs.filter(pay_amount__gte=minimum)
        if max_pay:
            maximum = Decimal(max_pay)
            if not maximum.is_finite() or maximum < 0:
                raise InvalidOperation
            qs = qs.filter(pay_amount__lte=maximum)
        if min_pay and max_pay and Decimal(min_pay) > Decimal(max_pay):
            return Response({"detail": "Minimum salary cannot be greater than maximum salary."}, status=status.HTTP_400_BAD_REQUEST)
    except (InvalidOperation, ValueError):
        return Response({"detail": "Salary filters must be valid numbers."}, status=status.HTTP_400_BAD_REQUEST)
    qs = qs[:100]
    results = []
    for g in qs:
        employer_name = getattr(getattr(g.employer, "profile", None), "company_name", "") or g.employer.username
        results.append({
            "id": f"db-{g.pk}",
            "title": g.title,
            "company": employer_name,
            "company_id": g.employer_id,
            "location": g.location,
            "category": g.category.name,
            "category_id": g.category_id,
            "gig_type": g.gig_type,
            "type": f"{g.get_gig_type_display()} • {g.get_work_mode_display()}",
            "salary": f"₹{_format_money(g.pay_amount)} {g.pay_basis}",
            "pay_amount": _format_money(g.pay_amount),
            "pay_basis": g.pay_basis,
            "work_mode": g.work_mode,
            "timing": g.timing or "Flexible schedule",
            "description": g.description or "Verified listing posted on UNIGIG.",
            "requirements": g.requirements or "",
        })
    return Response({"results": results})


@api_view(["GET"])
@permission_classes([AllowAny])
def public_categories(_request):
    return Response({"results": [{"id": c.pk, "name": c.name, "slug": c.slug} for c in Category.objects.filter(is_active=True)]})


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


@ensure_csrf_cookie
def job_seeker_dashboard_page(request):
    if not request.user.is_authenticated:
        return redirect("/login.html")
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return redirect("/")
    return render(request, "dashboard/job_seeker_dashboard.html", {"profile": profile})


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


def _company_profile(request, require_approved=False):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "employer":
        return None, Response({"detail": "A company account is required."}, status=status.HTTP_403_FORBIDDEN)
    if require_approved and profile.verification_status != "approved":
        return None, Response({"detail": "Admin approval is required before posting or inviting students."}, status=status.HTTP_403_FORBIDDEN)
    return profile, None


def _company_profile_payload(profile):
    return {
        "company_name": profile.company_name,
        "company_address": profile.company_address,
        "contact_person": profile.contact_person,
        "phone": profile.phone,
        "email": profile.user.email,
        "business_type": profile.business_type,
        "business_registration": profile.business_registration,
        "website": profile.website,
        "business_description": profile.business_description,
        "verification_status": profile.verification_status,
        "verification_note": profile.verification_note,
        "is_public": profile.verification_status == "approved",
    }


def _skill_tokens(value):
    return {token.lower() for token in re.findall(r"[\w+#.]+", value or "") if len(token) > 1}


def _candidate_match(requirements, skills):
    required = _skill_tokens(requirements)
    candidate = _skill_tokens(skills)
    matched = sorted(required & candidate)
    return (round(100 * len(matched) / len(required)) if required else 0), matched


def _company_gig_payload(gig):
    return {
        "id": gig.pk,
        "title": gig.title,
        "category_id": gig.category_id,
        "category": gig.category.name,
        "gig_type": gig.gig_type,
        "work_mode": gig.work_mode,
        "location": gig.location,
        "timing": gig.timing,
        "pay_amount": _format_money(gig.pay_amount),
        "pay_basis": gig.pay_basis,
        "description": gig.description,
        "requirements": gig.requirements,
        "status": gig.status,
        "applicant_count": gig.applications.exclude(status="withdrawn").count(),
        "created_at": timezone.localtime(gig.created_at).strftime("%d %b %Y"),
    }


def _application_payload(application, include_private=False):
    user = application.applicant
    profile = getattr(user, "profile", None)
    skills = profile.skills if profile else ""
    score, matched = _candidate_match(application.gig.requirements, skills)
    try:
        interview = application.interview
        interview_data = {
            "scheduled_at": timezone.localtime(interview.scheduled_at).isoformat(),
            "instructions": interview.instructions,
            "status": interview.status,
            "applicant_response": interview.applicant_response,
            "change_request": interview.change_request,
        }
    except Interview.DoesNotExist:
        interview_data = None
    try:
        offer = application.offer
        offer_data = {
            "status": offer.status,
            "pay_amount": _format_money(offer.pay_amount),
            "pay_basis": offer.pay_basis,
            "details": offer.details,
        }
    except JobOffer.DoesNotExist:
        offer_data = None
    try:
        attendance = application.attendance
        attendance_status = attendance.status
        joined_at = timezone.localtime(attendance.joined_at).isoformat() if attendance.joined_at else None
    except Attendance.DoesNotExist:
        attendance_status = "not_created"
        joined_at = None
    first_name = user.first_name or user.username
    data = {
        "id": application.pk,
        "gig_id": application.gig_id,
        "gig_title": application.gig.title,
        "applicant_name": f"{first_name} {user.last_name}".strip(),
        "status": application.status,
        "cover_note": application.cover_note,
        "skills": skills,
        "match_score": score,
        "matched_skills": matched,
        "education": profile.education if profile else "",
        "college": profile.college if profile else "",
        "course": profile.course if profile else "",
        "qualifications": profile.qualifications if profile else "",
        "experience": profile.experience if profile else "",
        "has_resume": bool(profile and profile.resume),
        "interview": interview_data,
        "offer": offer_data,
        "attendance_status": attendance_status,
        "joined_at": joined_at,
        "hours_worked": _format_money(application.hours_worked),
        "completed_at": timezone.localtime(application.completed_at).isoformat() if application.completed_at else None,
        "applied_at": timezone.localtime(application.applied_at).strftime("%d %b %Y, %I:%M %p"),
    }
    if include_private:
        data["email"] = user.email
        data["phone"] = profile.phone if profile else ""
        data["resume_url"] = f"/api/company/applications/{application.pk}/resume/" if data["has_resume"] else ""
    return data


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def company_dashboard_data(request):
    profile, error = _company_profile(request)
    if error:
        return error
    gigs = list(Gig.objects.filter(employer=request.user).select_related("category").order_by("-created_at"))
    applications = list(
        Application.objects.filter(gig__employer=request.user)
        .select_related("gig", "gig__category", "applicant", "applicant__profile")
        .prefetch_related("interview", "offer", "attendance")[:300]
    )
    attendance = [
        _application_payload(app)
        for app in applications
        if Attendance.objects.filter(application=app).exists()
    ]
    return Response({
        "profile": _company_profile_payload(profile),
        "documents": [
            {"id": doc.pk, "name": doc.original_name, "size": doc.file_size, "uploaded_at": timezone.localtime(doc.uploaded_at).strftime("%d %b %Y")}
            for doc in profile.documents.all()
        ],
        "categories": [{"id": c.pk, "name": c.name} for c in Category.objects.filter(is_active=True)],
        "jobs": [_company_gig_payload(gig) for gig in gigs],
        "applications": [_application_payload(app, include_private=True) for app in applications],
        "attendance": attendance,
        "summary": {
            "jobs": len(gigs),
            "open_jobs": sum(1 for gig in gigs if gig.status == "open"),
            "applications": sum(1 for app in applications if app.status != "withdrawn"),
            "shortlisted": sum(1 for app in applications if app.status == "shortlisted"),
            "hired": sum(1 for app in applications if app.status == "hired"),
        },
    })


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def company_profile(request):
    profile, error = _company_profile(request)
    if error:
        return error
    if request.method == "GET":
        return Response(_company_profile_payload(profile))

    allowed = {
        "company_name", "company_address", "contact_person", "phone", "business_type",
        "business_registration", "website", "business_description",
    }
    changes = {key: str(request.data.get(key, "")).strip() for key in allowed if key in request.data}
    email = str(request.data.get("email", "")).strip().lower() if "email" in request.data else None
    if not changes and email is None:
        return Response({"detail": "Provide at least one profile field to update."}, status=status.HTTP_400_BAD_REQUEST)
    if "company_name" in changes and not changes["company_name"]:
        return Response({"detail": "Company name is required."}, status=status.HTTP_400_BAD_REQUEST)
    if "company_address" in changes and not changes["company_address"]:
        return Response({"detail": "Company address is required."}, status=status.HTTP_400_BAD_REQUEST)
    if email is not None:
        if not email or "@" not in email:
            return Response({"detail": "A valid contact email is required."}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(email__iexact=email).exclude(pk=request.user.pk).exists():
            return Response({"detail": "That email is already in use."}, status=status.HTTP_400_BAD_REQUEST)

    identity_fields = {"company_name", "company_address", "business_type", "business_registration", "website", "business_description"}
    identity_changed = any(getattr(profile, key) != value for key, value in changes.items() if key in identity_fields)
    before = _company_profile_payload(profile)
    for key, value in changes.items():
        setattr(profile, key, value)
    if identity_changed:
        profile.verification_status = "pending"
        profile.verification_note = "Company details changed and need administrator review."
    profile.save()
    if email is not None:
        request.user.email = email
        request.user.save(update_fields=["email"])
    _log_action(request.user, "updated company profile", "company", profile.pk, profile.company_name, before=before, after=_company_profile_payload(profile))
    return Response(_company_profile_payload(profile))


@api_view(["POST", "DELETE"])
@permission_classes([IsAuthenticated])
def company_documents(request, document_id=None):
    profile, error = _company_profile(request)
    if error:
        return error
    if request.method == "DELETE":
        try:
            document = profile.documents.get(pk=document_id)
        except VerificationDocument.DoesNotExist:
            return Response({"detail": "Verification document not found."}, status=status.HTTP_404_NOT_FOUND)
        document.file.delete(save=False)
        document.delete()
        profile.verification_status = "pending"
        profile.verification_note = "Verification documents changed and need administrator review."
        profile.save(update_fields=["verification_status", "verification_note"])
        return Response({"detail": "Document deleted; company review is pending again."})

    files = request.FILES.getlist("documents")
    if not files:
        return Response({"detail": "Choose at least one document."}, status=status.HTTP_400_BAD_REQUEST)
    if profile.documents.count() + len(files) > MAX_COMPANY_DOCS:
        return Response({"detail": f"A maximum of {MAX_COMPANY_DOCS} verification documents is allowed."}, status=status.HTTP_400_BAD_REQUEST)
    for file in files:
        if Path(file.name).suffix.lower() not in ALLOWED_DOC_EXTENSIONS:
            return Response({"detail": f"Unsupported document type: {file.name}."}, status=status.HTTP_400_BAD_REQUEST)
        if file.size > MAX_DOC_SIZE_BYTES:
            return Response({"detail": f"{file.name} exceeds the 5 MB limit."}, status=status.HTTP_400_BAD_REQUEST)
    for file in files:
        ctype, _ = mimetypes.guess_type(file.name)
        VerificationDocument.objects.create(
            profile=profile,
            original_name=Path(file.name).name[:255],
            file=file,
            content_type=file.content_type or ctype or "application/octet-stream",
            file_size=file.size,
        )
    profile.document_label = "Company Verification Documents"
    profile.document_ref = f"{profile.documents.count()} file(s) uploaded"
    profile.verification_status = "pending"
    profile.verification_note = "New verification documents were submitted for administrator review."
    profile.save(update_fields=["document_label", "document_ref", "verification_status", "verification_note"])
    return Response({"detail": "Documents uploaded for administrator review."}, status=status.HTTP_201_CREATED)


def _job_input(data, existing=None):
    values = {
        "title": str(data.get("title", existing.title if existing else "")).strip(),
        "description": str(data.get("description", existing.description if existing else "")).strip(),
        "requirements": str(data.get("requirements", existing.requirements if existing else "")).strip(),
        "location": str(data.get("location", existing.location if existing else "")).strip(),
        "timing": str(data.get("timing", existing.timing if existing else "")).strip(),
        "pay_basis": str(data.get("pay_basis", existing.pay_basis if existing else "per shift")).strip(),
        "gig_type": str(data.get("gig_type", existing.gig_type if existing else "part_time")).strip(),
        "work_mode": str(data.get("work_mode", existing.work_mode if existing else "on_site")).strip(),
    }
    try:
        amount = Decimal(str(data.get("pay_amount", existing.pay_amount if existing else "0")))
    except (InvalidOperation, TypeError):
        return None, "Enter a valid salary or pay amount."
    if not values["title"] or not values["description"] or not values["location"]:
        return None, "Job title, description, and location are required."
    if not amount.is_finite() or amount <= 0 or amount > Decimal("99999999.99"):
        return None, "Pay amount must be greater than zero."
    if values["gig_type"] not in dict(Gig.GIG_TYPE_CHOICES):
        return None, "Choose a valid job type."
    if values["work_mode"] not in dict(Gig.WORK_MODE_CHOICES):
        return None, "Choose a valid work mode."
    category_id = data.get("category_id", existing.category_id if existing else None)
    try:
        category = Category.objects.get(pk=category_id, is_active=True)
    except (Category.DoesNotExist, TypeError, ValueError):
        return None, "Choose an active job category."
    values["pay_amount"] = amount
    values["category"] = category
    return values, None


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def company_jobs(request):
    profile, error = _company_profile(request, require_approved=request.method == "POST")
    if error:
        return error
    if request.method == "GET":
        jobs = Gig.objects.filter(employer=request.user).select_related("category")
        return Response({"results": [_company_gig_payload(gig) for gig in jobs]})
    values, error_message = _job_input(request.data)
    if error_message:
        return Response({"detail": error_message}, status=status.HTTP_400_BAD_REQUEST)
    gig = Gig.objects.create(employer=request.user, status="open", **values)
    _log_action(request.user, "posted job vacancy", "gig", gig.pk, gig.title, after={"status": gig.status, "gig_type": gig.gig_type})
    return Response(_company_gig_payload(gig), status=status.HTTP_201_CREATED)


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def company_job_detail(request, gig_id):
    profile, error = _company_profile(request)
    if error:
        return error
    try:
        gig = Gig.objects.select_related("category").get(pk=gig_id, employer=request.user)
    except Gig.DoesNotExist:
        return Response({"detail": "Job vacancy not found."}, status=status.HTTP_404_NOT_FOUND)
    action = request.data.get("action")
    before = {"status": gig.status, "title": gig.title}
    if action:
        if action not in {"pause", "reopen", "close"}:
            return Response({"detail": "Unsupported job action."}, status=status.HTTP_400_BAD_REQUEST)
        if action == "pause" and gig.status != "open":
            return Response({"detail": "Only open jobs can be paused."}, status=status.HTTP_400_BAD_REQUEST)
        if action == "reopen" and gig.status not in {"paused", "closed"}:
            return Response({"detail": "Only paused or closed jobs can be reopened."}, status=status.HTTP_400_BAD_REQUEST)
        if action == "reopen" and profile.verification_status != "approved":
            return Response({"detail": "Admin approval is required to reopen a job."}, status=status.HTTP_403_FORBIDDEN)
        gig.status = {"pause": "paused", "reopen": "open", "close": "closed"}[action]
        gig.save(update_fields=["status", "updated_at"])
        _log_action(request.user, {"pause": "paused", "reopen": "reopened", "close": "closed"}[action] + " job vacancy", "gig", gig.pk, gig.title, before=before, after={"status": gig.status})
        return Response(_company_gig_payload(gig))
    values, error_message = _job_input(request.data, existing=gig)
    if error_message:
        return Response({"detail": error_message}, status=status.HTTP_400_BAD_REQUEST)
    for field, value in values.items():
        setattr(gig, field, value)
    gig.save()
    _log_action(request.user, "edited job vacancy", "gig", gig.pk, gig.title, before=before, after={"status": gig.status, "title": gig.title})
    return Response(_company_gig_payload(gig))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def company_job_matches(request, gig_id):
    profile, error = _company_profile(request, require_approved=True)
    if error:
        return error
    try:
        gig = Gig.objects.get(pk=gig_id, employer=request.user)
    except Gig.DoesNotExist:
        return Response({"detail": "Job vacancy not found."}, status=status.HTTP_404_NOT_FOUND)
    applied_ids = set(gig.applications.values_list("applicant_id", flat=True))
    invited_ids = set(gig.invitations.values_list("applicant_id", flat=True))
    candidates = User.objects.filter(is_active=True, profile__role="job_seeker").select_related("profile")
    matches = []
    for candidate in candidates:
        if candidate.pk in applied_ids or candidate.pk in invited_ids:
            continue
        score, matched = _candidate_match(gig.requirements, candidate.profile.skills)
        if score <= 0:
            continue
        matches.append({
            "user_id": candidate.pk,
            "name": f"{candidate.first_name or candidate.username} {candidate.last_name}".strip(),
            "skills": candidate.profile.skills,
            "match_score": score,
            "matched_skills": matched,
        })
    matches.sort(key=lambda item: item["match_score"], reverse=True)
    return Response({"results": matches[:50]})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def company_job_invite(request, gig_id):
    profile, error = _company_profile(request, require_approved=True)
    if error:
        return error
    try:
        gig = Gig.objects.get(pk=gig_id, employer=request.user, gig_type="urgent", status="open")
    except Gig.DoesNotExist:
        return Response({"detail": "An open emergency job posted by your company is required."}, status=status.HTTP_404_NOT_FOUND)
    try:
        candidate = User.objects.select_related("profile").get(pk=request.data.get("user_id"), profile__role="job_seeker", is_active=True)
    except (User.DoesNotExist, TypeError, ValueError):
        return Response({"detail": "Student account not found."}, status=status.HTTP_404_NOT_FOUND)
    invitation, created = GigInvitation.objects.get_or_create(
        gig=gig,
        applicant=candidate,
        defaults={"message": str(request.data.get("message", "")).strip()[:2000]},
    )
    if not created:
        return Response({"detail": "This student was already invited."}, status=status.HTTP_409_CONFLICT)
    _log_action(request.user, "invited student to emergency job", "gig", gig.pk, gig.title, after={"student": candidate.username})
    return Response({"id": invitation.pk, "detail": "Invitation sent."}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def company_application_action(request, application_id):
    profile, error = _company_profile(request)
    if error:
        return error
    try:
        application = Application.objects.select_related("gig", "applicant").get(pk=application_id, gig__employer=request.user)
    except Application.DoesNotExist:
        return Response({"detail": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
    action = str(request.data.get("action", "")).strip()
    before = {"status": application.status}
    if action == "shortlist":
        if application.status not in {"submitted", "shortlisted"}:
            return Response({"detail": "This application cannot be shortlisted in its current state."}, status=status.HTTP_400_BAD_REQUEST)
        application.status = "shortlisted"
    elif action == "reject":
        if application.status in {"hired", "withdrawn", "rejected"}:
            return Response({"detail": "This application cannot be rejected in its current state."}, status=status.HTTP_400_BAD_REQUEST)
        application.status = "rejected"
        application.employer_note = str(request.data.get("reason", "")).strip()[:2000]
    elif action == "schedule_interview":
        try:
            scheduled_at = datetime.fromisoformat(str(request.data.get("scheduled_at", "")))
        except (ValueError, TypeError):
            return Response({"detail": "Enter a valid interview date and time."}, status=status.HTTP_400_BAD_REQUEST)
        if timezone.is_naive(scheduled_at):
            scheduled_at = timezone.make_aware(scheduled_at, timezone.get_current_timezone())
        if scheduled_at <= timezone.now():
            return Response({"detail": "Interview time must be in the future."}, status=status.HTTP_400_BAD_REQUEST)
        if application.status in {"rejected", "withdrawn", "hired"}:
            return Response({"detail": "This application cannot be scheduled for an interview."}, status=status.HTTP_400_BAD_REQUEST)
        Interview.objects.update_or_create(
            application=application,
            defaults={"scheduled_at": scheduled_at, "instructions": str(request.data.get("instructions", "")).strip()[:4000], "status": "scheduled", "applicant_response": "pending", "change_request": ""},
        )
        application.status = "interview"
    elif action == "select":
        profile, error = _company_profile(request, require_approved=True)
        if error:
            return error
        if application.status in {"rejected", "withdrawn", "hired"}:
            return Response({"detail": "This application cannot receive an offer in its current state."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            amount = Decimal(str(request.data.get("pay_amount", application.gig.pay_amount)))
        except (InvalidOperation, TypeError):
            return Response({"detail": "Enter a valid offer amount."}, status=status.HTTP_400_BAD_REQUEST)
        if not amount.is_finite() or amount <= 0 or amount > Decimal("99999999.99"):
            return Response({"detail": "Offer amount must be greater than zero."}, status=status.HTTP_400_BAD_REQUEST)
        offer, _ = JobOffer.objects.update_or_create(
            application=application,
            defaults={
                "pay_amount": amount,
                "pay_basis": str(request.data.get("pay_basis", application.gig.pay_basis)).strip()[:40] or application.gig.pay_basis,
                "details": str(request.data.get("details", "")).strip()[:5000],
                "status": "pending",
                "responded_at": None,
            },
        )
        application.status = "offer_sent"
    elif action == "complete":
        if application.status != "hired":
            return Response({"detail": "Only a hired student’s job can be marked complete."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            hours = Decimal(str(request.data.get("hours_worked", "0")))
        except (InvalidOperation, TypeError):
            return Response({"detail": "Enter valid work hours."}, status=status.HTTP_400_BAD_REQUEST)
        if hours <= 0 or hours > Decimal("9999.99"):
            return Response({"detail": "Work hours must be greater than zero."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            attendance = application.attendance
        except Attendance.DoesNotExist:
            return Response({"detail": "Confirm the student’s OTP check-in before completing the job."}, status=status.HTTP_400_BAD_REQUEST)
        if attendance.status not in {"joined", "present"}:
            return Response({"detail": "Confirm the student’s OTP check-in before completing the job."}, status=status.HTTP_400_BAD_REQUEST)
        application.status = "completed"
        application.hours_worked = hours
        application.completed_at = timezone.now()
    else:
        return Response({"detail": "Unsupported application action."}, status=status.HTTP_400_BAD_REQUEST)
    application.save()
    _log_action(request.user, f"{action.replace('_', ' ')} application", "application", application.pk, application.gig.title, before=before, after={"status": application.status})
    return Response(_application_payload(application, include_private=True))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def company_application_resume(request, application_id):
    profile, error = _company_profile(request)
    if error:
        return error
    try:
        application = Application.objects.select_related("gig", "applicant", "applicant__profile").get(pk=application_id, gig__employer=request.user)
    except Application.DoesNotExist:
        return Response({"detail": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
    seeker_profile = getattr(application.applicant, "profile", None)
    if not seeker_profile or not seeker_profile.resume:
        raise Http404("Resume is not available.")
    file_path = Path(seeker_profile.resume.path).resolve()
    private_root = Path(settings.PRIVATE_MEDIA_ROOT).resolve()
    if private_root not in file_path.parents or not file_path.is_file():
        raise Http404("Resume is not available.")
    filename = Path(seeker_profile.resume.name).name.replace('"', "")
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    response = FileResponse(file_path.open("rb"), content_type=content_type)
    response["Content-Disposition"] = f'inline; filename="{filename}"'
    response["X-Content-Type-Options"] = "nosniff"
    _log_action(request.user, "viewed applicant resume", "application", application.pk, application.gig.title)
    return response


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def company_attendance(request):
    profile, error = _company_profile(request)
    if error:
        return error
    if request.method == "GET":
        rows = Application.objects.filter(gig__employer=request.user, attendance__isnull=False).select_related("gig", "applicant", "attendance")
        return Response({"results": [_application_payload(app) for app in rows]})
    try:
        application = Application.objects.select_related("gig").get(pk=request.data.get("application_id"), gig__employer=request.user, status="hired")
    except (Application.DoesNotExist, TypeError, ValueError):
        return Response({"detail": "A hired application from your company is required."}, status=status.HTTP_404_NOT_FOUND)
    attendance_status = str(request.data.get("status", "")).strip()
    if attendance_status not in {"present", "absent"}:
        return Response({"detail": "Attendance status must be present or absent."}, status=status.HTTP_400_BAD_REQUEST)
    attendance, _ = Attendance.objects.get_or_create(application=application, defaults={"status": "expected"})
    if attendance_status == "present" and attendance.status not in {"joined", "present"}:
        return Response({"detail": "The student must complete OTP check-in before being marked present."}, status=status.HTTP_400_BAD_REQUEST)
    attendance.status = attendance_status
    attendance.note = str(request.data.get("note", "")).strip()[:240]
    attendance.save()
    return Response(_application_payload(application))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def company_generate_checkin_code(request, application_id):
    profile, error = _company_profile(request, require_approved=True)
    if error:
        return error
    try:
        application = Application.objects.select_related("gig").get(pk=application_id, gig__employer=request.user, status="hired")
    except Application.DoesNotExist:
        return Response({"detail": "A hired application from your company is required."}, status=status.HTTP_404_NOT_FOUND)
    attendance, _ = Attendance.objects.get_or_create(application=application, defaults={"status": "expected"})
    if attendance.status in {"joined", "present"}:
        return Response({"detail": "This student has already checked in."}, status=status.HTTP_409_CONFLICT)
    code = f"{secrets.randbelow(1_000_000):06d}"
    attendance.otp_hash = make_password(code)
    attendance.otp_expires_at = timezone.now() + timedelta(minutes=10)
    attendance.otp_attempts = 0
    attendance.save(update_fields=["otp_hash", "otp_expires_at", "otp_attempts", "updated_at"])
    return Response({"code": code, "expires_in_seconds": 600})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def job_seeker_checkin(request, application_id):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    try:
        with transaction.atomic():
            application = Application.objects.get(pk=application_id, applicant=request.user, status="hired")
            attendance, _ = Attendance.objects.select_for_update().get_or_create(application=application, defaults={"status": "expected"})
            code = str(request.data.get("code", "")).strip()
            if attendance.status in {"joined", "present"}:
                return Response({"detail": "This student has already checked in."}, status=status.HTTP_409_CONFLICT)
            if attendance.otp_attempts >= 5:
                return Response({"detail": "Too many attempts. Generate a new check-in code."}, status=status.HTTP_429_TOO_MANY_REQUESTS)
            if not attendance.otp_hash or not attendance.otp_expires_at or attendance.otp_expires_at <= timezone.now():
                attendance.otp_hash = ""
                attendance.otp_expires_at = None
                attendance.save(update_fields=["otp_hash", "otp_expires_at", "updated_at"])
                return Response({"detail": "Check-in code expired. Generate a new one."}, status=status.HTTP_400_BAD_REQUEST)
            if not check_password(code, attendance.otp_hash):
                attendance.otp_attempts += 1
                attendance.save(update_fields=["otp_attempts", "updated_at"])
                return Response({"detail": "Incorrect check-in code."}, status=status.HTTP_400_BAD_REQUEST)
            attendance.status = "joined"
            attendance.joined_at = timezone.now()
            attendance.otp_hash = ""
            attendance.otp_expires_at = None
            attendance.save(update_fields=["status", "joined_at", "otp_hash", "otp_expires_at", "updated_at"])
    except Application.DoesNotExist:
        return Response({"detail": "A hired application is required."}, status=status.HTTP_404_NOT_FOUND)
    return Response({"detail": "Your joining has been confirmed.", "attendance_status": "joined"})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def company_report_student(request):
    profile, error = _company_profile(request)
    if error:
        return error
    try:
        application = Application.objects.select_related("gig", "applicant").get(pk=request.data.get("application_id"), gig__employer=request.user)
    except (Application.DoesNotExist, TypeError, ValueError):
        return Response({"detail": "Applicant not found in your job posts."}, status=status.HTTP_404_NOT_FOUND)
    reason = str(request.data.get("reason", "")).strip()
    if len(reason) < 10:
        return Response({"detail": "Please provide at least 10 characters describing the concern."}, status=status.HTTP_400_BAD_REQUEST)
    report = Report.objects.create(
        reporter_name=profile.company_name or request.user.username,
        reported_by=request.user,
        reported_user=application.applicant,
        target_type="user",
        target_label=application.applicant.username,
        reason=reason,
    )
    _log_action(request.user, "reported student account", "report", report.pk, application.applicant.username, reason=reason)
    return Response({"id": report.pk, "detail": "Account report sent to administrators."}, status=status.HTTP_201_CREATED)


def _profile_completion(user, profile):
    checks = [
        bool(user.first_name.strip()),
        bool(user.email.strip()),
        bool(profile.phone.strip()),
        bool(profile.college.strip()),
        bool(profile.course.strip()),
        bool(profile.skills.strip()),
        bool(profile.education.strip() or profile.qualifications.strip()),
        bool(profile.experience.strip()),
        bool(profile.resume),
        bool(profile.profile_photo),
    ]
    return int(round((sum(checks) / len(checks)) * 100))


def _serve_private_file(file_field, display_name, fallback_ctype="application/octet-stream"):
    if not file_field:
        raise Http404("File not uploaded")
    private_root = Path(settings.PRIVATE_MEDIA_ROOT).resolve()
    file_path = Path(file_field.path).resolve()
    if private_root not in file_path.parents or not file_path.is_file():
        raise Http404("File unavailable")
    ctype = mimetypes.guess_type(display_name)[0] or fallback_ctype
    safe_name = Path(display_name).name.replace('"', "")
    response = FileResponse(file_path.open("rb"), content_type=ctype)
    response["Content-Disposition"] = f'inline; filename="{safe_name}"'
    response["X-Content-Type-Options"] = "nosniff"
    return response


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def job_seeker_profile(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    if request.method == "PATCH":
        for field in ("phone", "skills", "college", "course", "education", "qualifications", "experience"):
            if field in request.data:
                setattr(profile, field, str(request.data.get(field, "")).strip())
        if "first_name" in request.data:
            request.user.first_name = str(request.data.get("first_name", "")).strip()[:30]
        if "last_name" in request.data:
            request.user.last_name = str(request.data.get("last_name", "")).strip()[:150]
        resume = request.FILES.get("resume")
        if resume:
            if Path(resume.name).suffix.lower() not in {".pdf", ".doc", ".docx"} or resume.size > MAX_DOC_SIZE_BYTES:
                return Response({"detail": "Resume must be a PDF or Word document up to 5 MB."}, status=status.HTTP_400_BAD_REQUEST)
            profile.resume = resume
        photo = request.FILES.get("profile_photo")
        if photo:
            if Path(photo.name).suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"} or photo.size > 3 * 1024 * 1024:
                return Response({"detail": "Profile photo must be JPG, PNG, or WEBP up to 3 MB."}, status=status.HTTP_400_BAD_REQUEST)
            profile.profile_photo = photo
        profile.save()
        if "first_name" in request.data or "last_name" in request.data:
            request.user.save(update_fields=["first_name", "last_name"])
    return Response({
        "name": f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username,
        "first_name": request.user.first_name,
        "last_name": request.user.last_name,
        "username": request.user.username,
        "email": request.user.email,
        "phone": profile.phone,
        "skills": profile.skills,
        "college": profile.college,
        "course": profile.course,
        "education": profile.education,
        "qualifications": profile.qualifications,
        "experience": profile.experience,
        "has_resume": bool(profile.resume),
        "resume_name": Path(profile.resume.name).name if profile.resume else "",
        "resume_url": "/api/job-seeker/resume/view/" if profile.resume else "",
        "has_photo": bool(profile.profile_photo),
        "avatar_url": "/api/job-seeker/avatar/" if profile.profile_photo else "",
        "verification_status": profile.verification_status,
        "profile_completion": _profile_completion(request.user, profile),
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def job_seeker_avatar(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    return _serve_private_file(profile.profile_photo, Path(profile.profile_photo.name).name, "image/png")


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def job_seeker_resume_view(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    return _serve_private_file(profile.resume, Path(profile.resume.name).name, "application/pdf")


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def job_seeker_document_view(request, document_id):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    try:
        doc = profile.student_documents.get(pk=document_id)
    except StudentDocument.DoesNotExist:
        raise Http404("Document not found")
    return _serve_private_file(doc.file, doc.original_name, doc.content_type or "application/octet-stream")


@api_view(["GET", "POST", "DELETE"])
@permission_classes([IsAuthenticated])
def job_seeker_saved_jobs(request, gig_id=None):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    if request.method == "GET":
        rows = SavedJob.objects.filter(user=request.user).select_related("gig", "gig__employer__profile", "gig__category")
        return Response({"results": [
            {
                "id": s.pk,
                "gig_id": s.gig_id,
                "title": s.gig.title,
                "company": s.gig.employer.profile.company_name or s.gig.employer.username,
                "location": s.gig.location,
                "category": s.gig.category.name,
                "gig_type": s.gig.gig_type,
                "pay_amount": _format_money(s.gig.pay_amount),
                "pay_basis": s.gig.pay_basis,
                "timing": s.gig.timing,
                "status": s.gig.status,
                "saved_at": timezone.localtime(s.created_at).strftime("%d %b %Y"),
            }
            for s in rows
        ]})
    if request.method == "DELETE":
        target_id = gig_id or request.data.get("gig_id")
        deleted, _ = SavedJob.objects.filter(user=request.user, gig_id=target_id).delete()
        if not deleted:
            return Response({"detail": "Saved job not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"detail": "Removed from saved jobs."})
    target_id = gig_id or request.data.get("gig_id")
    try:
        gig = Gig.objects.get(pk=target_id, status="open")
    except (Gig.DoesNotExist, TypeError, ValueError):
        return Response({"detail": "Job vacancy not found."}, status=status.HTTP_404_NOT_FOUND)
    SavedJob.objects.get_or_create(user=request.user, gig=gig)
    return Response({"detail": "Job saved.", "gig_id": gig.pk}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def job_seeker_notifications(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    items = []
    for a in Announcement.objects.filter(is_active=True, audience__in=["all", "job_seekers"])[:6]:
        items.append({
            "type": "announcement",
            "priority": a.priority,
            "title": a.title,
            "message": a.message,
            "time": timezone.localtime(a.created_at).strftime("%d %b, %I:%M %p"),
        })
    for inv in GigInvitation.objects.filter(applicant=request.user, status="sent").select_related("gig", "gig__employer__profile")[:4]:
        items.append({
            "type": "emergency",
            "priority": "urgent",
            "title": f"Emergency Alert: {inv.gig.title}",
            "message": f"{inv.gig.employer.profile.company_name or inv.gig.employer.username} invited you to apply.",
            "time": timezone.localtime(inv.created_at).strftime("%d %b, %I:%M %p"),
        })
    for iv in Interview.objects.filter(application__applicant=request.user, status="scheduled").select_related("application__gig")[:4]:
        items.append({
            "type": "interview",
            "priority": "important",
            "title": f"Interview: {iv.application.gig.title}",
            "message": timezone.localtime(iv.scheduled_at).strftime("%d %b %Y, %I:%M %p"),
            "time": timezone.localtime(iv.created_at).strftime("%d %b"),
        })
    for off in JobOffer.objects.filter(application__applicant=request.user, status="pending").select_related("application__gig")[:4]:
        items.append({
            "type": "offer",
            "priority": "important",
            "title": f"Job Offer: {off.application.gig.title}",
            "message": f"₹{_format_money(off.pay_amount)} {off.pay_basis} awaiting your response.",
            "time": timezone.localtime(off.created_at).strftime("%d %b"),
        })
    return Response({"results": items, "count": len(items)})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def job_seeker_change_password(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    current_password = request.data.get("current_password") or ""
    new_password = request.data.get("new_password") or ""
    confirm_password = request.data.get("confirm_password") or ""
    if not request.user.check_password(current_password):
        return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
    if new_password != confirm_password:
        return Response({"detail": "New passwords do not match."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        validate_password(new_password, request.user)
    except DjangoValidationError as exc:
        return Response({"detail": " ".join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)
    request.user.set_password(new_password)
    request.user.save(update_fields=["password"])
    update_session_auth_hash(request, request.user)
    return Response({"detail": "Password updated successfully."})


@api_view(["GET", "POST", "DELETE"])
@permission_classes([IsAuthenticated])
def job_seeker_documents(request, document_id=None):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    if request.method == "GET":
        return Response({"results": [
            {"id": doc.pk, "name": doc.original_name, "size": doc.file_size, "view_url": f"/api/job-seeker/documents/{doc.pk}/view/", "uploaded_at": timezone.localtime(doc.uploaded_at).strftime("%d %b %Y")}
            for doc in profile.student_documents.all()
        ]})
    if request.method == "DELETE":
        try:
            document = profile.student_documents.get(pk=document_id)
        except StudentDocument.DoesNotExist:
            return Response({"detail": "Document not found."}, status=status.HTTP_404_NOT_FOUND)
        document.file.delete(save=False)
        document.delete()
        return Response({"detail": "Document deleted."})
    files = request.FILES.getlist("documents")
    if not files:
        return Response({"detail": "Choose at least one document."}, status=status.HTTP_400_BAD_REQUEST)
    if profile.student_documents.count() + len(files) > 10:
        return Response({"detail": "A maximum of 10 supporting documents is allowed."}, status=status.HTTP_400_BAD_REQUEST)
    allowed = {".pdf", ".doc", ".docx", ".jpg", ".jpeg", ".png"}
    for file in files:
        if Path(file.name).suffix.lower() not in allowed:
            return Response({"detail": f"Unsupported document type: {file.name}."}, status=status.HTTP_400_BAD_REQUEST)
        if file.size > MAX_DOC_SIZE_BYTES:
            return Response({"detail": f"{file.name} exceeds the 5 MB limit."}, status=status.HTTP_400_BAD_REQUEST)
    for file in files:
        ctype, _ = mimetypes.guess_type(file.name)
        StudentDocument.objects.create(profile=profile, original_name=Path(file.name).name[:255], file=file, content_type=file.content_type or ctype or "application/octet-stream", file_size=file.size)
    return Response({"detail": "Documents uploaded."}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def job_seeker_resume_suggestions(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    gig_id = request.GET.get("gig_id")
    gig = None
    if gig_id:
        try:
            gig = Gig.objects.get(pk=gig_id, status="open", employer__profile__verification_status="approved")
        except Gig.DoesNotExist:
            return Response({"detail": "Job vacancy not found or no longer open."}, status=status.HTTP_404_NOT_FOUND)
    suggestions = []
    if not profile.resume:
        suggestions.append("Upload a current résumé so employers can review your experience.")
    if not profile.skills.strip():
        suggestions.append("Add your skills to your profile. Employers use them for candidate matching.")
    if not profile.education.strip() and not profile.qualifications.strip():
        suggestions.append("Add your education or qualifications to complete your profile.")
    if not profile.experience.strip():
        suggestions.append("Add relevant experience, projects, volunteering, or campus work if you have it.")
    matched = []
    missing = []
    if gig:
        _, matched = _candidate_match(gig.requirements, profile.skills)
        missing = sorted(_skill_tokens(gig.requirements) - _skill_tokens(profile.skills))
        if missing:
            suggestions.append("If accurate, include evidence for these job requirements: " + ", ".join(missing[:12]) + ".")
        else:
            suggestions.append("Your listed skills cover the job requirements. Add a short example of where you used them.")
    if not suggestions:
        suggestions.append("Your profile has the main résumé sections. Tailor the summary and examples to each job before applying.")
    ai_suggestions = None
    ai_error = None
    groq_api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_api_key:
        profile_context = {
            "education": profile.education[:4000],
            "qualifications": profile.qualifications[:4000],
            "skills": profile.skills[:4000],
            "experience": profile.experience[:6000],
        }
        job_context = None
        if gig:
            job_context = {
                "title": gig.title[:250],
                "description": gig.description[:6000],
                "requirements": gig.requirements[:4000],
                "category": gig.category.name if gig.category_id else "",
            }
        prompt = (
            "Give practical résumé improvement suggestions for a job seeker. "
            "Use only supplied facts; never invent experience, qualifications, or skills. "
            'Return JSON with this shape: {"suggestions":["..."]}. Include 3 to 6 concise actionable suggestions. '
            "If a job is supplied, tailor suggestions to it and identify evidence the user should add only if true. "
            "Do not make hiring decisions or infer sensitive traits.\n\n"
            f"Profile: {json.dumps(profile_context, ensure_ascii=False)}\n"
            f"Job: {json.dumps(job_context, ensure_ascii=False)}"
        )
        payload = json.dumps({
            "model": os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b"),
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.25,
            "max_completion_tokens": 500,
            "response_format": {"type": "json_object"},
        }).encode("utf-8")
        groq_request = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=payload,
            headers={"Authorization": f"Bearer {groq_api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(groq_request, timeout=20) as response:
                completion = json.loads(response.read(128_000).decode("utf-8"))
            content = completion["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            candidate_suggestions = parsed.get("suggestions", []) if isinstance(parsed, dict) else parsed
            if isinstance(candidate_suggestions, list):
                ai_suggestions = [str(item).strip()[:500] for item in candidate_suggestions if str(item).strip()][:6]
            if not ai_suggestions:
                ai_error = "Groq returned no usable suggestions. Showing profile-based suggestions instead."
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError):
            ai_error = "AI suggestions are temporarily unavailable. Showing profile-based suggestions instead."
    return Response({
        "source": "Groq AI suggestions based on profile fields and job requirements; uploaded résumé contents are not sent or parsed." if ai_suggestions else "Profile-based suggestions; uploaded résumé contents are not sent or parsed.",
        "job_title": gig.title if gig else "",
        "match_score": _candidate_match(gig.requirements, profile.skills)[0] if gig else None,
        "matched_skills": matched,
        "missing_requirements": missing,
        "suggestions": ai_suggestions or suggestions,
        "ai_error": ai_error,
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def public_apply_to_gig(request, gig_id):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required to apply."}, status=status.HTTP_403_FORBIDDEN)
    try:
        gig = Gig.objects.select_related("employer__profile").get(
            pk=gig_id,
            status="open",
            employer__profile__role="employer",
            employer__profile__verification_status="approved",
        )
    except Gig.DoesNotExist:
        return Response({"detail": "This job is not open for applications."}, status=status.HTTP_404_NOT_FOUND)
    if gig.employer_id == request.user.pk:
        return Response({"detail": "You cannot apply to your own job."}, status=status.HTTP_400_BAD_REQUEST)
    application, created = Application.objects.get_or_create(
        gig=gig,
        applicant=request.user,
        defaults={"cover_note": str(request.data.get("cover_note", "")).strip()[:5000]},
    )
    if not created:
        return Response({"detail": "You already applied to this job."}, status=status.HTTP_409_CONFLICT)
    GigInvitation.objects.filter(gig=gig, applicant=request.user, status="sent").update(status="applied")
    return Response({"id": application.pk, "status": application.status}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def job_seeker_applications(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    results = []
    for application in Application.objects.filter(applicant=request.user).select_related("gig", "gig__employer", "gig__employer__profile").prefetch_related("interview", "offer"):
        payload = {
            "id": application.pk,
            "job_title": application.gig.title,
            "company_name": application.gig.employer.profile.company_name,
            "status": application.status,
            "applied_at": timezone.localtime(application.applied_at).strftime("%d %b %Y"),
        }
        try:
            attendance = application.attendance
            payload["attendance_status"] = attendance.status
            payload["joined_at"] = timezone.localtime(attendance.joined_at).isoformat() if attendance.joined_at else None
        except Attendance.DoesNotExist:
            payload["attendance_status"] = "not_created"
            payload["joined_at"] = None
        try:
            interview = application.interview
            payload["interview"] = {"scheduled_at": timezone.localtime(interview.scheduled_at).isoformat(), "instructions": interview.instructions, "status": interview.status, "applicant_response": interview.applicant_response, "change_request": interview.change_request}
        except Interview.DoesNotExist:
            payload["interview"] = None
        try:
            offer = application.offer
            payload["offer"] = {"status": offer.status, "pay_amount": _format_money(offer.pay_amount), "pay_basis": offer.pay_basis, "details": offer.details}
        except JobOffer.DoesNotExist:
            payload["offer"] = None
        payload["hours_worked"] = _format_money(application.hours_worked)
        payload["completed_at"] = timezone.localtime(application.completed_at).isoformat() if application.completed_at else None
        try:
            review = application.review
            payload["review"] = {"rating": review.rating, "comment": review.comment}
        except Review.DoesNotExist:
            payload["review"] = None
        results.append(payload)
    return Response({"results": results})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def job_seeker_interview_response(request, application_id):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    action = str(request.data.get("action", "")).strip()
    if action not in {"accept", "request_change"}:
        return Response({"detail": "Choose accept or request a change."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        application = Application.objects.get(pk=application_id, applicant=request.user)
        interview = application.interview
    except Application.DoesNotExist:
        return Response({"detail": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
    except Interview.DoesNotExist:
        return Response({"detail": "No interview is scheduled."}, status=status.HTTP_404_NOT_FOUND)
    if interview.status != "scheduled":
        return Response({"detail": "This interview is no longer scheduled."}, status=status.HTTP_409_CONFLICT)
    if action == "request_change":
        reason = str(request.data.get("change_request", "")).strip()
        if len(reason) < 5:
            return Response({"detail": "Explain briefly what interview time change you need."}, status=status.HTTP_400_BAD_REQUEST)
        interview.applicant_response = "change_requested"
        interview.change_request = reason[:2000]
    else:
        interview.applicant_response = "accepted"
        interview.change_request = ""
    interview.save(update_fields=["applicant_response", "change_request", "updated_at"])
    return Response({"applicant_response": interview.applicant_response, "change_request": interview.change_request})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def job_seeker_work_passport(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    applications = Application.objects.filter(applicant=request.user, status="completed").select_related("gig", "gig__employer", "gig__employer__profile").prefetch_related("review")
    entries = []
    for application in applications:
        try:
            review = application.review
            feedback = {"rating": review.rating, "comment": review.comment}
        except Review.DoesNotExist:
            feedback = None
        entries.append({
            "application_id": application.pk,
            "job_title": application.gig.title,
            "company_name": application.gig.employer.profile.company_name or application.gig.employer.username,
            "completed_at": timezone.localtime(application.completed_at).strftime("%d %b %Y") if application.completed_at else "",
            "hours_worked": _format_money(application.hours_worked),
            "skills": application.gig.requirements,
            "verified_joining": application.attendance.status in {"joined", "present"},
            "feedback": feedback,
        })
    total_hours = sum((Decimal(entry["hours_worked"]) for entry in entries), Decimal("0"))
    return Response({"results": entries, "total_completed": len(entries), "total_hours": _format_money(total_hours)})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def job_seeker_review_company(request, application_id):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    try:
        application = Application.objects.select_related("gig", "gig__employer", "gig__employer__profile").get(pk=application_id, applicant=request.user, status="completed")
    except Application.DoesNotExist:
        return Response({"detail": "Only a completed job can be reviewed."}, status=status.HTTP_404_NOT_FOUND)
    try:
        rating = int(request.data.get("rating", 0))
    except (TypeError, ValueError):
        return Response({"detail": "Rating must be between 1 and 5."}, status=status.HTTP_400_BAD_REQUEST)
    comment = str(request.data.get("comment", "")).strip()
    if rating not in range(1, 6) or len(comment) < 10:
        return Response({"detail": "Choose a rating from 1 to 5 and write at least 10 characters."}, status=status.HTTP_400_BAD_REQUEST)
    if Review.objects.filter(application=application).exists():
        return Response({"detail": "Feedback has already been submitted for this job."}, status=status.HTTP_409_CONFLICT)
    company_name = application.gig.employer.profile.company_name or application.gig.employer.username
    review = Review.objects.create(
        reviewer_name=f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username,
        target_label=company_name,
        gig=application.gig,
        application=application,
        reviewer=request.user,
        target_user=application.gig.employer,
        rating=rating,
        comment=comment,
        status="visible",
    )
    return Response({"id": review.pk, "detail": "Company feedback submitted."}, status=status.HTTP_201_CREATED)


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def job_seeker_report(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    if request.method == "GET":
        rows = Report.objects.filter(reported_by=request.user).order_by("-created_at")
        return Response({"results": [
            {
                "id": r.pk,
                "target_type": r.get_target_type_display(),
                "target_label": r.target_label,
                "reason": r.reason,
                "status": r.status,
                "status_label": r.get_status_display(),
                "resolution_note": r.resolution_note,
                "created_at": timezone.localtime(r.created_at).strftime("%d %b %Y"),
            }
            for r in rows
        ]})
    reason = str(request.data.get("reason", "")).strip()
    if len(reason) < 10:
        return Response({"detail": "Please describe the concern in at least 10 characters."}, status=status.HTTP_400_BAD_REQUEST)
    gig_id = request.data.get("gig_id")
    company_id = request.data.get("company_id")
    gig = None
    company = None
    if gig_id:
        try:
            gig = Gig.objects.select_related("employer", "employer__profile").get(pk=gig_id)
            company = gig.employer
        except (Gig.DoesNotExist, TypeError, ValueError):
            return Response({"detail": "Job vacancy not found."}, status=status.HTTP_404_NOT_FOUND)
        target_type = "gig"
        target_label = gig.title
    elif company_id:
        try:
            company = User.objects.select_related("profile").get(pk=company_id, profile__role="employer")
        except (User.DoesNotExist, TypeError, ValueError):
            return Response({"detail": "Company not found."}, status=status.HTTP_404_NOT_FOUND)
        target_type = "user"
        target_label = company.profile.company_name or company.username
    else:
        return Response({"detail": "Choose a job or company to report."}, status=status.HTTP_400_BAD_REQUEST)
    report = Report.objects.create(
        reporter_name=f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username,
        reported_by=request.user,
        reported_user=company,
        target_type=target_type,
        target_label=target_label,
        gig=gig,
        reason=reason,
    )
    return Response({"id": report.pk, "detail": "Report sent to administrators."}, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def job_seeker_invitations(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    invitations = GigInvitation.objects.filter(applicant=request.user).select_related("gig", "gig__employer", "gig__employer__profile")
    return Response({"results": [
        {
            "id": invite.pk,
            "gig_id": invite.gig_id,
            "title": invite.gig.title,
            "company_name": invite.gig.employer.profile.company_name,
            "location": invite.gig.location,
            "pay_amount": _format_money(invite.gig.pay_amount),
            "pay_basis": invite.gig.pay_basis,
            "message": invite.message,
            "status": invite.status,
            "created_at": timezone.localtime(invite.created_at).strftime("%d %b %Y"),
        }
        for invite in invitations
    ]})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def job_seeker_invitation_action(request, invitation_id):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    try:
        invitation = GigInvitation.objects.select_related("gig", "gig__employer__profile").get(pk=invitation_id, applicant=request.user)
    except GigInvitation.DoesNotExist:
        return Response({"detail": "Invitation not found."}, status=status.HTTP_404_NOT_FOUND)
    action = str(request.data.get("action", "")).strip()
    if invitation.status != "sent":
        return Response({"detail": "This invitation has already been answered."}, status=status.HTTP_409_CONFLICT)
    if action == "decline":
        invitation.status = "declined"
        invitation.save(update_fields=["status"])
        return Response({"status": invitation.status})
    if action != "apply":
        return Response({"detail": "Choose apply or decline."}, status=status.HTTP_400_BAD_REQUEST)
    if invitation.gig.status != "open" or invitation.gig.employer.profile.verification_status != "approved":
        return Response({"detail": "This emergency job is no longer accepting applications."}, status=status.HTTP_400_BAD_REQUEST)
    application, _ = Application.objects.get_or_create(gig=invitation.gig, applicant=request.user)
    invitation.status = "applied"
    invitation.save(update_fields=["status"])
    return Response({"application_id": application.pk, "status": invitation.status}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def job_seeker_offer_response(request, application_id):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != "job_seeker":
        return Response({"detail": "A job seeker account is required."}, status=status.HTTP_403_FORBIDDEN)
    action = str(request.data.get("action", "")).strip()
    if action not in {"accept", "decline"}:
        return Response({"detail": "Choose accept or decline."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        with transaction.atomic():
            application = Application.objects.select_for_update().get(pk=application_id, applicant=request.user)
            offer = JobOffer.objects.select_for_update().get(application=application)
            if offer.status != "pending":
                return Response({"detail": "This offer has already been answered."}, status=status.HTTP_409_CONFLICT)
            offer.status = "accepted" if action == "accept" else "declined"
            offer.responded_at = timezone.now()
            offer.save(update_fields=["status", "responded_at"])
            application.status = "hired" if action == "accept" else "rejected"
            application.save(update_fields=["status", "updated_at"])
            if action == "accept":
                Attendance.objects.get_or_create(application=application, defaults={"status": "expected"})
    except Application.DoesNotExist:
        return Response({"detail": "Application not found."}, status=status.HTTP_404_NOT_FOUND)
    except JobOffer.DoesNotExist:
        return Response({"detail": "Offer not found."}, status=status.HTTP_404_NOT_FOUND)
    return Response({"application_status": application.status, "offer_status": offer.status})


@require_POST
def admin_logout_action(request):
    if request.user.is_authenticated:
        workspace = "admin console" if request.user.is_staff else "account workspace"
        _log_action(request.user, f"signed out of {workspace}", "session", request.user.pk, request.user.username)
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
                "reported_user": r.reported_user.username if r.reported_user else "",
                "reported_by": r.reported_by.username if r.reported_by else "",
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
