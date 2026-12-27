<div align="center">

<img src="BilletParrainage/static/images/logo-iut.jpeg" alt="Logo IUT de Ngaoundéré" width="110" style="border-radius: 50%; border: 3px solid #d4af37;" />

# 🎓 Billet Parrainage — IUT de Ngaoundéré

**Plateforme de billetterie numérique, vérification OTP par e-mail et contrôle d'accès par QR Code signé SHA-256**

[![Python](https://img.shields.io/badge/Python-3.11-0A192F?style=for-the-badge&logo=python&logoColor=D4AF37)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.2.9-0A192F?style=for-the-badge&logo=django&logoColor=D4AF37)](https://www.djangoproject.com/)
[![Celery](https://img.shields.io/badge/Celery-5.6.0-0A192F?style=for-the-badge&logo=celery&logoColor=D4AF37)](https://docs.celeryq.dev/)
[![Redis](https://img.shields.io/badge/Redis-7.1-0A192F?style=for-the-badge&logo=redis&logoColor=D4AF37)](https://redis.io/)
[![Docker](https://img.shields.io/badge/Docker-Compose-0A192F?style=for-the-badge&logo=docker&logoColor=D4AF37)](https://www.docker.com/)
[![Security](https://img.shields.io/badge/QR_Signature-SHA--256-D4AF37?style=for-the-badge&logo=shield&logoColor=0A192F)](#)

📘 **[Télécharger / Ouvrir le Guide PDF Premium des 6 Interfaces (légendé)](docs/Billet_Parrainage_Guide_Interfaces.pdf)**

</div>

---

## 📑 Table des matières

1. [À propos du projet](#-à-propos-du-projet)
2. [Galerie des 6 interfaces clés](#-galerie-des-6-interfaces-clés)
3. [Architecture & arborescence](#-architecture--arborescence)
4. [Ce qu'il faut exactement pour lancer le projet](#-ce-quil-faut-exactement-pour-lancer-le-projet)
   - [Prérequis indispensables](#1-prérequis-indispensables)
   - [Option A — Lancement local rapide (recommandé pour dev/test)](#2-option-a--lancement-local-rapide-recommandé-pour-devtest)
   - [Option B — Lancement avec Celery & Redis (asynchrone)](#3-option-b--lancement-avec-celery--redis-asynchrone)
   - [Option C — Lancement avec Docker Compose](#4-option-c--lancement-avec-docker-compose)
5. [Commandes d'administration & maintenance](#-commandes-dadministration--maintenance)
6. [Sécurité & évolutions prévues](#-sécurité--évolutions-prévues)

---

## 🌟 À propos du projet

**Billet Parrainage** est une application web Django conçue pour digitaliser l'inscription, la vérification d'identité et le contrôle d'accès à la cérémonie annuelle de parrainage de l'**IUT de Ngaoundéré** (Université de Ngaoundéré, Cameroun).

- **Pour les étudiants :** Inscription guidée, validation par code OTP à 6 chiffres reçu par e-mail, et génération d'un billet nominatif doté d'un **QR Code cryptographiquement signé**.
- **Pour les vigiles / contrôleurs :** Scan du QR Code à l'entrée avec vérification automatique de signature (`SHA-256`) et validation de présence protégée par code secret.
- **Pour les administrateurs :** Back-office **Django Jazzmin** avec import/export Excel/CSV (`django-import-export`), protection anti-brute-force (`django-axes`) et journal d'audit (`JournalActivite`).

> 📘 Un **document PDF complet et légendé (~10 Mo)** expliquant le rôle détaillé de chaque écran est disponible ici : [`docs/Billet_Parrainage_Guide_Interfaces.pdf`](docs/Billet_Parrainage_Guide_Interfaces.pdf).

---

## 🖼️ Galerie des 6 interfaces clés

### 1. Page d'Accueil (`/` — `home.html`)
> Point d'entrée officiel : présente l'événement, résume le parcours en 3 étapes (*Inscription → Vérification → Billet QR*), met en avant la stack technique et propose un formulaire de support campus.

<div align="center">
  <img src="docs/screenshots/01_accueil.png" alt="Page d'accueil Billet Parrainage" width="88%" />
</div>

---

### 2. Formulaire d'Inscription (` /inscription/` — `inscriptions.html`)
> Interface d'enrôlement étudiant (Étape 1/2) incluant Nom, Prénom, Matricule, Filière, Parcours, E-mail institutionnel, Téléphone, Mot de passe et **défense anti-bot** (CAPTCHA arithmétique dynamique, honeypot, délai minimal de 3 s et cooldown IP de 2 min).

<div align="center">
  <img src="docs/screenshots/02_inscription.png" alt="Formulaire d'inscription" width="88%" />
</div>

---

### 3. Vérification par Code OTP (`/verification/<token>/` — `verification.html`)
> Confirmation de l'adresse e-mail via un code unique à 6 chiffres (valide 10 minutes, 5 tentatives maximum) avec minuteur anti-spam pour le renvoi du code.

<div align="center">
  <img src="docs/screenshots/03_verification.png" alt="Vérification OTP par e-mail" width="88%" />
</div>

---

### 4. Portail de Connexion (`/connexion/` — `connexion.html`)
> Authentification sécurisée permettant aux étudiants déjà inscrits de retrouver leur billet à tout moment. Protégé par `django-axes` contre les attaques par force brute.

<div align="center">
  <img src="docs/screenshots/04_connexion.png" alt="Portail de connexion" width="88%" />
</div>

---

### 5. Tableau de Bord & Billet QR (`/dashboard/<token>/` — `dashboard.html`)
> Passe d'accès officiel de l'étudiant vérifié : affiche le badge **✅ VÉRIFIÉ**, la fiche académique, le **QR Code signé SHA-256**, un bouton **« Faire la capture d'écran »** pour usage hors-ligne le jour J, et les actions de gestion du compte.

<div align="center">
  <img src="docs/screenshots/05_dashboard_qr.png" alt="Tableau de bord et billet QR" width="88%" />
</div>

---

### 6. Contrôle d'Accès Vigile (`/profil/<token>/?sig=...` — `profil.html`)
> Écran ouvert lors du scan du QR Code à l'entrée : vérifie la signature cryptographique `?sig=`, affiche l'identité et le statut de présence en temps réel (`🔴 Absent` → validé), et exige le **code secret vigile** pour pointer l'entrée et envoyer l'e-mail de confirmation.

<div align="center">
  <img src="docs/screenshots/06_profil_vigile.png" alt="Interface de contrôle vigile" width="88%" />
</div>

---

## 🏗️ Architecture & arborescence

```text
billet-parainage/
├── BilletParrainage/                # ⚠️ RACINE ACTIVE DU PROJET DJANGO
│   ├── manage.py
│   ├── requirements.txt             # Dépendances Python (Django 5.2.9, Celery, Jazzmin, Axes...)
│   ├── build.sh                     # Script de build Render
│   ├── BilletParrainage/            # Configuration Django (settings.py, urls.py, celery.py)
│   ├── Parrainage/                  # Application principale (models, views, middleware, admin, task.py)
│   ├── templates/                   # Templates HTML + emails/ + security/
│   └── static/                      # CSS, JS, images, loader.mp4
├── billetParainage/                 # Environnement virtuel Python local (Windows)
├── docs/
│   ├── screenshots/                 # Captures haute résolution des 6 écrans
│   ├── Billet_Parrainage_Guide_Interfaces.pdf  # Guide PDF premium légendé
│   └── project/                     # Documentation d'architecture & roadmap (P0–P7)
├── docker-compose.yml               # Stack Docker (web, mysql, redis, celery, nginx)
├── dockerfile                       # Image Python 3.11-slim + Gunicorn + Cron
└── procfile                         # Processus web, worker et beat
```

---

## 🚀 Ce qu'il faut exactement pour lancer le projet

### 1. Prérequis indispensables

| Outil | Version / Détail | Obligatoire ? |
| :--- | :--- | :--- |
| **Python** | `3.11` (le venv `billetParainage/` est déjà fourni sous Windows) | ✅ Oui |
| **Base de données** | **SQLite** (en local) ou **PostgreSQL** (`DATABASE_URL`) / **MySQL 8.0** (Docker) | ✅ Oui |
| **Redis** | Redis `7.x` (pour Celery / cache) | ⚙️ Uniquement pour les tâches Celery |
| **SMTP (Brevo)** | Identifiants SMTP ou `console.EmailBackend` en dev local | ⚙️ Recommandé (console en local) |
| **Docker & Compose** | Docker Desktop | ⚙️ Uniquement pour l'Option C |

> ⚠️ **Point très important avant de lancer en local :**
> Le fichier `BilletParrainage/BilletParrainage/settings.py` actuel est configuré pour la **production sur Render** :
> - `DEBUG = False`
> - `ALLOWED_HOSTS = ["billet-parranaige-iut1.onrender.com"]`
> - `SECURE_SSL_REDIRECT = True`, `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`
> - `DATABASES` attend une variable `DATABASE_URL` PostgreSQL avec `ssl_require=True`.
>
> Si vous lancez `runserver` directement sans surcharge locale, le navigateur sera bloqué par la redirection HTTPS ou l'erreur `ALLOWED_HOSTS` / `DATABASE_URL`. Suivez exactement l'**Option A** ci-dessous pour un lancement local parfait !

---

### 2. Option A — Lancement local rapide (recommandé pour dev/test)

#### Étape 1 : Activer l'environnement virtuel

**Sous Windows (PowerShell) :**
```powershell
.\billetParainage\Scripts\Activate.ps1
```
*(Si l'environnement virtuel n'est pas utilisable sur votre machine, créez-en un neuf : `python -m venv venv`, activez-le, puis exécutez `pip install -r BilletParrainage/requirements.txt`.)*

#### Étape 2 : Créer un fichier de surcharge locale `BilletParrainage/BilletParrainage/local_settings.py`
Créez ce fichier (sans modifier `settings.py` de production) :
```python
from .settings import *  # noqa: F403,F401

DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

# Désactiver la redirection HTTPS forcée en local HTTP
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Base SQLite locale propre pour le développement
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db_dev.sqlite3",
    }
}

# Afficher les e-mails (codes OTP, confirmations) dans le terminal au lieu d'envoyer via SMTP
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
```

#### Étape 3 : Vérifier, migrer et lancer le serveur
```powershell
cd BilletParrainage

# 1. Vérifier la configuration Django
python manage.py check --settings=BilletParrainage.local_settings

# 2. Créer les tables en base de données
python manage.py migrate --settings=BilletParrainage.local_settings

# 3. Créer un compte administrateur (pour accéder à Django Jazzmin)
python manage.py createsuperuser --settings=BilletParrainage.local_settings

# 4. Collecter les fichiers statiques
python manage.py collectstatic --noinput --settings=BilletParrainage.local_settings

# 5. Lancer le serveur local
python manage.py runserver 127.0.0.1:8000 --settings=BilletParrainage.local_settings
```

🌐 **Accès une fois lancé :**
- **Application :** http://127.0.0.1:8000/ *(les visiteurs sans session sont redirigés vers `/inscription/` par `VerificationInscriptionMiddleware`)*
- **Connexion :** http://127.0.0.1:8000/connexion/
- **Back-office Admin Jazzmin :** http://127.0.0.1:8000/k9f3x-4pQ_-django-secure-admin-92-admin/

---

### 3. Option B — Lancement avec Celery & Redis (asynchrone)

Si vous souhaitez exécuter les tâches périodiques ou asynchrones :

1. **Démarrer Redis** sur `localhost:6379` (ex. `docker run -d -p 6379:6379 redis:alpine`).
2. **Démarrer le worker Celery** depuis `BilletParrainage/` :
   - **Windows :**
     ```powershell
     celery -A BilletParrainage worker --loglevel=info --pool=solo
     ```
   - **Linux / macOS :**
     ```bash
     celery -A BilletParrainage worker --loglevel=info
     ```
3. *(Optionnel)* **Celery Beat** :
   ```powershell
   celery -A BilletParrainage beat --loglevel=info
   ```

---

### 4. Option C — Lancement avec Docker Compose

Le fichier `docker-compose.yml` orchestre 5 services : `web` (Gunicorn), `db` (MySQL 8.0), `redis`, `celery` et `nginx`.

1. Créez un fichier `.env` à la racine avec les variables requises (`MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `DATABASE_URL`, `SECRET_KEY`, `CELERY_BROKER_URL=redis://redis:6379/0`).
2. Ajoutez votre configuration Nginx dans un dossier `./nginx/` (monté sur `/etc/nginx/conf.d` dans `docker-compose.yml`).
3. Démarrez la stack :
   ```bash
   docker compose up --build -d
   ```

---

## 🛠️ Commandes d'administration & maintenance

Des commandes Django personnalisées sont disponibles dans `BilletParrainage/Parrainage/management/commands/` :

```powershell
# Annuler automatiquement les inscriptions non vérifiées/absentes selon les règles métier
python manage.py annuler_absent

# Débloquer des comptes verrouillés
python manage.py debloquer_compte

# Purger les anciens enregistrements
python manage.py purge
```

---

## 🔒 Sécurité & évolutions prévues

- **Protections actives :** Signatures QR `SHA-256`, limitation anti-brute-force (`django-axes`), anti-bot multicouche à l'inscription (honeypot, délai 3 s, CAPTCHA arithmétique, cooldown IP), journalisation d'audit (`JournalActivite`).
- **Feuille de route (P1–P7) :** Voir [`docs/project/03_PRODUCT_ROADMAP.md`](docs/project/03_PRODUCT_ROADMAP.md) pour le plan de durcissement sécurité (externalisation complète des secrets `.env`, suppression des champs en clair, suite de tests automatisés) et l'évolution vers une plateforme multi-organisateurs pour le Grand Nord Cameroun.

---

<div align="center">
  <sub>Développé pour l'<strong>IUT de Ngaoundéré</strong> • Campus de Dang, Cameroun</sub>
</div>
