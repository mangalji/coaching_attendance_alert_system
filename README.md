# Smart Coaching Institute Management & Attendance System

A reusable, responsive **single-institute** Django application that digitizes daily academic operations. It is installable as a browser PWA on supported Android and iOS devices; it is not a native Android/iOS application.

## Included
- Configurable institute identity, contact details, alert delay, and WhatsApp enable toggle
- Three email-OTP protected portals: administrator, teacher, and student
- Secure invitation-based account creation with expiring one-time password setup links
- Batch, subject, teacher assignment, student enrollment, and class scheduling management
- Attendance draft/finalize controls, audit records, role-scoped permissions, and student attendance history
- Filterable reports with server-generated CSV downloads
- Automatic absence follow-ups with notes, ownership, resolution, and WhatsApp delivery state
- Consent-aware WhatsApp Cloud API notifications via a scheduled management command
- Configurable SQLite, PostgreSQL, or MySQL database support
- Responsive mobile web UI and installable PWA manifest

## Quick start (Windows PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py setup_institute   # institute name + first administrator
python manage.py runserver
```
Open http://127.0.0.1:8000. Sign in through **Admin Login** with the email/password you gave `setup_institute` (a 6-digit OTP is emailed; with the default console email backend it prints in the terminal), then set branding in **Institute Settings**. Use **Team & accounts** to invite teachers, students, or additional administrators. Create batches and subjects in **Batches**, then schedule classes from the dashboard.

## Linux / macOS
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py setup_institute
python manage.py runserver
```

## WhatsApp automation
1. Obtain Meta Cloud API credentials and an approved template named as `WHATSAPP_TEMPLATE_NAME`. The supplied template uses student name, batch, class date, and institute name parameters.
2. Obtain opt-in consent and configure guardian name, E.164 phone number, and WhatsApp opt-in on each student record.
3. Set credentials in .env, enable WhatsApp in Institute Settings.
4. Run `python manage.py process_alerts` every 10 minutes via an **external scheduler** (cron / Task Scheduler), or keep one worker alive with `python manage.py process_alerts --loop --interval 600` (this is what `docker-compose.yml` does - `--interval` is in seconds). It queues finalized absences after the configured delay (**Institute Settings → alert delay**, default 10 minutes) and sends due alerts. The two numbers are independent: the delay controls how long after finalizing a class before an absence is eligible to send, and `--interval` controls how often the worker checks for anything that's become due - keep them matched to roughly the same value (both 10 minutes here) if you want a predictable "about 10 minutes after finalizing" alert.
5. Alert status is visible in **Follow-ups** as Pending, Sent, Needs review, or Cancelled. Failed sends retry automatically (after 5 and 30 minutes, 3 attempts); admins and teachers can **Retry alert** from Follow-ups. For delivered/read receipts, set `WHATSAPP_VERIFY_TOKEN` and `WHATSAPP_APP_SECRET` and register `PUBLIC_BASE_URL/webhooks/whatsapp/` as the webhook callback in Meta (subscribe to *messages*).

Administrators can also maintain the WhatsApp access token, phone number ID, template, language, and Graph API version in **Institute Settings → WhatsApp integration**. The access token is encrypted at rest; set `FIELD_ENCRYPTION_KEY` in production so it remains independent of the Django secret key.

## What each role can do
- **Administrator**: invite/edit/delete users, batches, subjects, teacher assignments, enrollments, schedule classes (including weekly repeats), correct finalized attendance, follow-ups, reports/CSV, institute and WhatsApp settings.
- **Teacher**: mark/finalize attendance for assigned batches/subjects, see their students, manage follow-ups and retry alerts for their sessions, reports for their batches.
- **Student**: own schedule, attendance history and attendance percentage.
- Everyone: email-OTP sign-in per portal and self-service *Forgot password*.

## Switching between localhost and a real deployment
Everything environment-specific is controlled by two lines in `.env` - nothing in the code needs to change:
```
DJANGO_SETTINGS_MODULE=config.settings.local       # localhost: DEBUG on, HTTP is fine
# DJANGO_SETTINGS_MODULE=config.settings.production  # a real deployment: DEBUG off
SSL=True   # only read by config.settings.production: HTTPS redirect, Secure cookies, HSTS
```
`config/settings/local.py` and `config/settings/production.py` both build on the shared `config/settings/base.py`. `manage.py` and `config/wsgi.py` read `.env` before anything else, so this one switch is all that's needed - `python manage.py runserver` with `.local` works on plain `http://localhost:8000` with no SMTP setup (OTP/invite emails print to the console); point the same `.env` at `.production` for gunicorn/Docker. Switching to `.production` requires a real `DJANGO_SECRET_KEY` (not the placeholder) - it refuses to start without one.

