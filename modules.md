# UniGig Module Breakdown

This list turns the project guide into cohesive implementation modules. The Admin Module is the first milestone. Build the shared admin foundation before splitting work across admin areas.

## Phase 0 — Foundation

1. **Repository and architecture** — choose the application structure, establish frontend/backend setup, environment configuration, API conventions, and CI.
2. **Design system** — define UniGig tokens, accessible shared components, and responsive interaction patterns.
3. **Identity and permissions** — accounts, authentication, roles, admin access guard, and permission checks.
4. **Audit and notifications** — immutable records for sensitive actions and user-facing status notifications.

## Phase 1 — Admin milestone

5. **Admin shell** — navigation, overview, shared tables, filters, status badges, detail panels, dialogs, feedback states, and audit trail UI.
6. **User and employer management** — search and inspect accounts, employer types, verification queue, decisions, suspension/reactivation, and history.
7. **Gig and platform management** — gig lifecycle and moderation, categories/skills, reports, reviews, applications, assignments, interviews, attendance, and disputes.
8. **Finance and analytics** — transaction/reconciliation views, commission display, credit ledger, subscriptions, payout/refund exceptions, and documented analytics.

## Phase 2 — Marketplace core

9. **Job seeker onboarding and profile** — profile, skills, experience, availability, preferences, résumé, and privacy controls.
10. **Employer onboarding and verification** — employer profile, verification submission, and status tracking.
11. **Gig creation and management** — structured post creation, validation, preview, publish, edit, pause, and close.
12. **Gig discovery** — search, filters, saved gigs, sharing, and alerts.
13. **Applications and screening** — apply, screening questions, employer review, and application status.
14. **Selection and interviews** — shortlist, select, reject, interview scheduling, and invitations.
15. **Gig brief and assignment** — agreed terms, instructions, and assignment lifecycle.
16. **Attendance and completion** — time-limited OTP check-in, attendance events, completion confirmation, and exceptions.
17. **Reviews, disputes, and Work Passport** — moderation-aware feedback, dispute workflow, verified work records, and visibility controls.

## Phase 3 — Monetisation and intelligence

18. **Payments and financial ledger** — payment-provider adapter, webhook verification, transaction records, refunds, commissions, and payout states.
19. **Credits and subscriptions** — immutable credit ledger, configurable plans, entitlements, and billing lifecycle.
20. **Matching and résumé assistance** — consent-based parsing, explainable recommendations, evaluation, and non-AI fallback.

## Phase 4 — Release readiness

21. **Security, privacy, and accessibility** — permission review, sensitive data handling, retention, responsive/accessibility checks, and abuse controls.
22. **Pilot operations** — support workflows, monitoring, analytics definitions, operational documentation, and launch readiness.

## Suggested start order

Start with modules **1–4**, then **5**. After the shared shell is agreed, build modules **6–8** against the same patterns. Each module should have a named lead, acceptance criteria, API/data dependencies, and review from the rest of the team. Avoid creating empty folders for modules before implementation begins.

## Current repository starting point

The repository currently contains a small static web interface (`index.html`, login/signup pages, JavaScript, and CSS). It does not yet contain the React/TypeScript frontend, Django/DRF backend, database, or admin module described in the project guide. Module 1 should therefore record the architecture/bootstrap decision before feature implementation starts.
