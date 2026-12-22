# UniGig — Master Project & AI Agent Guide

> **Single source of truth for the UniGig project.**  
> This document is intended for all three developers, AI coding agents, reviewers, and future contributors. Read it before making architectural, product, database, UI, or workflow changes.

**Project:** UniGig  
**Product type:** Trust-first gig and short-term work marketplace  
**Initial market:** College students and local businesses in Kerala/India, with the platform open to all eligible job seekers  
**Initial platform:** Responsive web application  
**Future platforms:** Android and iOS applications  
**Team:** Three developers working from one shared repository  
**Starting state:** Greenfield project  
**Primary tools:** Visual Studio Code, GitHub  
**Status:** Requirements and architecture baseline; implementation decisions must be recorded in this file or linked project issues.

---

# 1. Product Vision

UniGig connects people who need work completed with people who can complete it. It supports three related needs:

1. **Urgent gigs:** Short-notice work that needs a quick response.
2. **Part-time and flexible jobs:** Local, recurring, shift-based, and time-bounded work.
3. **Skill-based projects:** Creative, technical, digital, and other project work.

UniGig is not intended to be only a conventional job board. It should support the complete gig lifecycle: discovery, matching, applications, screening, selection, interview, work instructions, attendance/check-in, completion, payment, feedback, and a verified record of work.

The product should launch with a campus-led approach, beginning with students and nearby businesses, while allowing freshers, experienced workers, and other job seekers to register. The platform should be designed so it can expand beyond the initial region without rebuilding its foundations.

## 1.1 Mission

Make short-term and flexible work easier to discover, easier to hire for, and safer to complete.

## 1.2 Vision

Build a trusted work marketplace where completed gigs become useful, verifiable career evidence through a feature called **Work Passport**.

## 1.3 Product principles

- **Trust before growth:** Verification, transparent gig details, reporting, and fair dispute handling are product requirements.
- **Clarity over complexity:** Users should understand the work, pay, location, timing, and expectations before applying or accepting.
- **Fair access:** The platform must not assume every job seeker is a college student.
- **Privacy by design:** Collect only necessary information, protect identity documents, and give users control over profile visibility.
- **Explainable AI:** AI can rank and recommend; it must not make opaque, irreversible decisions about people's opportunities.
- **Mobile-first responsiveness:** The first release is a responsive web app that works well on phones, tablets, and desktops.
- **Real product design:** Do not use generic AI-generated dashboard templates. Research real products, understand their interaction patterns, and create an original UniGig design system.
- **Build in verifiable increments:** Every feature must have acceptance criteria and tests.

---

# 2. Users, Roles, and Permissions

UniGig has three main account roles, plus platform-level support roles.

## 2.1 Job seeker

A job seeker may be a student, fresher, experienced worker, freelancer, or another person looking for paid work.

Capabilities:
- Register and authenticate.
- Create and edit a profile.
- Add skills, experience, education, availability, preferred work type, location, and expected pay.
- Upload a résumé and optional portfolio evidence.
- Browse, search, filter, save, and share gigs.
- Receive relevant gig alerts.
- Answer employer screening questions.
- Apply, withdraw an application when permitted, and track application status.
- Participate in in-app interviews when enabled.
- View gig briefs and work instructions after selection.
- Confirm arrival using a time-limited OTP workflow.
- Track active and completed gigs.
- View payment status and transaction history.
- Receive ratings and submit reviews after a gig.
- Build a Work Passport from verified completed work.
- Control Work Passport and profile visibility, including a private mode.
- Manage notification preferences, account settings, and privacy choices.
- Raise complaints and request support.

## 2.2 Employer

An employer may be:
- A registered company or organisation.
- A local business.
- An individual employer hiring for a legitimate task.

Employer capabilities:
- Register and create an employer profile.
- Select the appropriate employer type.
- Submit the verification information required for that type.
- Create, edit, preview, publish, pause, close, and manage gig posts.
- Specify gig type, category, skills, work scope, location, schedule, duration, budget/pay, number of openings, and required experience.
- Add screening questions and work requirements.
- Choose normal or emergency posting where eligible.
- Review applicants and AI-assisted rankings.
- Inspect candidate profiles and Work Passports according to visibility permissions.
- Shortlist, reject, select, and invite applicants to interviews.
- Send a gig brief to selected workers.
- Generate and validate check-in OTPs.
- Track gig attendance and completion status.
- Fund/pay for gigs through the configured payment provider.
- Review completed work and submit ratings.
- View hiring history, transactions, credits, subscriptions, and invoices/receipts.
- Report an issue and communicate with support.

## 2.3 Administrator

Administrators operate and protect the marketplace. Admin access must be role-based and must not be available through public registration.

Capabilities:
- View platform overview and operational metrics.
- Manage job seeker and employer accounts.
- Review verification submissions.
- Approve, reject, suspend, restrict, or reactivate accounts with recorded reasons.
- Manage categories, skills, gig posts, reports, complaints, and reviews.
- Monitor application, interview, selection, OTP, completion, and payment states.
- Manage credits, subscription plans, commission configuration, refunds, and transaction exceptions subject to permissions.
- View audit logs and security events.
- Manage content, system settings, notification templates, and feature flags.
- Review AI matching performance and flagged outcomes.
- Export permitted operational reports.

**Admin actions must be auditable.** Store the acting admin, action, target, timestamp, reason, and relevant before/after state. Do not allow an admin to silently alter financial records.

## 2.4 Support and specialist roles

The permission model should allow future roles such as:
- Verification reviewer.
- Finance operator.
- Content moderator.
- Support agent.
- Super administrator.

These roles are optional for the first release but the permission architecture should not assume every administrator has unrestricted access.

---

# 3. Core Product Scope

Build the product in phases. The first milestone is the Admin Module, but the repository and architecture must support the complete platform.

## 3.1 Account creation and authentication

