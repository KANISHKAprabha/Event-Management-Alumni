# Codebase Architecture Audit

**Project**: Alumni Event Management System  
**Stack**: Django 5.2.5 · SQLite/PostgreSQL · Celery + Redis · Razorpay · Google OAuth2  
**Audited**: 2026-04-21

---

## 1. Plain English Description

This is a web application built for a college (KCT) to manage alumni events. It serves three groups of people: **administrators** who create and manage events, **alumni** who register for events and fill out forms, and **prospective attendees** who need to verify their alumni status before they can participate.

The system does five main things:

1. **Event management** — Admins create events with agendas, beverages, images, and rich descriptions. Events have a lifecycle (draft → published → active → completed) and can be shown or hidden from the public.

2. **Dynamic form builder** — Admins can attach custom forms to any event without writing code. They define fields (text, number, email, file upload, dropdown) and optionally require a payment before the form can be submitted.

3. **Payment processing** — When a form requires payment, the app creates a temporary "pending" submission, charges the user via Razorpay, and only converts it into a real submission after the payment is confirmed. A background job also periodically re-checks Razorpay for any payments that may have been missed.

4. **Alumni verification** — Users who already exist in the Student database are auto-promoted to the "Alumni" group. New users fill out a registration profile that goes to admins for approval before they get alumni access.

5. **Student/user management** — Admins can bulk-import students from CSV, search and edit profiles, and manually promote users from "Others" (pending) to "Alumni".

---

## 2. Components and How They Talk to Each Other

### Django Project (`alumin_event/`)
The project configuration layer. Sets up the database, middleware, installed apps, email (Office 365 SMTP), static/media file paths, Celery broker (Redis), and security settings. It imports everything else.

```
alumin_event/
  settings.py   — all configuration (database, email, Celery, Razorpay keys, OAuth)
  urls.py        — top-level URL routing; delegates all paths to events/urls.py
  celery.py      — Celery app instance; imports beat schedule from events/
```

### Events App (`events/`)
The only Django app in the project. Contains all business logic.

| File | Role |
|---|---|
| `models.py` | Database schema — all 12 models live here |
| `views.py` | ~2200 lines — handles every HTTP request |
| `forms.py` | Django form classes + `generate_dynamic_form()` helper |
| `urls.py` | ~60 URL patterns mapping paths to views |
| `tasks.py` | Celery async tasks (emails, payment verification, CSV import) |
| `admin.py` | Django admin customisations for all models |
| `decorators.py` | `event_login_required` — redirects to overview instead of login |
| `permissions.py` | `is_admin()` / `is_user()` helpers used in views |
| `middleware.py` | Global exception handler renders `errors/error.html` on any crash |
| `celery_beat_schedule.py` | Cron-like schedule for periodic payment verification |

### Database Models (what gets stored)

```
Event ──┬── AgendaItem          (ordered schedule for an event)
        ├── Beverage             (catering tracking)
        ├── EventRegistration    (which user signed up for which event)
        └── FormDefinition ──┬── DynamicField      (field schema for a form)
                             ├── FormSubmission ─── SubmissionFile  (actual answers)
                             └── PendingFormSubmission              (pre-payment holding)

Order ──── Payment               (Razorpay transaction record)
Student                          (alumni profile, 40+ fields)
Testimonial                      (alumni quotes, admin-approved)
```

### External Services

| Service | Purpose | How it connects |
|---|---|---|
| **Razorpay** | Payment processing | `razorpay` Python SDK called in `views.py`; webhook/callback to `/razorpay/callback/` |
| **Redis** | Message broker + result backend for Celery | `CELERY_BROKER_URL` in settings |
| **Celery Beat** | Scheduled background jobs | Runs alongside the Django process; uses the beat schedule from `celery_beat_schedule.py` |
| **Office 365 SMTP** | Transactional email | Django's `send_mail` / `EmailMessage` called from `tasks.py` |
| **Google OAuth2** | Social login | `social_django` middleware; `/auth/` routes; user redirect after login |
| **Sentry** | Error tracking | SDK initialised in `settings.py` if `SENTRY_DSN` env var is set |
| **TinyMCE** | Rich text editor for event descriptions | `django-tinymce` renders in event create/edit form |

