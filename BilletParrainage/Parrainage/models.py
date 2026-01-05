from email.message import EmailMessage
import threading
from django.conf import settings
from django.db import models

# Create your models here.
import random

from django.core.mail import send_mail
from datetime import datetime, timedelta
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
import hashlib
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
import platform, hashlib, random
class EtudiantInscrit(models.Model):
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    matricule = models.CharField(max_length=20, unique=True)
    mention = models.CharField(max_length=100)
    parcours = models.CharField(max_length=30)
    email = models.EmailField(max_length=191,unique=True)

    def __str__(self):
        return f"{self.nom} {self.prenom} ({self.matricule})"


class EtudiantParrainage(models.Model):
    STATUTS = [
        ('en attente','en attente de verification'),
        ('verifie','Vérifié'),
        ('annule','Annulé'),
    ]
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    matricule = models.CharField(max_length=20, unique=True)
    mention = models.CharField(max_length=100)
    parcours = models.CharField(max_length=100)
    email = models.EmailField(max_length=131,unique=True)
    telephone = models.CharField(max_length=15)
    date_inscription = models.DateTimeField(auto_now_add=True)

    # Champs pour la vérification
    code_verification = models.CharField(max_length=6, blank=True, null=True)
    date_code_genere = models.DateTimeField(blank=True, null=True)
    dernier_envoi_code = models.DateTimeField(blank=True, null=True)
    est_verifie = models.BooleanField(default=False)
    statut = models.CharField(max_length=20,choices=STATUTS,default='en attente')
    adresse_ip = models.GenericIPAddressField(null=True, blank=True)
    token = models.CharField(max_length=128,unique=True,blank=True,null=True)
    mot_de_passe = models.CharField(max_length=128, blank=True, null=True)
    tentatives_restantes = models.IntegerField(default=5)
    date_derniere_tentative = models.DateTimeField(blank=True, null=True)
    compte_bloque = models.BooleanField(default=False)
    annule_auto = models.BooleanField(default=False)  # ✅ Pour marquer une annulation automatique
    code_reactivation = models.CharField(max_length=6, blank=True, null=True)
    code_reset = models.CharField(max_length=6, null=True, blank=True)
    date_reset_genere = models.DateTimeField(null=True, blank=True)
    tentatives_reset = models.IntegerField(default=5)
    compte_bloque_reset = models.BooleanField(default=False)
    date_blocage_reset = models.DateTimeField(null=True, blank=True)
    est_present = models.BooleanField(default=False)  # ✅ pour savoir si l’étudiant est présent

    mot_de_passe_clair = models.CharField(max_length=50, blank=True, null=True)  # ⚠️ À usage d’affichage uniquement

    
    def enregistrer_echec_reset(self, request):
        """Gère les échecs de réinitialisation de mot de passe"""
        self.tentatives_reset -= 1
        self.save(update_fields=['tentatives_reset'])

        if self.tentatives_reset <= 0:
            self.compte_bloque_reset = True
            self.est_verifie = False
            self.save(update_fields=['compte_bloque_reset', 'est_verifie'])

            ip = request.META.get('REMOTE_ADDR', 'Inconnue')
            user_agent = request.META.get('HTTP_USER_AGENT', 'Inconnu')
            date = timezone.localtime(timezone.now()).strftime("%d/%m/%Y à %Hh%M")

            # 1️⃣ Enregistrement dans le journal local
            JournalActivite.objects.create(
                utilisateur=None,
                action="Blocage de compte (réinitialisation)",
                modele_concerne="EtudiantParrainage",
                objet_concerne=f"{self.nom} {self.prenom} ({self.email})",
                description=f"Tentatives échouées (5/5). IP : {ip} — Appareil : {user_agent}",
            )

            # 2️⃣ Envoi d’un mail d’alerte à l’admin
            def _send_admin_alert():
                context = {'etudiant': self, 'ip': ip, 'user_agent': user_agent, 'date': date}
                html_message = render_to_string('emails/admin_reset_alerte.html', context)
                plain_message = (
                    f"Alerte sécurité : Le compte {self.nom} {self.prenom} ({self.email}) a été bloqué "
                    f"après 5 échecs de réinitialisation.\nIP : {ip}\nAppareil : {user_agent}\nDate : {date}"
                )

                send_mail(
                    subject="🚨 Alerte Sécurité — Blocage de compte",
                    message=plain_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[settings.ADMINS[0][1]],  # adresse e-mail admin
                    html_message=html_message,
                    fail_silently=True,
                )

            threading.Thread(target=_send_admin_alert).start()
            try:
                JournalActivite.objects.create(
                utilisateur=None,
                action="Blocage après 5 échecs de code reset",
                modele_concerne="EtudiantParrainage",
                objet_concerne=f"{self.nom} {self.prenom}",
                description=f"Compte bloqué pour {self.email} suite à 5 codes de réinitialisation erronés.",
            )
            except Exception:
                pass

            return  # On s’arrête ici, le compte est bloqué

    # 🔹 5️⃣ Si le compte n’est pas encore bloqué, on sauvegarde juste le nombre de tentatives
        self.save(update_fields=['tentatives_reset'])

    # 🔹 6️⃣ Journalisation simple de l’échec
        try:
            JournalActivite.objects.create(
            utilisateur=None,
            action="Échec de saisie de code reset",
            modele_concerne="EtudiantParrainage",
            objet_concerne=f"{self.nom} {self.prenom}",
            description=f"Tentative échouée de réinitialisation pour {self.email}. "
                        f"Il reste {self.tentatives_reset} tentatives.",
        )
        except Exception:
            pass
    def set_password(self, raw_password):
        """Hache le mot de passe et enregistre aussi la version claire (limitée)"""
        from django.contrib.auth.hashers import make_password
        self.mot_de_passe_clair = raw_password[:8] + "•••"
        self.mot_de_passe = make_password(raw_password)
        


    def check_password(self, raw_password):
        """Vérifie le mot de passe"""
        return check_password(raw_password, self.mot_de_passe)
    
    def enregistrer_tentative(self, request):
        """Décrémente le nombre de tentatives restantes et bloque le compte si nécessaire."""
        self.tentatives_restantes -= 1

        if self.tentatives_restantes <= 0:
            self.compte_bloque = True
            self.est_verifie = False

        # Génère un code de réactivation
        self.code_reactivation = str(random.randint(100000, 999999))
        self.save()
        def _send():
            # 🔍 Informations sur le terminal
            user_agent = request.META.get('HTTP_USER_AGENT', 'Inconnu')
            ip = request.META.get('REMOTE_ADDR', 'Non détectée')

            # 🔐 Contexte du message
            context = {
            'nom': self.nom,
            'prenom': self.prenom,
            'code': self.code_reactivation,
            'ip': ip,
            'user_agent': user_agent,
            'lien_reactivation': f"https://billet-parranaige-iut.onrender.com/reactiver/{self.token}/"
        }

            # ✅ Génère le contenu HTML à partir du template
            html_message = render_to_string('emails/alerte_blocage.html', context)

            # ✅ Version texte (fallback)
            message = (
            f"Tentatives suspectes détectées sur votre compte Billet de Parrainage.\n\n"
            f"Adresse IP : {ip}\nAppareil : {user_agent}\n\n"
            f"Votre compte a été temporairement bloqué.\n"
            f"Code de réactivation : {self.code_reactivation}\n"
            f"Ou cliquez ici : {context['lien_reactivation']}\n\n"
            "Université de Ngaoundéré — IUT."
        )

        # ✉️ Envoi du mail (HTML inclus)
            send_mail(
            subject="🔒 Compte bloqué — IUT de Ngaoundéré",
            message=message,  # version texte
            from_email="9f4b2a001@smtp-brevo.com",
            recipient_list=[self.email],
            html_message=html_message,  # version HTML
            fail_silently=True,
        )
        
        threading.Thread(target=_send).start()

        self.save()
    



    # -------------------- LOGIQUE --------------------
    def annuler_inscription(self):
        """Annule l’inscription de l’étudiant."""
        self.statut = 'annule'
        self.est_verifie = False
        self.save()
        
    def save(self, *args, **kwargs):
        # Génère le token seulement s'il n'existe pas encore
        if not self.token and self.email:
            self.token = hashlib.sha256(self.email.encode()).hexdigest()
        super().save(*args, **kwargs)

    def generer_code(self):
        """Génère un code aléatoire et enregistre la date d’envoi"""
        self.code_verification = str(random.randint(100000, 999999))
        self.date_code_genere = timezone.now()
        self.dernier_envoi_code = timezone.now()
        self.date_expiration_code = timezone.now() + timedelta(minutes=15)

    def code_est_valide(self):
        """Retourne True si le code est encore valide (10 minutes max)"""
        if not self.date_code_genere:
            return False
        return timezone.now() - self.date_code_genere <= timedelta(minutes=10)

    def peut_renvoyer_code(self):
        """Retourne True si au moins 60 secondes se sont écoulées depuis le dernier envoi"""
        if not self.dernier_envoi_code:
            return True
        return timezone.now() - self.dernier_envoi_code > timedelta(seconds=60)

    def delai_restant(self):
        """Renvoie le temps restant (en secondes) avant de pouvoir renvoyer un code"""
        if not self.dernier_envoi_code:
            return 0
        elapsed = timezone.now() - self.dernier_envoi_code
        restant = 60 - int(elapsed.total_seconds())
        return max(restant, 0)

    def clean(self):
        """Vérifie que les informations correspondent à un étudiant officiel"""
        try:
            EtudiantInscrit.objects.get(
                nom__iexact=self.nom.strip(),
                prenom__iexact=self.prenom.strip(),
                matricule=self.matricule.strip(),
                mention__iexact=self.mention.strip(),
                parcours__iexact=self.parcours.strip(),
                email__iexact=self.email.strip(),
            )
        except EtudiantInscrit.DoesNotExist:
            raise ValidationError(
                "Les informations ne correspondent à aucun étudiant enregistré à l'IUT de Ngaoundéré."
            )

    def __str__(self):
        return f"{self.nom} {self.prenom}"
    
    
from django.db import models
from django.contrib.auth.models import User


class JournalActivite(models.Model):
    """
    Ce modèle conserve la trace de toutes les activités effectuées
    dans le panneau d'administration Django (ajouts, suppressions,
    modifications, imports, exports, etc.)
    """

    utilisateur = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Utilisateur ayant agi"
    )
    action = models.CharField(
        max_length=100,
        verbose_name="Type d’action"
    )
    modele_concerne = models.CharField(
        max_length=100,
        verbose_name="Modèle concerné"
    )
    objet_concerne = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="Objet concerné"
    )
    description = models.TextField(
        blank=True,
        verbose_name="Description détaillée de l’action"
    )
    date_action = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date et heure de l’action"
    )

    class Meta:
        verbose_name = "Journal d’activité"
        verbose_name_plural = "Journal des activités"
        ordering = ['-date_action']  # Afficher les plus récents en premier

    def __str__(self):
        """Affichage lisible dans l’admin."""
        utilisateur = self.utilisateur.username if self.utilisateur else "Système"
        return f"[{self.date_action:%Y-%m-%d %H:%M}] {utilisateur} - {self.action}"