- Email and/or phone-based registration; choose the exact authentication provider during implementation planning.
- Secure password hashing using a modern password-hashing algorithm such as Argon2id or bcrypt.
- Email/phone verification before sensitive actions.
- Login, logout, refresh/session handling, password reset, and account deactivation.
- Role-aware onboarding for job seekers and employers.
- Admin accounts created through a protected seed/invitation process, never open registration.
- Rate limiting and abuse protection for authentication endpoints.
- Avoid exposing whether an account exists in password-reset responses.
- Do not store plaintext passwords, OTPs, access tokens, or payment secrets.

## 3.2 Job seeker onboarding and profile

Collect only information needed to support discovery, verification, matching, and payment.

Suggested profile fields:
- Display name and profile photo (optional).
- Email and phone verification status.
- User type: student, fresher, experienced, freelancer, or other.
- Location and preferred travel radius.
- Languages.
- Education and institution (optional unless relevant to a gig).
- Skills and skill proficiency.
- Work experience and portfolio links.
- Résumé document.
- Availability and preferred schedule.
- Work preferences: local, remote, hybrid, shift, one-time, recurring.
- Expected pay range (optional).
- Profile visibility settings.

Users must be able to edit their profile and understand which fields are public, visible to employers, or private.

## 3.3 Employer onboarding and verification

Support two employer types with different verification paths.

**Registered business/company**
- Legal/business name.
- Business type and registration details where applicable.
- Business address and operating location.
- Official website or public business presence, if available.
- Authorised representative details.
- Supporting documents where required.
- Verification status, reviewer, decision, and reason.

**Individual employer**
- Identity and contact verification.
- Clear explanation of the work and relationship to the gig.
- Additional checks or restrictions for higher-risk categories.
- Manual review where automated checks are insufficient.

Do not claim that a business or person is legally verified merely because an email address or phone number was confirmed. Display the exact verification level.

## 3.4 Gig categories

Start with a predefined set and make categories manageable by admins.

Suggested initial categories:
- Technology and IT
- Design and creative
- Data entry and office support
- Marketing and social media
- Events and promotions
- Education and tutoring
- Retail and sales
- Hospitality and food service
- Delivery and logistics
- Home and local services
- Photography and media
- Research and campus tasks
- Other

Admins can add, edit, reorder, disable, and archive categories. Existing gigs must retain a safe reference if a category is later disabled. Category changes must be audited.

## 3.5 Gig creation and management

Every gig should have structured information:
- Title and clear description.
- Category and required skills.
- Gig type: urgent, one-time, part-time/shift, recurring, or skill-based project.
- Work mode: on-site, remote, or hybrid.
- Location, map/address details, and travel expectations where relevant.
- Start date, end date, shift timing, estimated duration, and application deadline.
- Number of openings.
- Pay amount or range, payment basis, and payment terms.
- Required experience and eligibility.
- Screening questions.
- Employer contact/communication rules.
- Safety notes, tools/materials, dress code, and other instructions.
- Cancellation and completion conditions.
- Visibility and publication status.

Gig states should be explicit, for example:
`DRAFT → PENDING_REVIEW (if required) → OPEN → PAUSED/CLOSED → IN_PROGRESS → COMPLETED`
A gig may also be `CANCELLED`, `EXPIRED`, or `DISPUTED`. Define allowed transitions centrally; never let the frontend invent state transitions.

Prevent duplicate submissions and double selection. Validate deadlines, pay, location, and required fields on the server.

## 3.6 Discovery, search, and alerts

- Search by keyword, category, skill, location, pay, date, work mode, and gig type.
- Filters must be combinable and reflected in shareable URLs where practical.
- Sorting: relevance, newest, pay, distance (when location permission is provided), and urgency.
- Saved gigs and recent searches.
- Pagination or cursor-based loading.
- Relevant notifications for matching gigs.
- Emergency gig alerts should respect user preferences and notification limits.
- Do not expose a user's precise location to employers before it is necessary and authorised.

## 3.7 Application and screening workflow

1. Job seeker opens a gig and reviews its full details.
2. Job seeker applies and answers any required screening questions.
3. Server validates eligibility and application deadline.
4. Application is stored with a clear status.
5. Employer sees the applicant and screening responses.
6. AI matching service may produce an explainable recommendation.
7. Employer reviews the application and makes the final decision.
8. Employer may shortlist, reject, invite to interview, or select the applicant.
9. Job seeker receives a notification for each meaningful status change.

Suggested application states:
`SUBMITTED`, `UNDER_REVIEW`, `SHORTLISTED`, `INTERVIEW_INVITED`, `SELECTED`, `REJECTED`, `WITHDRAWN`, `EXPIRED`.

Only the employer (or authorised platform staff in a documented support case) can make the final hiring decision. AI must not automatically reject a candidate.

## 3.8 In-app interviews

The proposal identifies in-app interviews and Jitsi Meet as a possible integration.

- Treat video interview as an optional feature, not a blocker for the first working prototype.
- Create an interview record with participants, schedule, status, and meeting reference.
- Generate meeting access securely and only for invited participants.
- Do not expose permanent meeting credentials in public gig data.
- Provide a fallback interview method if video service is unavailable.
- Record only necessary metadata; do not record calls by default.
- Any recording requires explicit consent and a clear retention policy.

## 3.9 Gig brief and work completion

After selection, provide a gig brief containing:
- Confirmed scope and deliverables.
- Time and location.
- Employer instructions.
- Contact/support route.
- Pay and payment terms.
- Safety requirements.
- Cancellation and dispute guidance.

The brief should be versioned or snapshotted so later edits to the original gig do not silently change an accepted agreement.

## 3.10 OTP check-in and attendance

- Generate a cryptographically secure, short-lived OTP for the relevant gig assignment.
- Store only a secure hash of the OTP.
- Bind the OTP to the gig, selected worker, and permitted check-in window.
- Apply attempt limits, expiry, replay protection, and rate limits.
- Do not use a static OTP or a single shared OTP for all workers.
- Record successful check-in with timestamp and actor.
- Do not treat check-in alone as proof that the work was completed.
- Provide a documented exception flow for connectivity problems or legitimate attendance disputes.
- Admins can inspect status and audit records, but should not be able to forge check-ins.

## 3.11 Completion, reviews, and disputes

