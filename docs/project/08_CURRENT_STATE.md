# 08 — Current State Snapshot

- **Last Updated:** 2026-12-27 (Documentation, Screenshots & PDF Guide)
- **Git Branch:** `main` (`main...origin/main`)
- **HEAD SHA:** `76266e4a9690fc7560711951910b9ac15f7ed796`
- **Working Tree:** Dirty (`M inscriptions.html` pre-existing, `AGENTS.md`, `docs/project/`, `README.md`, `docs/screenshots/`, `docs/Billet_Parrainage_Guide_Interfaces.pdf`).
- **Active Django Root:** `BilletParrainage/`

---

## Actual Stack Summary
- **Backend:** Python 3.11 (Docker), Django `5.2.9`, Gunicorn `23.0.0`, Celery `5.6.0`, Redis `7.1.0`.
- **Database:** `dj-database-url` (`DATABASE_URL` w/ SSL) + `psycopg2-binary` (PostgreSQL); `mysqlclient` + `docker-compose.yml` (MySQL 8.0); local `db.sqlite3` unused.
- **Frontend:** Django Templates + Vanilla HTML/CSS/JS + WhiteNoise `6.11.0`.
- **Admin & Extras:** `django-jazzmin==3.0.1`, `django-import-export==4.3.14`, `django-axes==8.1.0`, `qrcode==8.2`, `sentry-sdk[django]==1.44.0`.

---

## Implemented Modules (`BilletParrainage/Parrainage/`)
- **Student Registration & Verification:** `inscription_view`, `verification_view`, `renvoyer_code`, `annuler_inscription_view`.
- **Auth & Account Recovery:** `connexion_view`, `deconnexion_view`, `reactiver_compte_view`, `demander_reinitialisation_view`, `verifier_code_reset_view`, `reset_password_view`.
- **QR Ticket & Gate Check-In:** `dashboard_view` (QR generation), `profil_view` (QR signature check + `VIGILE_SECRET_CODE` attendance confirmation).
- **Admin & Audit:** `EtudiantInscritAdmin`, `EtudiantParrainageAdmin`, `JournalActiviteAdmin` + `management/commands/` (`annuler_absent.py`, `debloquer_compte.py`, `purge.py`).

---

## Known Incomplete Features (Not Implemented)
- Multi-organizer / multi-tenant accounts & RBAC.
- Event, Venue, TicketCategory, Order, and Payment / Mobile Money integrations.
- Offline-capable QR scanning & sync.
- Automated test suite & CI/CD pipeline.

---

## Critical Technical Debt & Blockers
1. **Hardcoded Secrets in `settings.py`:** Brevo SMTP credentials, `SCAN_SECURITY_KEY`, `VIGILE_SECRET_CODE`, Sentry DSN, and `'dev-key'` fallback.
2. **Plaintext Password Storage:** `EtudiantParrainage.mot_de_passe_clair` stored in DB and partially exposed on QR scan (`profil_view`).
3. **Runtime Bugs:** `etudiant.date_presence` assigned in `profil_view` (missing model field); `date_blocage_reset` never set before `timedelta` arithmetic; `CELERY_BEAT_SCHEDULE` points to `Parrainage.tasks.*` instead of `Parrainage.task.*`; `VerificationInscriptionMiddleware` lacks exempt paths for `/`, `/connexion/`, `/mention/`, `/reactivation/`; `EtudiantParrainage.clean()` not called in `inscription_view`; `EtudiantParrainageResource` references non-existent `filiere`; `JournalActivite` registered twice in `admin.py`.
4. **Zero Tests & No Local Dev Settings:** `tests.py` is empty; `DEBUG = False` and `SECURE_SSL_REDIRECT = True` hardcoded.
5. **Repo Hygiene:** Python virtualenv `billetParainage/` sits inside repo root; root `inscriptions.html` is modified outside `BilletParrainage/templates/`.

---

## Last Verified Tests
- **None** (0 tests exist; no commands modifying/running app were executed in P0).

---

## Current Milestone & Next Recommended Mission
- **Current Milestone:** P0 — Discovery & Foundations (Complete).
- **Next Recommended Mission:** **P1 — Security Remediation, Settings Split, Bug Fixes & Test Baseline** (rotate/externalize secrets, remove `mot_de_passe_clair`, fix runtime bugs, add baseline tests, and design multi-tenant `User`/`Organization` foundation).
