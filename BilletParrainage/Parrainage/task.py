from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone
from .models import EtudiantParrainage
from datetime import datetime, timedelta
from django.template.loader import render_to_string
from django.utils.html import strip_tags

@shared_task
def annuler_absents_task():
    heure_debut = timezone.make_aware(datetime(2026, 2, 10, 19, 0, 0))
    limite = heure_debut + timedelta(minutes=30)
    maintenant = timezone.now()

    if maintenant >= limite:
        absents = EtudiantParrainage.objects.filter(est_verifie=True, est_present=False, annule_auto=False)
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
            
            
            
from celery import shared_task
from django.core.cache import cache
from django.utils import timezone
import logging

logger = logging.getLogger('security')

@shared_task
def purge_blocages_expirés():
    """
    🔄 Supprime les blocages expirés à partir de la liste sauvegardée.
    """
    now = timezone.now()

    # Récupère la liste des clés suivies
    blocked_keys = cache.get('blocked_list', [])

    if not blocked_keys:
        logger.info("[CACHE] Aucun blocage enregistré à nettoyer.")
        return "Aucun blocage trouvé."

    # Supprime ceux qui ont expiré
    nettoyés = 0
    actifs = []
    for key in blocked_keys:
        if cache.get(key) is None:
            cache.delete(key)
            nettoyés += 1
        else:
            actifs.append(key)

    # Met à jour la liste
    cache.set('blocked_list', actifs, timeout=None)

    logger.info(f"[SCHEDULED] Nettoyage terminé — {nettoyés} blocages supprimés à {now:%d/%m/%Y %H:%M:%S}")
    return f"✅ {nettoyés} blocages supprimés ({len(actifs)} encore actifs)"








# tasks.py
from celery import shared_task
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from .models import EtudiantParrainage

@shared_task
def debloquer_comptes_resets():
    """
    🔁 Débloque automatiquement les comptes bloqués après 24h
    et envoie un mail d'information à l'utilisateur.
    """
    limite = timezone.now() - timezone.timedelta(hours=24)

    comptes = EtudiantParrainage.objects.filter(
        compte_bloque_reset=True,
        date_blocage_reset__lte=limite
    )

    for etu in comptes:
        etu.compte_bloque_reset = False
        etu.tentatives_reset = 5
        etu.save(update_fields=["compte_bloque_reset", "tentatives_reset"])

        # 📨 Envoi d’un e-mail pour prévenir l’étudiant
        context = {"etudiant": etu}
        html_msg = render_to_string("emails/deblocage_auto.html", context)
        plain_msg = f"Bonjour {etu.prenom}, votre compte a été automatiquement débloqué après 24h."

        send_mail(
            subject="✅ Compte débloqué automatiquement — IUT Ngaoundéré",
            message=plain_msg,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[etu.email],
            html_message=html_msg,
            fail_silently=True,
        )