- Employer marks work submitted/completed or requests correction according to the gig terms.
- Worker can confirm completion or raise a dispute.
- Payment release follows the configured payment-provider workflow and applicable rules.
- Both sides may submit a review after the eligible completion state.
- Prevent duplicate reviews and retaliatory review editing.
- Provide report/appeal workflows and an admin resolution record.
- Never delete a financial or dispute audit trail as a routine moderation action.

## 3.12 Work Passport

Work Passport is a portable record of verified work completed through UniGig.

Potential content:
- Completed gigs.
- Skills demonstrated.
- Verified hours or duration, where reliable.
- Employer feedback and ratings.
- Work categories.
- Completion dates.
- Evidence or portfolio attachments, where permitted.
- Badges and milestones.
- Verification status of each record.

Privacy requirements:
- Provide public, private, and (if feasible) share-by-link visibility.
- Private means not discoverable or viewable by other users unless the owner explicitly shares it or a permitted workflow requires limited access.
- Allow the user to preview what an employer can see.
- Allow revocation of share links.
- Do not expose phone number, email, identity documents, private address, or internal admin notes.
- A private Work Passport must not be used as a reason to penalise a user in AI matching.
- Clarify the difference between a platform-verified gig and a user-entered external experience.

## 3.13 Credits, subscriptions, and revenue

The business proposal includes three revenue streams:
1. Credit-based pay-per-use features.
2. Premium subscriptions.
3. Commission on completed gigs.

Implement them with explicit records and transparent pricing. Do not hard-code prices throughout the codebase.

**Credits**
- Users or employers may purchase credits.
- Credit balance is derived from an immutable ledger, not a manually editable number.
- Credit transactions include purchase, spend, refund, expiry (if applicable), and adjustment.
- Admin adjustments require permission, reason, and audit record.
- Possible paid actions: emergency post, listing boost, AI résumé analysis, and other clearly described premium tools.
- Show the cost before confirming an action.
- Prevent duplicate charges with idempotency keys.

**Subscriptions**
- Separate employer and job seeker plans if product research and pricing justify them.
- Plan data should include name, price, billing period, included benefits, limits, and active status.
- Subscription states: trial (if offered), active, past due, cancelled, expired.
- Entitlements must be checked on the server.
- Clearly explain auto-renewal and cancellation terms before payment.
- Do not implement recurring billing without a payment provider that supports it and appropriate user consent.

**Commission**
- Commission must be calculated from a configurable policy.
- Store gross amount, commission rate/amount, taxes/fees where applicable, and net amount separately.
- Show the calculation to the employer and worker before acceptance.
- Do not invent a commission percentage; it must be configured after the team confirms the business policy.
- Refunds, cancellations, failed payouts, and disputes need explicit states and reconciliation.

**Payments**
- Integrate through a licensed payment gateway/provider appropriate for India.
- Never store card details or UPI PINs.
- Use provider-hosted checkout/tokenisation where possible.
- Verify payment webhooks server-to-server, validate signatures, and make webhook processing idempotent.
- Do not mark a transaction paid based only on a frontend redirect.
- Separate payment intent/order, provider transaction, ledger entry, commission, refund, and payout records.
- Treat escrow/holding funds or delayed payout as a regulated/payment-provider-dependent capability. Do not describe UniGig as providing escrow unless the provider and legal review explicitly support it.
- Before production launch, obtain appropriate legal, tax, consumer-protection, privacy, and payment compliance review for India.

## 3.14 Notifications

Support in-app notifications first; add email/SMS/push through providers as needed.

Events may include:
- Account verification and security alerts.
- New matching gigs.
- Application status changes.
- Interview invitations and reminders.
- Gig brief updates.
- Check-in confirmation.
- Completion and payment status.
- Subscription/credit events.
- Reports, disputes, and admin decisions.

Users need notification preferences. Emergency notifications must not become spam. Keep delivery status and provider response for operational debugging without logging secrets.

---

# 4. AI and Matching

AI is a recommendation and decision-support system. It is not the hiring authority.

## 4.1 Intended capabilities

- Parse résumé text into structured skills and experience with user consent.
- Extract gig requirements and skills from a post.
- Rank applicants against gig requirements.
- Recommend gigs to job seekers.
- Suggest improvements to incomplete profiles or résumés.
- Explain why a candidate or gig is recommended.
- Detect incomplete, suspicious, or inconsistent listing content for human review.

## 4.2 Matching inputs

Potential features:
- Required skill overlap.
- Relevant experience.
- Screening-question responses.
- Availability and schedule fit.
- Location/travel fit when explicitly provided.
- Work mode preference.
- Pay expectation compatibility.
- Relevant verified Work Passport evidence.
- Employer-defined eligibility criteria.

Do not use protected characteristics or proxies for them. Do not infer sensitive attributes. Do not use private Work Passport data without permission.

## 4.3 Matching approach

Begin with a transparent baseline before adding complex models:
1. Validate mandatory eligibility constraints.
2. Calculate weighted skill and experience relevance.
3. Include availability, location, and pay compatibility where relevant.
4. Return a score plus factor-level explanation.
5. Let employers review the underlying application.
6. Track outcomes and monitor for unfair effects.

The advanced target can include NLP-based semantic matching and a trained ranking model once enough high-quality, consented data exists. Do not claim model accuracy without a measured evaluation dataset.

## 4.4 AI safeguards

- AI recommendations must be labelled as recommendations.
- No automatic final selection or rejection.
- Show meaningful explanations, not fabricated reasons.
- Provide a route to report an incorrect recommendation.
- Keep model version, input feature version, score, and timestamp for reproducibility, while minimising retained personal data.
- Do not send identity documents or unnecessary personal data to external AI services.
- Obtain consent before résumé processing or third-party AI processing.
- Define retention and deletion rules for prompts, extracted text, embeddings, and model logs.
- Evaluate ranking quality across user groups where legally and ethically appropriate.
- Include a non-AI fallback if the AI service is unavailable.
- AI provider keys must remain on the backend and be stored as environment secrets.

## 4.5 Suggested implementation

