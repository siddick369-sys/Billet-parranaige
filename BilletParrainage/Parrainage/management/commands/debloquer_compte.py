# management/commands/debloquer_compte.py
from django.core.management.base import BaseCommand, CommandError
from Parrainage.models import EtudiantParrainage

class Command(BaseCommand):
    help = "Débloque manuellement un compte utilisateur bloqué pour réinitialisation."

    def add_arguments(self, parser):
        parser.add_argument('email', type=str, help="Adresse e-mail de l'étudiant à débloquer")

    def handle(self, *args, **options):
        email = options['email']
        try:
            etu = EtudiantParrainage.objects.get(email=email)
        except EtudiantParrainage.DoesNotExist:
            raise CommandError(f"Aucun étudiant trouvé avec l'email {email}")

        if not etu.compte_bloque_reset:
            self.stdout.write(self.style.WARNING(f"⚠️ Le compte {etu.email} n'était pas bloqué."))
            return

        etu.compte_bloque_reset = False
        etu.tentatives_reset = 5
        etu.save(update_fields=["compte_bloque_reset", "tentatives_reset"])

        self.stdout.write(self.style.SUCCESS(f"✅ Compte de {etu.email} débloqué manuellement avec succès."))