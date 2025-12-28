FROM python:3.11-slim

# Crée un répertoire de travail
WORKDIR /app

# Empêche Python de créer des fichiers .pyc
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Installer dépendances système
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    cron \
    curl \
    && apt-get clean

# Copier requirements
COPY requirements.txt .

# Installer dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Copier le projet entier
COPY . .

# Collecter les fichiers statiques
RUN python manage.py collectstatic --noinput

# Donner la permission au script de backup
RUN chmod +x /app/backups/backup.sh

# Planifier le backup quotidien (3h du matin)
RUN echo "0 3 * * * /app/backups/backup.sh >> /app/backups/backup.log 2>&1" > /etc/cron.d/backup-cron \
    && crontab /etc/cron.d/backup-cron

# Exposer le port
EXPOSE 8000

# Démarrer Gunicorn + Cron
CMD service cron start && gunicorn BilletParrainage.wsgi:application --bind 0.0.0.0:8000