Use Python for AI services and model development. Keep AI behind a well-defined internal service/API so the main backend can operate even if the AI component is down. The proposal mentions Python, NLP, spaCy, and Groq; these may be used where appropriate, but external services must be replaceable and privacy-reviewed.

---

# 5. Technical Architecture

## 5.1 Recommended baseline

Use a modular architecture with one primary backend. Avoid maintaining two competing systems for the same business logic.

| Layer | Recommended technology | Responsibility |
|---|---|---|
| Web frontend | React + TypeScript | User, employer, and admin interfaces |
| Styling | Tailwind CSS + UniGig design tokens/components | Responsive, consistent UI |
| Primary backend | Python Django + Django REST Framework | Authentication, permissions, business rules, APIs |
| Database | PostgreSQL | Relational system of record |
| Background jobs | Celery + Redis (when required) | Notifications, scheduled jobs, long-running tasks |
| File storage | S3-compatible private object storage | Résumés, verification documents, permitted attachments |
| Realtime/notifications | Django channels or managed service only where needed | Realtime updates; do not add prematurely |
| AI service | Python, spaCy, model/service adapter | Parsing, matching, recommendations |
| Video interviews | Jitsi integration, optional | Scheduled interviews |
| Payments | Licensed gateway/provider for India | Checkout, webhook, refund/payout workflow |
| Source control | Git + GitHub | Collaboration, reviews, releases |
| API testing | Postman or Bruno | API validation and collections |
| Deployment | Docker for repeatable local/prod environments; hosting selected later | Build and deployment consistency |

**Architecture decision:** Django REST Framework is the primary backend. Do not introduce Node.js/Express as a second backend unless a documented technical requirement justifies a separate service. If a separate service is introduced, define ownership, API contract, authentication, data boundaries, deployment, and failure behaviour first.

Use PostgreSQL as the authoritative data store. Firebase Cloud Messaging may be used later for mobile push notifications; it is not a substitute for the core database.

## 5.2 High-level structure

```text
Browser (Job Seeker / Employer / Admin)
                |
          React + TypeScript
                |
          HTTPS REST API
                |
       Django + DRF (Core API)
        /       |        \
 PostgreSQL  Redis/Celery  Private Storage
                |
        Background Workers
                |
       External Integrations
       - Payment provider
       - Email/SMS provider
       - Jitsi (optional)
       - Weather/location APIs only if justified
                |
       Python AI service/module
       - Resume parsing
       - Skill extraction
       - Matching and ranking
```

External integrations must be accessed through adapters so providers can be replaced without rewriting core business logic.

## 5.3 Suggested repository layout

```text
unigig/
├── AGENT.md
├── README.md
├── .gitignore
├── .editorconfig
├── .env.example
├── docker-compose.yml
├── docs/
│   ├── architecture/
│   ├── api/
│   ├── database/
│   ├── decisions/
│   ├── security/
│   └── research/
├── frontend/
│   ├── public/
│   └── src/
│       ├── app/
│       ├── assets/
│       ├── components/
│       ├── features/
│       │   ├── auth/
│       │   ├── job-seeker/
│       │   ├── employer/
│       │   ├── gigs/
│       │   ├── applications/
│       │   ├── work-passport/
│       │   ├── payments/
│       │   └── admin/
│       ├── hooks/
│       ├── lib/
│       ├── routes/
│       ├── services/
│       ├── styles/
│       └── types/
├── backend/
│   ├── manage.py
│   ├── config/
│   ├── apps/
│   │   ├── accounts/
│   │   ├── employers/
│   │   ├── verification/
│   │   ├── categories/
│   │   ├── gigs/
│   │   ├── applications/
│   │   ├── interviews/
│   │   ├── attendance/
│   │   ├── work_passport/
│   │   ├── reviews/
│   │   ├── reports/
│   │   ├── payments/
│   │   ├── credits/
│   │   ├── subscriptions/
│   │   ├── notifications/
│   │   ├── analytics/
│   │   └── audit/
│   └── tests/
├── ai/
│   ├── matching/
│   ├── resume_parser/
│   ├── evaluation/
│   └── tests/
├── infra/
└── scripts/
```

This is a target structure, not a requirement to create empty folders immediately. Keep modules cohesive and avoid premature microservices.

## 5.4 API conventions

- Use versioned routes, e.g. `/api/v1/...`.
- Use consistent JSON response shapes and HTTP status codes.
- Validate all input on the server.
- Use pagination for collections.
- Apply filtering and sorting through documented parameters.
- Return stable machine-readable error codes and useful human-readable messages.
- Do not expose database models directly as public contracts.
- Enforce permissions on every protected endpoint.
- Use idempotency for payment, credit, application submission, and other retry-sensitive operations.
- Document APIs using OpenAPI/Swagger.
- Never trust role, price, commission, ownership, or status values supplied by the browser.

---

# 6. Database Design Baseline

The final schema must be designed with migrations and reviewed before implementation. The following entities establish the expected domain; they are not a substitute for a proper ER diagram and constraints.

## 6.1 Main entities

- `User`: identity, authentication reference, account state, role relationships.
- `JobSeekerProfile`: job-seeker-specific details and preferences.
- `EmployerProfile`: employer type and public business profile.
- `VerificationSubmission`: verification type, secure document references, status, reviewer, decision reason.
- `Category`: parent/child category, slug, active status, sort order.
- `Skill`: canonical skill names and aliases.
- `UserSkill`: user, skill, proficiency/evidence.
- `Gig`: structured gig details, employer, category, pay, schedule, location, and lifecycle state.
- `GigSkill`: required/preferred skills and importance.
- `Application`: job seeker, gig, answers, status, timestamps.
- `ScreeningQuestion` and `ScreeningAnswer`.
- `Interview`: participants, schedule, status, secure meeting reference.
- `GigAssignment`: selected worker, agreed gig snapshot, current state.
- `GigBrief`: versioned instructions and agreed terms.
- `CheckInOTP`: hashed OTP, expiry, attempt count, status, assignment binding.
- `AttendanceEvent`: check-in/out events and audit metadata.
- `CompletionRecord`: completion state, evidence references, confirmation.
- `Review`: reviewer, reviewee, gig, rating, text, visibility/moderation state.
- `Report` / `Dispute`: reporter, target, reason, evidence, status, resolution.
- `WorkPassportEntry`: verified gig and displayed evidence.
- `CreditAccount` and immutable `CreditLedgerEntry`.
- `SubscriptionPlan`, `Subscription`, `SubscriptionEvent`.
- `PaymentOrder`, `PaymentTransaction`, `CommissionRecord`, `Refund`, `Payout`.
- `Notification` and `NotificationPreference`.
- `AuditLog`.
- `AdminRole` / `Permission` or an equivalent permission framework.
- `AIRecommendation` / `MatchingRun` with model and feature version.

