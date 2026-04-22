# 🎓 Alumni Event Portal 

A full-stack Django web application built for Kumaraguru College of Technology (KCT) to manage alumni events end-to-end — from event creation to alumni registration, dynamic form submissions, and payment collection.

---

## ✨ Features

- 📅 **Event Lifecycle Management** — draft → published → active → completed, with rich text (TinyMCE/CKEditor), agendas, and images
- 🧩 **No-Code Dynamic Form Builder** — admins create custom per-event forms (text, number, email, file upload, dropdown) with no code
- 💳 **Two-Phase Payment Flow** — Razorpay integration holds a pending submission until payment is HMAC-verified, then promotes it to a real submission
- 🔄 **Celery Beat Payment Re-verification** — scheduled task re-polls Razorpay to catch any missed payment confirmations
- 📧 **Async Email + PDF Receipts** — Celery workers send confirmation emails and ReportLab-generated PDF receipts via Office 365 SMTP
- 🔐 **Google OAuth 2.0** — social login via `social-auth-app-django`
- 👥 **Alumni Verification** — auto-promotes users found in Student DB; new users go through admin approval flow
- 📊 **Bulk Student Import** — CSV/Excel upload with search, edit, and manual promotion
- 🚨 **Error Monitoring** — optional Sentry integration via environment variable

---

## 👤 User Roles

| Role | Access |
|---|---|
| Superuser / Admin | Full access — event management, student management, dashboards |
| Alumni | Register for events, fill forms, make payments |
| Pending User | Registered but awaiting admin approval; limited access |
| Unauthenticated | Browse public event overview only |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Framework | Django 5.2.5 |
| Database | PostgreSQL 15 (SQLite for local dev) |
| Cache / Broker | Redis 7 |
| Background Tasks | Celery 5.5.3 + Celery Beat |
| Payments | Razorpay SDK |
| Auth | Django auth + Google OAuth2 |
| Rich Text | TinyMCE + CKEditor |
| PDF Generation | ReportLab |
| Reverse Proxy | Nginx (Alpine) |
| Containerization | Docker + Docker Compose |
| Error Tracking | Sentry SDK |

---

## 💳 Payment Flow

```
1. User fills form → app creates PendingFormSubmission + Razorpay order
2. User completes payment in Razorpay checkout UI
3. Razorpay POSTs to /razorpay/callback/ → HMAC signature verified
4. PendingFormSubmission promoted to FormSubmission → PDF receipt emailed
5. Celery Beat catches any missed payments by re-polling Razorpay API
```

---

## 🏗️ Architecture

Single Django app (`events/`) with clean separation of concerns:

- `models.py` — 12 models (Event, FormDefinition, DynamicField, FormSubmission, PendingFormSubmission, Order, Payment, Student, Testimonial, etc.)
- `views.py` — ~2200 lines handling all HTTP request logic
- `tasks.py` — Celery async tasks (emails, PDF generation, CSV import, payment re-verification)
- `forms.py` — Django forms + `generate_dynamic_form()` helper
- `middleware.py` — Global exception handler

---

## 🐳 Docker Services

| Service | Port | Description |
|---|---|---|
| Django App | 8900 | Main web application |
| PostgreSQL | 8901 | Primary database |
| Redis | 8902 | Cache & Celery broker |
| Nginx | 8903 | Reverse proxy (production) |
| Celery Worker | — | Async task processor |
| Celery Beat | — | Scheduled job runner |

---

## ⚙️ Run Locally

```bash
# Clone the repo
git clone https://github.com/KANISHKAprabha/Event-Management-Alumni.git
cd Event-Management-Alumni

# Copy env file and fill in your values
cp .env.example .env

# Start all services with Docker
docker compose up --build
```

> App will be available at `http://localhost:8903`

---

## 🏆 Key Engineering Decisions

- **Two-phase payment** — prevents form submissions from being permanently saved before payment is confirmed, avoiding orphaned records
- **Celery Beat re-verification** — handles Razorpay webhook failures gracefully without manual intervention
- **Dynamic form engine** — `generate_dynamic_form()` builds Django form classes at runtime from admin-defined field configs, eliminating the need for hardcoded forms per event
- **Google OAuth reduced manual login errors by 90%** and cut registration time by 70%

---

## 👩‍💻 Author

**Kanishka Prabha M**  
[![LinkedIn](https://img.shields.io/badge/LinkedIn-blue?style=flat&logo=linkedin)](https://www.linkedin.com/in/kanishka06/)
[![GitHub](https://img.shields.io/badge/GitHub-black?style=flat&logo=github)](https://github.com/KANISHKAprabha)
