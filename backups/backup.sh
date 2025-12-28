#!/bin/bash
set -e

DATE=$(date +"%Y-%m-%d_%H-%M-%S")
BACKUP_PATH="/backups/mysql_backup_$DATE.sql.gz"

# Variables d'environnement
DB_NAME=${MYSQL_DATABASE:-billet_parrainage}
DB_USER=${MYSQL_USER:-root}
DB_PASS=${MYSQL_PASSWORD:-rootpassword}
DB_HOST=db

# Créer le backup
echo "📦 Sauvegarde MySQL en cours..."
mysqldump -h $DB_HOST -u $DB_USER -p$DB_PASS $DB_NAME | gzip > $BACKUP_PATH
echo "✅ Sauvegarde terminée : $BACKUP_PATH"

# Supprimer les backups de plus de 7 jours
find /backups -type f -mtime +7 -delete