## 6.2 Data rules

- Use UUIDs or another consistent non-guessable public identifier strategy.
- Use foreign keys and database constraints for ownership and relationships.
- Use decimal/numeric fields for money; never floating-point arithmetic for financial values.
- Store timestamps in UTC and render in the user's local timezone.
- Keep currency explicit (initially INR unless the product decision changes).
- Use soft deletion only where justified; financial, security, and audit records need retention rules.
- Encrypt sensitive documents at rest through the storage provider and restrict access through short-lived signed URLs.
- Never store identity documents in public web directories.
- Avoid duplicating balances; derive them from ledgers or maintain a carefully reconciled cached balance.
- Index frequently searched fields and foreign keys; add full-text/search infrastructure only when needed.
- Define data retention and account deletion behaviour before production.

---

# 7. Admin Module — First Development Milestone

All three developers begin with the Admin Module. The work is divided into three focus areas for coordination, but the repository, code review, and overall understanding are shared. These are temporary task leads, not permanent ownership boundaries.

## 7.1 Admin area A — User and Employer Management

Features:
- Admin user list with search, filters, pagination, and status.
- Job seeker detail view.
- Employer detail view.
- Company/individual employer distinction.
- Verification queue and document review.
- Approve/reject with mandatory reason.
- Suspend/reactivate with reason and optional duration.
- Account history and related reports.
- Safe document preview through authorised, expiring access.
- Admin action audit history.

Acceptance criteria:
- Only authorised admins can access the module.
- Search/filter/pagination work server-side.
- Every decision is persisted and audited.
- Rejection/suspension requires a reason.
- Users receive an appropriate notification.
- Private documents are never exposed through public URLs.
- UI distinguishes contact verification from business/identity verification.

## 7.2 Admin area B — Gig and Platform Management

Features:
- Gig listing with filters for status, category, employer, date, and urgency.
- Gig detail and lifecycle view.
- Review/flag suspicious or incomplete posts.
- Pause, close, or remove a gig with reason and audit event.
- Category and skill management.
- Report/complaint queue.
- Review moderation.
- Application and assignment overview.
- Interview and OTP check-in status monitoring.
- Completion and dispute status overview.

Acceptance criteria:
- Admin actions use backend-authorised transitions.
- A gig cannot be silently altered after selection in a way that changes agreed terms.
- Moderation actions retain history.
- Reports have clear statuses, assignee, timestamps, and resolution notes.
- Admins can inspect OTP status but cannot retrieve plaintext OTPs.

## 7.3 Admin area C — Finance and Analytics

Features:
- Transaction overview with filters and detail.
- Payment provider reference and reconciliation state.
- Commission calculation display.
- Credit ledger and adjustments.
- Subscription plan and subscription status overview.
- Refund and payout exception views (subject to provider capabilities).
- Platform activity analytics.
- Revenue and transaction summaries.
- Export permitted reports.

Acceptance criteria:
- Financial data is read from authoritative backend records.
- No direct editing of transaction amounts.
- Credit adjustments require a reason, permission, and immutable ledger entry.
- All totals use decimal arithmetic and explicit currency.
- Failed, pending, refunded, disputed, and completed states are distinct.
- Analytics definitions are documented; totals must be reproducible.

## 7.4 Shared admin shell

Build shared elements:
- Admin login and access guard.
- Sidebar/top navigation.
- Dashboard overview.
- Search and filter patterns.
- Data table component.
- Status badges.
- Detail panels.
- Confirmation dialogs for destructive actions.
- Toast/notification pattern.
- Empty, loading, error, and permission-denied states.
- Responsive layout.
- Audit trail component.

Do not create three unrelated dashboards. Use one admin design system and consistent interaction patterns.

---

# 8. Design and UX Direction

UniGig must look and behave like a real, carefully designed marketplace—not a generic generated admin template.

## 8.1 Reference research

Study the following official products for interaction patterns. Do not copy their branding, text, layouts, or proprietary assets.

