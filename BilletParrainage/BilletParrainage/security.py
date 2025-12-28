"""
security.py — Configuration de sécurité Django pour BilletParrainage (IUT Ngaoundéré)
"""

from datetime import timedelta

# 🔒 Sécurité des cookies et sessions
SECURE_SSL_REDIRECT = True               # Redirige tout le site en HTTPS
SESSION_COOKIE_SECURE = True             # Les cookies de session ne sont transmis qu’en HTTPS
CSRF_COOKIE_SECURE = True                # Idem pour le cookie CSRF
SESSION_EXPIRE_AT_BROWSER_CLOSE = True   # Déconnexion automatique à la fermeture du navigateur
SESSION_COOKIE_HTTPONLY = True           # Empêche l’accès JavaScript aux cookies
CSRF_COOKIE_HTTPONLY = True

# 🛡️ En-têtes HTTP de sécurité
SECURE_HSTS_SECONDS = 31536000           # Active HSTS (1 an)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_BROWSER_XSS_FILTER = True         # Active le filtre XSS dans les navigateurs
SECURE_CONTENT_TYPE_NOSNIFF = True       # Empêche l’exécution de fichiers non sécurisés

# ⚙️ Protection CSRF
CSRF_TRUSTED_ORIGINS = ['https://tondomaine.com']
CSRF_FAILURE_VIEW = 'django.views.csrf.csrf_failure'

# 🧠 Sécurité du mot de passe
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# 🚫 Limitation des tentatives d’accès (anti brute-force)
AXES_ENABLED = True
AXES_FAILURE_LIMIT = 5                   # 5 tentatives max
AXES_COOLOFF_TIME = timedelta(minutes=10)
AXES_LOCK_OUT_BY_COMBINATION_USER_AND_IP = True

# 🧩 Sécurité des uploads
ALLOWED_FILE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.pdf']

def validate_file_extension(fichier):
    import os
    from django.core.exceptions import ValidationError
    ext = os.path.splitext(fichier.name)[1].lower()
    if ext not in ALLOWED_FILE_EXTENSIONS:
        raise ValidationError(f"Type de fichier non autorisé : {ext}")
# pour tester cette fonction il faut l'appeler dans le model.py et mettre par exemple

# fichier=model.filefield(upload_to='fghjk', validators=[validate_file_extension])





# 🧰 Logs et alertes
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'WARNING',
            'class': 'logging.FileHandler',
            'filename': 'logs/security.log',
        },
    },
    'loggers': {
        'django.security': {
            'handlers': ['file'],
            'level': 'WARNING',
            'propagate': True,
        },
    },
}