### User Groups (permissions model)

```
Superuser / "Admin" group  → full access to dashboards, event management, student management
"Alumni" group             → can register for events and fill forms
"Others" group             → registered but not yet verified; limited access
(unauthenticated)          → can browse event overview only
```

---

## 3. Data Flow Diagram — Main User Journeys

### Journey A: Returning Alumni Registers for an Event and Fills a Paid Form

```
Browser                         Django Views                    Database / External
  │                                    │                               │
  │── GET /overview/ ─────────────────>│                               │
  │                                    │── query active Events ───────>│
  │<── event cards ────────────────────│<─ Event rows ─────────────────│
  │                                    │                               │
  │── GET /events/register/<id>/ ─────>│                               │
  │   (not logged in)                  │── redirect to /user_login/<id>│
  │                                    │                               │
  │── POST /login/ (or Google OAuth) ─>│                               │
  │                                    │── authenticate user ─────────>│ auth_user
  │                                    │── check Student record ───────>│ Student
  │                                    │   found → add to Alumni group  │
  │<── redirect to /events/register/ ──│                               │
  │                                    │                               │
  │── POST /events/register/<id>/ ────>│                               │
  │                                    │── create EventRegistration ──>│ EventRegistration
  │                                    │── [async] send confirm email ─>│ Celery → SMTP
  │<── redirect to /already-registered│                               │
  │                                    │                               │
  │── GET /already-registered/ ───────>│                               │
  │                                    │── query FormDefinitions ─────>│ FormDefinition
  │<── list of available forms ────────│<─ form rows ──────────────────│
  │                                    │                               │
  │── GET /fill-form/<form_id>/ ───────>│                               │
  │                                    │── generate_dynamic_form() ────│ (in memory)
  │<── rendered HTML form ─────────────│                               │
  │                                    │                               │
  │── POST /fill-form/<form_id>/ ──────>│                               │
  │   (form answers + files)           │── validate dynamic form       │
  │                                    │── save temp files             │
  │                                    │── create PendingFormSubmission>│ PendingFormSubmission
  │                                    │── call Razorpay create_order ─────────────> Razorpay API
  │                                    │<─ {order_id, amount, key} ─────────────────<
  │<── JSON {razorpay_order_id, ...} ──│                               │
  │   (JS opens Razorpay checkout)     │                               │
  │                                    │                               │
  │── [User pays in Razorpay UI] ──────────────────────────────────────────────────> Razorpay
  │                                    │                               │
  │── POST /razorpay/callback/ ────────>│                               │
  │   {payment_id, order_id, sig}      │── verify HMAC signature       │
  │                                    │── create Order record ────────>│ Order
  │                                    │── create Payment record ──────>│ Payment (status=success)
  │                                    │── load PendingFormSubmission ─>│
  │                                    │── create FormSubmission ──────>│ FormSubmission
  │                                    │── create SubmissionFile(s) ───>│ SubmissionFile
  │                                    │── delete PendingFormSubmission >│
  │                                    │── [async] send receipt email ─>│ Celery → PDF → SMTP
  │<── redirect to /success/ ──────────│                               │
```

---

### Journey B: New User (Not Yet in Alumni DB) Tries to Register