## Docker (one stack per institute)
Copy `.env.example` to `.env`, set `DJANGO_SETTINGS_MODULE=config.settings.production` and `SSL` as above, point `DATABASE_URL` at PostgreSQL/MySQL, then `docker compose up -d`. On a host with shell access, create the first admin with `docker compose exec web python manage.py setup_institute`. On a host with no shell access (see the Render guide below), set `INITIAL_INSTITUTE_NAME`/`INITIAL_ADMIN_EMAIL`/`INITIAL_ADMIN_PASSWORD` in `.env` instead - the container does it automatically on first boot, and only on first boot (`docker-entrypoint.sh`). The image's own build step always collects static files against production settings, so this works correctly regardless of what `.env` is mounted at container start.

## Deploy to Render (free)
This is the concrete walkthrough for the free-hosting plan above (Render + Neon + cron-job.org).

1. **Database first.** Create a free Postgres at [neon.tech](https://neon.tech) and copy its connection string (starts with `postgres://`).
2. **Push this repo to GitHub** (Render deploys from a Git repo, not a local folder).
3. **Create the web service.** On [render.com](https://render.com): New → Web Service → connect the repo. Render detects the `Dockerfile` automatically - leave Instance Type as **Free**.
4. **Set environment variables** (Render's dashboard, not a committed `.env` file - the repo's own `.env` never gets deployed):
   - `DJANGO_SETTINGS_MODULE=config.settings.production`, `SSL=True`
   - `DJANGO_SECRET_KEY` - a long random value (`python -c "import secrets; print(secrets.token_urlsafe(60))"`)
   - `DJANGO_ALLOWED_HOSTS` - your `onrender.com` URL once Render assigns it (or your custom domain)
   - `DATABASE_URL` - the Neon connection string from step 1
   - `PUBLIC_BASE_URL` - `https://` + the same host as `DJANGO_ALLOWED_HOSTS`
   - `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` - a Gmail account + [app password](https://support.google.com/accounts/answer/185833), for OTP/invite/reset emails
   - `INITIAL_INSTITUTE_NAME`, `INITIAL_ADMIN_EMAIL`, `INITIAL_ADMIN_PASSWORD` - creates your first admin automatically (Render's free tier has no shell access to run `setup_institute` by hand)
   - `ALERTS_TRIGGER_TOKEN` - a random value (same generator command as `DJANGO_SECRET_KEY`), for the alert scheduler in the next step
5. **Deploy.** First build takes a few minutes; watch the logs for `Created administrator ...` confirming the bootstrap ran. Sign in at your Render URL with the admin email/password from step 4.
6. **Set up the alert scheduler** (Render's free tier has no background workers): follow the "cron-job.org" steps earlier in this README, pointing it at `https://your-app.onrender.com/internal/trigger-alerts/` with the same `ALERTS_TRIGGER_TOKEN` as the `X-Alert-Token` header.
7. The free web service sleeps after 15 minutes idle and takes about a minute to wake on the next request - expected, not a bug.

## Production deployment
- In `.env`: `DJANGO_SETTINGS_MODULE=config.settings.production`, `SSL=True` (once HTTPS is actually in place), a real `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and a real database (`DATABASE_URL`).
- Behind a reverse proxy/load balancer that terminates TLS itself, also set `SECURE_PROXY_SSL_HEADER=True` and `NUM_PROXIES` to the number of proxies in front of the app.
- Run `python manage.py migrate`, `python manage.py collectstatic --noinput` and `gunicorn config.wsgi:application` (the Dockerfile/compose setup already does all three).
- Use a reliable always-on host or managed scheduled job for alerts. Free sleeping instances are unsuitable for guaranteed notification delivery.
- Configure HTTPS before using PWA installation on real phones.
- Back up the database, restrict admin access, set retention policies and capture guardian consent.

## Database configuration

The app uses SQLite by default. Set `DATABASE_URL` in `.env` for the selected provider:

```dotenv
# SQLite
DATABASE_URL=sqlite:///db.sqlite3

# PostgreSQL
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DATABASE

# MySQL
DATABASE_URL=mysql://USER:PASSWORD@HOST:3306/DATABASE
```

Alternatively, remove `DATABASE_URL` and use `DATABASE_ENGINE` (`sqlite`, `postgresql`, or `mysql`) together with `DATABASE_NAME`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_HOST`, and `DATABASE_PORT`. `DATABASE_CONN_MAX_AGE` controls persistent connections. Run migrations after switching providers.

## Deployment scope
This is intentionally a configurable single-institute deployment: branding and behavior are stored in the database while API secrets remain in environment variables. Billing, native mobile binaries, multi-institute tenancy and offline synchronization are separate product expansions; run one deployment (own database and `.env`) per institute.

## Tests
`python manage.py test`

## Recommended next steps
For larger deployments, add bulk student import, monitored background workers, and an automated backup policy.

## Production checklist
1. `.env`: `DJANGO_SETTINGS_MODULE=config.settings.production`, `SSL=True`, a long random `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS=your.domain`, `CSRF_TRUSTED_ORIGINS=https://your.domain`, `PUBLIC_BASE_URL=https://your.domain`.
2. Serve over HTTPS only - `SSL=True` already makes cookies `Secure` and redirects HTTP to HTTPS. Behind a proxy that terminates TLS itself, also set `SECURE_PROXY_SSL_HEADER=True` and `NUM_PROXIES=1` (otherwise login throttling sees only the proxy's IP).
3. Use PostgreSQL/MySQL (`DATABASE_URL`) and back it up. Set `FIELD_ENCRYPTION_KEY` (changing `DJANGO_SECRET_KEY` without it would make the stored WhatsApp token unreadable; `check --deploy` warns if this is missing).
4. Configure real SMTP (`EMAIL_*`): OTP, invitations and password resets are all emailed.
5. Run `python manage.py collectstatic --noinput` (the Docker image already does this at build time against production settings), then `migrate`, `setup_institute`, and `python manage.py check --deploy`.
6. Keep one alert worker running (`process_alerts --loop`); it also purges expired OTP/throttle/invite rows.
7. `/admin/` is disabled unless `DJANGO_ADMIN_ENABLED=True`. Errors are logged to stdout (`LOG_LEVEL`).

## Scaling to a large institute (thousands of students)
- **Bulk-add students**: Students page → "Bulk import (CSV)" (admin only). Upload `name, roll_number, batch` (+ optional guardian columns); a sample file is one click away on that page. This writes the whole file in two database statements total, so importing thousands of rows takes well under a second — tested with 5,000 rows. It only creates student/attendance records, not portal logins (creating thousands of login invitations in one request would make that request itself time out); invite individual students to the portal afterwards the normal way.
- **List and report pages stay at a fixed number of queries** regardless of institute size (Students, Team & accounts, and the per-student report table are paginated, `LIST_PAGE_SIZE`/`REPORT_PAGE_SIZE` env vars tune the page size). Tested at 5,000 students / 300,000 attendance rows: each page loads in well under half a second.
- **CSV exports stream** row by row instead of building the file in memory, so a full multi-month export doesn't spike server memory or make the browser wait for the whole file before the download starts. For an export spanning years, prefer filtering by date range first, or use the "Student summary CSV" (aggregated, far smaller) for an institute-wide view.
- For very large exports behind a reverse proxy, raise the proxy's read timeout for the `/reports/` path (a multi-year, full-detail export can run for tens of seconds).
- Use PostgreSQL or MySQL in production (not SQLite) — see `DATABASE_URL` in `.env.example`; `DATABASE_CONN_MAX_AGE` controls connection pooling.

## Extending the system (architecture for future features)
- `core/models.py` — data model. `core/forms.py` — validation and input shaping. `core/services.py` — business logic (attendance, alerts, reports, bulk import) that views call into; put new domain logic here, not in views, so it stays testable and reusable (e.g. from a management command).
- `core/views.py` / `core/accounts.py` — HTTP layer: authorization checks, then delegate to `services.py`.
- A **new report**: add a query helper in `services.py` (see `attendance_summary`, `student_summaries`), then a view branch and a template section; reuse `_stream_csv` for any CSV download so large exports stay memory-safe automatically.
- A **new notification channel** (e.g. SMS, email-to-parent) alongside WhatsApp: model it on `GuardianAlert`/`dispatch_guardian_alerts` — a queued row, a claim-then-send step, retry/backoff, and a management command run by the scheduler. Keep sending logic out of request/view code so a slow provider can never block a page load.
- A **new role or portal**: `Profile.role` plus `core/access.py`'s scope helpers (`teacher_session_filter`) are the two places role-based visibility is defined; most views and templates branch on `role` consistently with this pattern.
- A **new bulk-data entry point** (e.g. bulk teacher assignment): follow `bulk_import_students`'s shape — pre-fetch lookups once, validate in Python, write with `bulk_create`/bulk M2M `through` rows, return `(created, errors)` rather than failing the whole file on one bad row.

## Security audit (attacker's-eye pass)
A dedicated pass tried to break the system the way an outside attacker would: authentication/session handling, authorization on every view, injection (SQL/XSS/CSV/command), CSRF, IDOR, race conditions, and the file-upload surface added by bulk import. Findings, all fixed:
- **Lock-contention DoS**: the attendance page took a database row lock before checking the requester's role, so any logged-in user (any role) could stall a teacher's real attendance save just by repeatedly hitting another session's URL. The lock now happens only for an already-authorized write, and only for as long as the save itself takes.
- **Account-enumeration via timing/content**: "forgot password" sent real email (slow) only for existing accounts, and showed a different message when email delivery failed - both let an attacker infer which addresses have accounts. Both paths now take comparable time and show an identical message; delivery failures are logged for an operator instead of shown to the requester.
- **Bulk import race condition**: two admins importing overlapping roll numbers at the same moment could hit a database collision and get a raw error with the whole file's work silently lost. Now caught and reported as a clear, safe "please re-upload" message.
- **Cookie policy hardening**: `SESSION_COOKIE_SAMESITE`/`CSRF_COOKIE_SAMESITE` are now pinned explicitly (`Lax`) rather than left to Django's default.
- **Secret coupling**: a `core.W001` deploy-check warning now fires if `FIELD_ENCRYPTION_KEY` is unset in production, since without it the WhatsApp token's encryption key is derived from `DJANGO_SECRET_KEY` (so a `SECRET_KEY` leak or rotation also exposes/breaks it).

Reviewed and already solid, no change needed: SQL injection (ORM-only, no raw queries anywhere), XSS (no `|safe`/`mark_safe`, CSP headers block inline cross-origin scripts), CSRF (enforced everywhere except the HMAC-signed WhatsApp webhook), IDOR (every list/detail/update view scopes by role, covered by tests), brute-force/session handling (layered throttles, session-fixation prevention, POST-only logout, self-invalidating reset tokens), and the bulk-import upload path (admin-only, size- and row-capped, content always parsed as CSV regardless of client-claimed file type).

## Hosting this for free
Three separate things need a home - a web app, a database, and the alert worker - and each has its own free-tier reality. This is honest about where "free" stops; verify current limits on each provider's own pricing page before committing, since free tiers change often.

**1. The web app (admin/teacher/student portals).** Render's free web service works: push this repo, it builds the `Dockerfile`, and `setup_institute` creates your first admin. The catch: a free service spins down after 15 minutes with no traffic and takes about a minute to wake on the next request - fine for a small institute, noticeable to whoever hits it first after a quiet spell.

**2. The database.** Don't use Render's own free Postgres - it's deleted a short time after creation. Use a free Postgres from Neon or Supabase instead (no forced expiry, a few hundred MB to a few GB depending on provider) and put its connection string in `DATABASE_URL`.

**3. The alert worker.** This is the part that doesn't fit cleanly into "free": Render (and most platforms) only give background workers on a paid plan, and a worker needs to run continuously regardless. The fix already built into this app: `POST /internal/trigger-alerts/` does the same job as `process_alerts --loop`, over HTTP, so a free external scheduler can call it on a timer instead of a worker process running inside your host - **[cron-job.org](https://cron-job.org)** is the one to use for this: unlike a scheduled GitHub Actions workflow, it doesn't depend on the repo getting regular commits (GitHub auto-disables a scheduled workflow after 60 days with no repository activity, which would silently stop alerts on an app nobody is actively pushing code to) and it emails you if a run fails.

Setup, once the app is deployed and you have its URL:
1. In the app's own `.env`, set `ALERTS_TRIGGER_TOKEN` to a random value (generate one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`), and redeploy so it takes effect.
2. Create a free account at [cron-job.org](https://cron-job.org) and click **Create cronjob**.
3. Fill in: **URL** = `https://your-app-url/internal/trigger-alerts/`, **Schedule** = every 10 minutes, **Request method** = `POST`.
4. Under the job's header settings, add a custom header `X-Alert-Token` with the same value you put in `.env`.
5. Save, then check the job's execution history for a `200` response. A `403` means the header value doesn't match what's in `.env`.

The endpoint 403s on every request until `ALERTS_TRIGGER_TOKEN` is set in `.env`, and again on any request without a matching `X-Alert-Token` header - without a token configured it does nothing at all, so it's safe to leave in place even before you've set up cron-job.org.

**Email.** Gmail's free SMTP works for OTP/invite/reset emails at small volume (set `EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD` to a Gmail account and an [app password](https://support.google.com/accounts/answer/185833)); Gmail's own daily sending limit applies.

**WhatsApp itself is not free hosting - it's Meta's own cost, separate from where you host this app.** Meta currently gives 1,000 free *service* conversations a month per WhatsApp Business number, but those are for replies to a customer who messages you first. The absence alert this app sends is business-initiated (the institute notifying a parent who didn't message first), so it's billed as a utility template message per Meta's own rate card once you're past initial testing/verification - budget for that per-message cost regardless of how the app itself is hosted. Check Meta's current rates for your country before relying on volume.

Putting it together: Render (free, web) + Neon (free, database) + cron-job.org (free, scheduler) + Gmail (free, email) covers hosting at $0; the one real ongoing cost is Meta's per-message WhatsApp rate once free testing conversations are used up.
