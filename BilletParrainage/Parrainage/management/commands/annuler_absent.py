from django.core.management.base import BaseCommand
from django.utils import timezone
from Parrainage.models import EtudiantParrainage
from datetime import datetime, timedelta

from django.core.mail import send_mail
from django.utils import timezone
from datetime import datetime, timedelta
from django.template.loader import render_to_string
from django.utils.html import strip_tags

class Command(BaseCommand):
    help = "Annule automatiquement les réservations non confirmées après 30 minutes du début de la soirée"

    def handle(self, *args, **kwargs):
        heure_debut = timezone.make_aware(datetime(2025, 12, 25, 17, 38, 0))  # 🕖 heure du début de la soirée
        limite = heure_debut + timedelta(minutes=30)
        maintenant = timezone.now()

        if maintenant >= limite:
            absents = EtudiantParrainage.objects.filter(
                est_verifie=True,
                est_present=False,
                annule_auto=False
            )

            for etu in absents:
                etu.statut = "annule"
                etu.annule_auto = True
                etu.save()
                
                html_msg = render_to_string('emails/annulation_auto.html', {'etudiant': etu})
                plain_msg = strip_tags(html_msg)
                send_mail(
                subject="❌ Réservation annulée automatiquement — IUT Ngaoundéré",
                message=plain_msg,
                from_email="9f4b2a001@smtp-brevo.com",
                recipient_list=[etu.email],
                html_message=html_msg,
                fail_silently=True,
            )
                self.stdout.write(self.style.WARNING(f"Annulé : {etu.nom} {etu.prenom}"))

        else:
            self.stdout.write("⏳ Pas encore l’heure des annulations automatiques.")