```
Browser                         Django Views                    Database
  │                                    │                               │
  │── POST /login/ ───────────────────>│── authenticate ──────────────>│
  │<── logged in ──────────────────────│                               │
  │                                    │                               │
  │── POST /events/register/<id>/ ────>│                               │
  │                                    │── check Student record ───────>│ (not found)
  │                                    │── check existing profile ─────>│ (not found)
  │<── StudentRegistrationForm ────────│                               │
  │                                    │                               │
  │── POST (submit profile) ──────────>│                               │
  │                                    │── validate form               │
  │                                    │── create Student record ──────>│ Student
  │                                    │── add user to "Others" group ─>│ auth groups
  │                                    │── [async] notify admin email ─>│ Celery → SMTP
  │<── "pending approval" page ────────│                               │
  │                                    │                               │
  │   [Admin approves in dashboard]    │                               │
  │                                    │── move user Others → Alumni ──>│ auth groups
```

---

### Journey C: Celery Background Payment Verification

```
Celery Beat (every 15 min)
  │
  │── trigger verify_pending_payments task
  │
  │── query PendingFormSubmission WHERE expires_at > now ──────────────> Database
  │<─ list of pending submissions ────────────────────────────────────<
  │
  │── for each pending submission:
  │     │── fetch Payment record ───────────────────────────────────── Database
  │     │── call razorpay.order.payments(order_id) ─────────────────── Razorpay API
  │     │   ├── if captured → create FormSubmission + delete Pending ─> Database
  │     │   │                  send receipt email ──────────────────── SMTP
  │     │   ├── if failed   → mark Payment failed + delete Pending ──> Database
  │     │   └── if pending  → skip (will retry next run)
  │
  │── log summary (verified_count, failed_count, pending_count)
```

---

### Journey D: Admin Bulk-Imports Students via CSV

```
Browser (Admin)                 Django Views              Celery Worker         Database
  │                                    │                        │                    │
  │── GET /upload-students/ ──────────>│                        │                    │
  │<── upload form ────────────────────│                        │                    │
  │                                    │                        │                    │
  │── POST (CSV file) ────────────────>│                        │                    │
  │                                    │── save file to disk    │                    │
  │                                    │── enqueue task ───────>│                    │
  │<── "import started" message ───────│                        │                    │
  │                                    │                        │── read CSV in      │
  │                                    │                        │   5000-row chunks  │
  │                                    │                        │── bulk_create ─────>│ Student
  │                                    │                        │   (1000 at a time) │
  │                                    │                        │── return summary   │
```

---

## Component Dependency Map

```
                    ┌─────────────────────────────────┐
                    │         Browser / User           │
                    └──────────────┬──────────────────┘
                                   │ HTTP
                    ┌──────────────▼──────────────────┐
                    │         Django (views.py)        │
                    │  routes · auth · business logic  │
                    └──┬─────┬──────┬──────────────┬──┘
                       │     │      │              │
           ┌───────────▼─┐ ┌─▼────┐ │         ┌───▼──────┐
           │  SQLite /   │ │Redis │ │         │ Razorpay │
           │  PostgreSQL │ │      │ │         │   API    │
           └─────────────┘ └──┬───┘ │         └──────────┘
                              │     │
                    ┌─────────▼──┐  │  ┌──────────────────┐
                    │   Celery   │  └─>│  Office 365 SMTP │
                    │  Worker +  │────>│  (email sending) │
                    │    Beat    │     └──────────────────┘
                    └────────────┘
```

---

## Key Design Decisions

| Decision | Why |
|---|---|
| **PendingFormSubmission** staging table | Holds form answers safely while payment is in-flight; prevents data loss if the user closes the tab after paying |
| **Celery Beat payment re-verification** | Razorpay callbacks can be dropped; periodic polling catches missed payments without user action |
| **Dynamic form builder (FormDefinition + DynamicField)** | Admins can create event-specific forms without any developer involvement |
| **Group-based access (Admin / Alumni / Others)** | Keeps permission checks simple (`is_admin`, `is_user`) while supporting a two-stage alumni onboarding flow |
| **`generate_dynamic_form()`** | Single function that turns DB field definitions into a live Django form class at request time |
| **Chunked CSV import via Celery** | Prevents HTTP timeouts for large student datasets (5000-row read chunks, 1000-row bulk inserts) |
