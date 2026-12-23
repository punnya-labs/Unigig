from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from dashboard.models import (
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
)

User = get_user_model()


class Command(BaseCommand):
    help = "Seed safe, clearly-labeled demo marketplace data into PostgreSQL (idempotent)."

    def handle(self, *args, **options):
        # Categories
        category_data = [
            ("Data Entry", "Spreadsheets, catalogs & records"),
            ("Part-Time Teaching", "Tutoring & student workshops"),
            ("Customer Support", "Chat, desk & phone support"),
            ("Delivery Jobs", "Local errands & parcel drops"),
            ("Office Assistant", "Admin & studio coordination"),
            ("Event Staff", "College fests, expos & check-in"),
        ]
        categories = {}
        for idx, (name, desc) in enumerate(category_data, start=1):
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={"slug": slugify(name), "description": desc, "sort_order": idx},
            )
            categories[name] = cat

        # Demo Job Seekers & Employers (non-login demo profiles with unusable password)
        seekers = [
            ("arjun_demo", "Arjun", "Menon", "arjun.demo@unigig.example", "+91 90000 10001"),
            ("meera_demo", "Meera", "Nair", "meera.demo@unigig.example", "+91 90000 10002"),
            ("rahul_demo", "Rahul", "Das", "rahul.demo@unigig.example", "+91 90000 10003"),
        ]
        for uname, first, last, email, phone in seekers:
            u, created = User.objects.get_or_create(
                username=uname, defaults={"first_name": first, "last_name": last, "email": email}
            )
            if created:
                u.set_unusable_password()
                u.save()
            UserProfile.objects.get_or_create(
                user=u,
                defaults={
                    "role": "job_seeker",
                    "phone": phone,
                    "verification_status": "approved",
                    "account_status": "active",
                },
            )

        employers_data = [
            ("greenleaf_demo", "Greenleaf Books", "books.demo@unigig.example", "+91 484 000 2001", "company", "MG Road, Kochi", "approved"),
            ("kochiexpo_demo", "Kochi Expo Services", "expo.demo@unigig.example", "+91 484 000 2002", "company", "Edappally, Kochi", "pending"),
            ("oatcrumb_demo", "Oat & Crumb Bakehouse", "bake.demo@unigig.example", "+91 484 000 2003", "company", "Panampilly Nagar, Kochi", "pending"),
            ("brightpath_demo", "BrightPath Study Centre", "tutor.demo@unigig.example", "+91 471 000 2004", "individual", "Trivandrum, Kerala", "approved"),
        ]
        employers = {}
        for uname, cname, email, phone, etype, addr, vstatus in employers_data:
            u, created = User.objects.get_or_create(
                username=uname, defaults={"first_name": cname, "email": email}
            )
            if created:
                u.set_unusable_password()
                u.save()
            UserProfile.objects.get_or_create(
                user=u,
                defaults={
                    "role": "employer",
                    "phone": phone,
                    "employer_type": etype,
                    "company_name": cname,
                    "company_address": addr,
                    "verification_status": vstatus,
                    "account_status": "active",
                },
            )
            employers[cname] = u

        # Gigs
        gigs_data = [
            ("Evening Data Entry Associate", "Greenleaf Books", "Data Entry", "part_time", "on_site", "Kochi, Kerala", "Mon–Fri, 5–8 PM", Decimal("180.00"), "per hour", "open", False),
            ("Math & Science Tutor (Grades 8–10)", "BrightPath Study Centre", "Part-Time Teaching", "part_time", "on_site", "Trivandrum, Kerala", "4 days/week, 6–8 PM", Decimal("300.00"), "per hour", "open", False),
            ("Same-Day Trade Fair Check-In Helper", "Kochi Expo Services", "Event Staff", "urgent", "on_site", "Edappally, Kochi", "Tomorrow, 8:30 AM–4:30 PM", Decimal("1400.00"), "per day", "pending_review", True),
            ("Evening Bakery Delivery Assistant", "Oat & Crumb Bakehouse", "Delivery Jobs", "urgent", "on_site", "Panampilly Nagar, Kochi", "Today, 5:30–9:30 PM", Decimal("700.00"), "per shift", "open", False),
            ("Weekend Support Executive", "Greenleaf Books", "Customer Support", "part_time", "remote", "Remote", "Sat–Sun, 10 AM–4 PM", Decimal("6500.00"), "per month", "paused", False),
        ]
        created_gigs = {}
        for title, cname, cat_name, gtype, mode, loc, timing, pay, basis, gstatus, flagged in gigs_data:
            g, _ = Gig.objects.get_or_create(
                title=title,
                employer=employers[cname],
                defaults={
                    "category": categories[cat_name],
                    "gig_type": gtype,
                    "work_mode": mode,
                    "location": loc,
                    "timing": timing,
                    "pay_amount": pay,
                    "pay_basis": basis,
                    "status": gstatus,
                    "is_flagged": flagged,
                    "description": "Sample demo listing seeded for Admin Console testing.",
                },
            )
            created_gigs[title] = g

        # Reports
        reports_data = [
            ("meera_demo", "gig", "Same-Day Trade Fair Check-In Helper", created_gigs["Same-Day Trade Fair Check-In Helper"], "Missing reporting contact name and exact hall number.", "open"),
            ("arjun_demo", "review", "Review #RV-1042", None, "Suspected off-platform spam link inside comment.", "investigating"),
        ]
        for reporter, ttype, tlabel, gig_obj, reason, rstatus in reports_data:
            Report.objects.get_or_create(
                target_label=tlabel,
                reporter_name=reporter,
                defaults={"target_type": ttype, "gig": gig_obj, "reason": reason, "status": rstatus},
            )

        # Transactions (sample demo ledger rows)
        tx_data = [
            ("UG-TX-1001", employers["Greenleaf Books"], created_gigs["Evening Data Entry Associate"], "payment", Decimal("1800.00"), Decimal("90.00"), "completed", "Sample completed weekly gig payment"),
            ("UG-TX-1002", employers["Kochi Expo Services"], created_gigs["Same-Day Trade Fair Check-In Helper"], "credit_purchase", Decimal("500.00"), Decimal("0.00"), "completed", "Emergency post credit pack (demo)"),
            ("UG-TX-1003", employers["Oat & Crumb Bakehouse"], created_gigs["Evening Bakery Delivery Assistant"], "payout", Decimal("700.00"), Decimal("35.00"), "pending", "Awaiting completion confirmation"),
            ("UG-TX-1004", employers["Greenleaf Books"], created_gigs["Weekend Support Executive"], "refund", Decimal("650.00"), Decimal("0.00"), "disputed", "Demo dispute exception awaiting review"),
        ]
        for ref, user_obj, gig_obj, ttype, gross, comm, tstatus, note in tx_data:
            Transaction.objects.get_or_create(
                reference_id=ref,
                defaults={
                    "user": user_obj,
                    "gig": gig_obj,
                    "tx_type": ttype,
                    "gross_amount": gross,
                    "commission_amount": comm,
                    "net_amount": gross - comm,
                    "currency": "INR",
                    "status": tstatus,
                    "note": note,
                },
            )

        if not AuditLog.objects.exists():
            AuditLog.objects.create(
                actor_name="system",
                action="seeded demo marketplace records",
                target_type="system",
                target_label="PostgreSQL jobfinder_db",
                reason="Initial demo dataset for Admin Dashboard milestone.",
            )

        # Update missing document labels on demo profiles
        UserProfile.objects.filter(role="job_seeker", document_label="").update(
            document_label="Student College ID", document_ref="Pending sample upload"
        )
        UserProfile.objects.filter(role="employer", document_label="").update(
            document_label="Business Registration Certificate", document_ref="Pending sample upload"
        )

        # Seed Reviews & Feedback
        Review.objects.get_or_create(
            reviewer_name="meera_demo",
            target_label="Greenleaf Books",
            defaults={
                "gig": created_gigs["Evening Data Entry Associate"],
                "rating": 5,
                "comment": "Clear work instructions and punctual hourly payment.",
                "status": "visible",
            },
        )
        Review.objects.get_or_create(
            reviewer_name="rahul_demo",
            target_label="Kochi Expo Services",
            defaults={
                "gig": created_gigs["Same-Day Trade Fair Check-In Helper"],
                "rating": 2,
                "comment": "Shift started late and reporting link looked suspicious — please verify.",
                "status": "flagged",
            },
        )

        # Seed Announcement
        Announcement.objects.get_or_create(
            title="Welcome to UNIGIG",
            defaults={
                "message": "Verified part-time student jobs and urgent emergency gigs are open now.",
                "audience": "all",
                "priority": "important",
                "is_active": True,
            },
        )

        # Seed AI Monitor baseline events (transparent decision-support records)
        if not AIMonitorEvent.objects.exists():
            AIMonitorEvent.objects.create(
                component="gig_matching",
                model_version="baseline-rules-v1.0",
                status="fallback",
                summary="Deterministic skill/location baseline active (external AI service not attached).",
                is_flagged=False,
                latency_ms=12,
            )
            AIMonitorEvent.objects.create(
                component="fraud_screening",
                model_version="baseline-rules-v1.0",
                status="healthy",
                summary="Flagged Same-Day Trade Fair Check-In Helper for manual admin contact verification.",
                is_flagged=True,
                latency_ms=28,
            )

        # Seed initial SecurityEvent
        if not SecurityEvent.objects.exists():
            SecurityEvent.objects.create(
                event_type="suspicious_gig",
                severity="medium",
                actor_label="system",
                ip_address="127.0.0.1",
                detail="Demo suspicious listing flagged for administrator review.",
            )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))