- **Upwork:** gig lifecycle, profile evidence, proposals, contracts, and payment communication. Official workflow material describes profile creation, job search, proposals, contract, work completion, and payment. See [Upwork work marketplace](https://www.upwork.com/work) and [Upwork freelancer workflow](https://www.upwork.com/i/how-it-works/freelancer/).
- **Wellfound:** candidate profile, matching, direct applications, and visibility/privacy controls. See [Wellfound candidate overview](https://wellfound.com/candidates/overview/).
- **Indeed India:** conventional job search and employer posting patterns, including screening questions and hiring tools. See [Indeed India employer resources](https://in.indeed.com/hire/resources/howtohub/faq?cc=IN&hl=en).
- **Taskrabbit:** local task discovery, upfront details, reviews, and trust cues. See [Taskrabbit how it works](https://www.taskrabbit.com/how-it-works).

Before finalising screens, inspect current live pages and record observations in `docs/research/design-references.md`:
- Navigation and information hierarchy.
- Search and filter behaviour.
- Listing-card content and density.
- Profile structure.
- Application/posting steps.
- Trust and verification cues.
- Responsive behaviour.
- Empty/error/loading states.
- Accessibility and keyboard interactions.

Do not assume a competitor's feature or policy is suitable for UniGig. Record what is useful, what should be avoided, and how UniGig's implementation will differ.

## 8.2 Visual identity

Create an original design system with:
- A distinctive UniGig wordmark/mark (do not use copied logos).
- A restrained palette with accessible contrast.
- A consistent typography scale.
- Spacing, radius, border, elevation, and motion tokens.
- Clear visual hierarchy between urgent gigs, standard gigs, and verified employers.
- Consistent icon style; use a maintained icon library rather than emoji as interface icons.
- Realistic sample content during development, clearly marked as demo data.

Avoid:
- The same purple/blue gradient hero used by generic AI templates.
- Excessive glassmorphism, glowing borders, oversized rounded cards, and decorative blobs.
- Unnecessary charts on every screen.
- Fake testimonials, fake user counts, fake reviews, or fabricated company logos.
- Random stock images used only to fill space.
- Tiny low-contrast text and inaccessible colour combinations.
- Copying competitor layouts pixel-for-pixel.

## 8.3 UX requirements

Every major screen must include:
- Loading state.
- Empty state with a useful next action.
- Error state with recovery guidance.
- Permission/verification state where relevant.
- Responsive layout.
- Keyboard navigation and visible focus.
- Form labels and validation messages.
- Confirmation for destructive or financial actions.
- Clear success feedback.

Use semantic HTML and accessible components. Target WCAG 2.2 AA where practical. Do not communicate status by colour alone.

---

# 9. Security, Privacy, and Trust

Security is a design requirement, not a final polishing task.

## 9.1 Authentication and authorisation

- Use a maintained authentication approach.
- Hash passwords with Argon2id or bcrypt.
- Use secure, HttpOnly, SameSite cookies for browser sessions where feasible; carefully assess token storage if using JWT.
- Rotate/expire refresh credentials and support revocation.
- Enforce role-based and object-level permissions on the backend.
- Verify ownership on every gig, application, profile, document, and transaction operation.
- Protect admin routes and require stronger controls for privileged actions.
- Add rate limits to login, OTP, password reset, application, and payment endpoints.

## 9.2 Application security

- HTTPS only in production.
- CSRF protection where cookie authentication is used.
- CORS allowlist; never use wildcard origins with credentials.
- Input validation and output encoding.
- ORM parameterisation; do not build raw SQL from user input.
- Upload size/type validation and malware scanning where available.
- Store files privately and serve through authorised temporary URLs.
- Secure headers and content security policy.
- Dependency scanning and regular updates.
- Secrets in environment variables/secret manager, never committed.
- Safe error responses; do not expose stack traces in production.
- Audit sensitive admin and financial actions.

## 9.3 Privacy

- Collect the minimum personal data needed.
- Explain why each sensitive field is required.
- Separate public profile data from private identity/verification data.
- Give users control over Work Passport visibility.
- Do not expose private location or contact information in public gig responses.
- Obtain consent for résumé parsing and external AI processing.
- Define retention, export, correction, and deletion workflows.
- Do not use user data to train external models unless there is explicit, informed consent and a reviewed policy.
- Provide a privacy notice and terms before public launch.

## 9.4 Trust and safety

- Verification levels must be accurately labelled.
- Provide report/block/support flows.
- Flag suspicious posts and repeated abuse patterns for human review.
- Establish policies for prohibited work, unsafe work, discrimination, harassment, and misleading pay.
- Require transparent pay and task scope.
- Keep a dispute process and preserve evidence according to a defined retention policy.
- Do not promise background checks or guarantees unless actually performed.

---

# 10. GitHub Collaboration — Three Developers

All three developers collaborate on the whole project. The three admin areas are initial focus areas only. After the admin milestone, tasks are assigned by feature and sprint capacity; no developer permanently owns only one user role or module.

## 10.1 Repository rules

- One shared GitHub repository.
- Protect `main`; no direct pushes to `main`.
- Use feature branches.
- Every change goes through a pull request.
- At least one teammate reviews each PR; sensitive auth/payment/security changes should receive two reviews where possible.
- Require CI checks before merge.
- Keep PRs small and focused.
- Do not commit `.env`, credentials, private documents, database dumps, or generated secrets.
- Keep `.env.example` updated with variable names and safe placeholder values.
- Do not commit build outputs, virtual environments, `node_modules`, or local IDE secrets.

Branch naming:
- `feat/<short-feature>`
- `fix/<short-description>`
- `docs/<short-description>`
- `refactor/<short-description>`
- `test/<short-description>`
- `chore/<short-description>`

Commit convention:
- `feat: add employer verification queue`
- `fix: prevent duplicate gig applications`
- `docs: document payment webhook flow`
- `test: cover admin permission checks`
- `refactor: isolate matching service`

## 10.2 Issues and task assignment

Each GitHub issue should include:
- Goal and user value.
- Scope and out-of-scope items.
- Relevant screen/API/data model.
- Acceptance criteria.
- Dependencies.
- Security/privacy considerations.
- Test requirements.
- Assigned developer and reviewer.

Use GitHub Projects for a shared backlog and board:
`Backlog → Ready → In Progress → Review → QA → Done`

Do not assign work only by broad labels such as “frontend” or “backend.” Assign an end-to-end deliverable where practical.

## 10.3 Pull request checklist

- [ ] Requirement and acceptance criteria satisfied.
- [ ] No unrelated changes.
- [ ] UI handles loading, empty, error, and success states.
- [ ] API validates input and enforces permissions.
- [ ] Tests added or updated.
- [ ] No secrets or sensitive data committed.
- [ ] Database migrations reviewed.
- [ ] Accessibility and responsive behaviour checked.
- [ ] API/docs updated.
- [ ] Screenshots or short recording attached for UI changes.
- [ ] Reviewer feedback resolved.

## 10.4 Collaboration practices

- Agree on API contracts and data ownership before parallel implementation.
- Use shared TypeScript types generated from or aligned with OpenAPI where practical.
- Do not have two developers edit the same core file independently without coordination.
- Rebase or merge from the integration branch regularly.
- Resolve conflicts deliberately; do not blindly accept one side.
- Keep decisions in `docs/decisions/` using short Architecture Decision Records (ADRs).
- A developer may lead a feature, but another teammate should understand and review it.
- Pair on complex authentication, payment, and data migration work.

---

# 11. Development Roadmap

The team starts from zero. Deliver a working vertical slice at every stage.

## Phase 0 — Foundation

- Create GitHub repository and protect `main`.
- Add this `AGENT.md`, README, `.gitignore`, `.editorconfig`, and `.env.example`.
- Agree on package/runtime versions and lockfiles.
- Bootstrap React/TypeScript/Tailwind frontend.
- Bootstrap Django/DRF backend.
- Configure PostgreSQL and local development environment.
- Add formatting, linting, type checks, and test commands.
- Configure CI for frontend and backend.
- Write initial architecture and database diagrams.
- Create design research notes and UniGig design tokens.

**Exit criteria:** Every developer can clone the repository, run the frontend/backend locally, run tests, and open a reviewed PR.

## Phase 1 — Admin foundation and operations

- Implement admin authentication and permissions.
- Build shared admin shell.
- Implement user/employer list and detail views.
- Implement verification queue and decision audit.
- Implement gig/category/report/review management.
- Implement finance/credit/subscription/analytics read views.
- Add audit log and admin activity history.
- Seed safe demo data for development.
- Add automated permission and workflow tests.

**Exit criteria:** An authorised admin can manage accounts, verification, gigs, reports, and inspect financial/operational records without direct database edits.

## Phase 2 — Job seeker and employer core

- Registration/login and role-aware onboarding.
- Job seeker profiles and employer profiles.
- Employer verification workflows.
- Category and skill catalogue.
- Gig create/edit/publish/close lifecycle.
- Gig search, filters, saved gigs.
- Application and screening questions.
- Employer applicant management.
- Notifications for core lifecycle events.

**Exit criteria:** A demo employer can publish a gig and a demo job seeker can discover and apply to it; the employer can review and update the application status.

## Phase 3 — Selection and work lifecycle

- Shortlisting and selection.
- Optional interview scheduling/integration.
- Versioned gig brief.
- Secure OTP check-in.
- Attendance records.
- Completion confirmation.
- Reviews and reports/disputes.
- Work Passport entries from verified completed gigs.

**Exit criteria:** A complete test gig can move from application to selection, check-in, completion, review, and Work Passport record.

## Phase 4 — AI, credits, subscriptions, and payments

- Baseline explainable matching.
- Résumé parsing with consent.
- AI recommendation evaluation and monitoring.
- Credit ledger and purchase flow.
- Subscription plans and entitlement checks.
- Payment provider integration in sandbox.
- Webhook verification and idempotency.
- Commission calculations and transaction reconciliation.
- Refund/payout exception handling according to provider support.

**Exit criteria:** AI recommendations are explainable and non-authoritative; sandbox payment flows are reconciled and tested; no production funds are handled until compliance and provider review are complete.

## Phase 5 — QA, security, and pilot

- Functional, integration, and end-to-end testing.
- Permission and object-ownership testing.
- Security review and dependency scanning.
- Accessibility and responsive testing.
- Load/performance checks for expected pilot traffic.
- Backup and restore test.
- Error monitoring and audit review.
- Terms, privacy policy, prohibited-work policy, support process.
- Campus/local-business pilot and feedback cycle.

**Exit criteria:** No unresolved critical/high security issue; core flows work on target browsers/devices; support and incident processes are documented.

## Phase 6 — Public launch and expansion

- Production deployment and monitoring.
- Controlled onboarding.
- Measure conversion, time-to-hire, gig completion, disputes, and repeat use.
- Improve matching from measured outcomes.
- Add mobile apps only after responsive web usage and product needs justify them.
- Consider additional regions, languages, and integrations after the initial market is validated.

---

# 12. Testing Strategy

## 12.1 Frontend

- Component tests for shared UI and critical forms.
- Route and role-guard tests.
- Form validation tests.
- Responsive checks at phone, tablet, and desktop widths.
- Accessibility checks for keyboard, focus, labels, and contrast.
- End-to-end tests for registration, gig posting, application, admin review, and payment sandbox flow.

## 12.2 Backend

- Unit tests for domain services and state transitions.
- API tests for validation, permissions, filtering, and pagination.
- Object-level access tests to prevent IDOR.
- Tests for duplicate applications and idempotent requests.
- Tests for OTP expiry, replay, rate limiting, and attempt limits.
- Tests for payment webhook signatures and duplicate webhook delivery.
- Ledger and commission calculation tests.
- Migration tests and database constraint checks.

## 12.3 AI

- Fixed evaluation dataset with consented or synthetic examples.
- Precision/recall or ranking metrics suitable for the task.
- Baseline comparison.
- Error analysis and fairness review.
- Tests for missing, malformed, or adversarial input.
- Fallback tests when the AI service is unavailable.
- Versioned model and feature configuration.

Never use fabricated metrics in reports or presentations.

---

# 13. Analytics and Success Measures

Define every metric before displaying it in an admin dashboard.

Potential measures:
- Registered and verified job seekers.
- Registered and verified employers.
- Active gigs by category and location.
- Application-to-shortlist rate.
- Time from gig publication to first qualified application.
- Time to selection.
- Gig completion rate.
- Cancellation and dispute rate.
- Payment success and failure rate.
- Repeat employer rate.
- Work Passport completion records.
- AI recommendation acceptance and outcome quality.
- Credit and subscription conversion.

Do not optimise only for application volume. A healthy marketplace needs completed, fairly paid gigs and repeat trust.

---

# 14. Configuration and Environment

Maintain `.env.example` with documented variable names, never real secrets.

Likely configuration groups:
- Django secret and allowed hosts.
- Database connection.
- Redis/broker.
- CORS and frontend origin.
- Email/SMS provider.
- Private object storage.
- Payment provider sandbox credentials.
- AI provider credentials.
- Jitsi configuration if enabled.
- Logging/monitoring.

Rules:
- Use separate local, test, staging, and production settings.
- Never use production credentials locally.
- Never commit secrets.
- Fail safely when a required production secret is missing.
- Use sandbox payment credentials during development.
- Document setup commands in README and keep them current.

---

# 15. Definition of Done

A feature is not complete merely because the happy path works.

A feature is done when:
1. The requirement and acceptance criteria are satisfied.
2. Frontend and backend validation are implemented.
3. Authentication and object-level permissions are enforced.
4. Loading, empty, error, and success states exist.
5. Responsive and accessibility checks are complete.
6. Relevant unit/API/integration tests pass.
7. Audit events exist for sensitive actions.
8. No secrets or sensitive personal data are exposed.
9. API and setup documentation are updated.
10. A teammate has reviewed and approved the PR.
11. CI passes.
12. The feature has been demonstrated or verified in the integrated application.

---

# 16. Instructions for AI Coding Agents

Any AI agent working in this repository must follow these instructions.

## 16.1 Before changing code

1. Read this entire `AGENT.md`.
2. Inspect the current repository structure and existing implementation.
3. Read relevant README, docs, ADRs, issues, and tests.
4. Identify the exact feature and acceptance criteria.
5. Check whether another module already implements the required logic.
6. Confirm the current framework versions from manifests/lockfiles; do not guess.
7. Explain a short implementation plan before broad or destructive changes.

## 16.2 While implementing

- Work only within the requested scope.
- Preserve existing working behaviour unless the task explicitly changes it.
- Follow the established architecture and naming conventions.
- Prefer small, maintainable functions and cohesive modules.
- Keep business rules in backend domain/service layers, not React components.
- Keep frontend components focused on presentation and interaction.
- Validate all untrusted input server-side.
- Enforce permissions on every protected operation.
- Use database transactions for multi-step financial and state-changing operations.
- Use idempotency for retryable operations.
- Add migrations for schema changes; never silently alter production schema.
- Add tests with each feature or bug fix.
- Update API contracts and docs when behaviour changes.
- Use accessible semantic controls.
- Use realistic but clearly fictional seed data.
- Do not introduce a new library without explaining why it is needed.
- Do not add a second backend or microservice without an ADR.
- Do not hard-code prices, commission rates, secret keys, role IDs, or environment-specific URLs.

## 16.3 Design instructions

- Do not generate a generic dashboard or landing page.
- Study the reference products listed in Section 8 and record the useful patterns.
- Follow the UniGig tokens and component system.
- Prioritise information hierarchy, readable typography, practical density, and responsive behaviour.
- Do not fabricate testimonials, statistics, customer logos, or reviews.
- Avoid decorative elements that make the interface slower or harder to use.
- Build complete states, not just attractive screenshots.

## 16.4 Safety and security instructions

- Never expose secrets, tokens, passwords, OTPs, payment credentials, or private documents.
- Never weaken permissions to make a demo work.
- Never bypass payment verification or mark a payment successful from client-side state.
- Never let AI automatically make final hiring decisions.
- Never expose private Work Passport data.
- Never make irreversible admin actions without confirmation, authorisation, reason, and audit.
- Do not delete user or financial records to hide errors.
- If a requirement creates a security, privacy, legal, or financial risk, stop and report the concern rather than silently implementing it.

## 16.5 Completion report

At the end of each task, report:
- What changed.
- Files created/modified.
- Commands/tests run and their results.
- Any migration or environment variable required.
- Known limitations.
- Manual verification steps.
- Follow-up issues, if any.

Do not claim tests passed unless they were actually run. Do not claim a feature is implemented if only its UI or mock data exists.

---

# 17. Product Decisions That Must Be Confirmed Before Production

The project can begin with sensible defaults, but these business/legal decisions must be confirmed and documented before public launch:

- Exact commission policy and who pays it.
- Credit pricing, expiry, refunds, and permitted paid actions.
- Subscription prices, renewal, cancellation, and entitlements.
- Payment provider and supported payout/settlement model.
- Whether payment holding or delayed release is supported by the selected provider and legally permissible.
- Identity/business verification provider and verification levels.
- Minimum age and eligibility policy.
- Prohibited gig categories and safety restrictions.
- Dispute, cancellation, refund, and no-show policies.
- Data retention, deletion, and privacy policy.
- AI consent, provider, model, evaluation, and retention policy.
- Interview recording policy (default: no recording).
- Support escalation and emergency handling.
- Tax, invoicing, consumer-protection, labour, and payment compliance for the operating jurisdiction.

Do not invent these values in code or public-facing copy. Use configuration and mark unresolved items clearly.

---

# 18. Initial GitHub Backlog

Create these issues first, then break them into smaller tasks:

1. Repository bootstrap and branch protection.
2. Frontend and backend development environment.
3. CI pipeline for lint, type checks, and tests.
4. Initial architecture diagram and ADR.
5. PostgreSQL domain model and ER diagram.
6. UniGig design research and design token proposal.
7. Admin authentication and permission model.
8. Shared admin layout and navigation.
9. Admin user/employer management.
10. Employer verification queue.
11. Gig and category management.
12. Reports and review moderation.
13. Finance transaction and credit ledger views.
14. Subscription management views.
15. Admin analytics definitions and dashboard.
16. Audit log implementation.
17. Automated admin workflow and permission tests.
18. Job seeker onboarding and profile.
19. Employer onboarding and profile.
20. Gig posting and discovery.
21. Applications and screening.
22. Selection, interviews, and gig brief.
23. OTP check-in and completion.
24. Reviews, disputes, and Work Passport.
25. AI matching baseline and evaluation.
26. Credits, subscriptions, payment sandbox, and commission.
27. Security, accessibility, and pilot readiness.

---

# 19. Final Working Rule

**Build UniGig as one coherent product.** The three developers share one repository, one architecture, one design system, one backlog, and this one master guide. The initial admin task split helps parallel work, but knowledge and responsibility remain shared. Every implementation decision must support the product's core promise: make flexible work easier to find and safer to complete, while turning verified work into meaningful career evidence.

When this document conflicts with an existing implementation, do not blindly overwrite working code. Identify the conflict, inspect the relevant issue/ADR, and agree on an update. Keep this file current whenever an approved product or architecture decision changes.
