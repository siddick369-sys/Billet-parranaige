import threading
from django.http import HttpResponseForbidden
from django.shortcuts import render
import logging
# Create your views here.

from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from .models import EtudiantParrainage
import hashlib
from django.utils import timezone
from datetime import timedelta

from django.template.loader import render_to_string
from .decorators import *



from .utils import envoyer_code_verification
import re
from django.utils import timezone
from datetime import timedelta
from django.contrib import messages
from .models import EtudiantParrainage
from django.core.cache import cache
# ------------------- INSCRIPTION -------------------
import re, hashlib
from datetime import timedelta
from django.utils import timezone
from django.core.cache import cache
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import EtudiantParrainage
from .utils import envoyer_code_verification  # si tu l’as dans un utils.py

def inscription_view(request):
    
    ip = request.META.get('REMOTE_ADDR')
    now = timezone.now()

    # 🔹 Vérifie la dernière tentative depuis cette IP
    last_attempt = cache.get(f"inscription_{ip}")
    if last_attempt and (now - last_attempt) < timedelta(seconds=60):
        messages.error(request, "⏳ Trop de tentatives, réessayez dans une minute.")
        return render(request, 'inscriptions.html')

    cache.set(f"inscription_{ip}", now, timeout=60)

    if request.method == 'POST':
        # 🔹 Récupération et nettoyage des données
        data = {k: request.POST.get(k, '').strip() for k in [
            'nom', 'prenom', 'matricule', 'mention', 'parcours', 'email', 'telephone'
        ]}

        # 🔹 Vérifie les champs vides
        champs_vides = [k for k, v in data.items() if not v]
        if champs_vides:
            messages.error(request, f"⚠️ Veuillez remplir tous les champs : {', '.join(champs_vides)}.")
            return render(request, 'inscriptions.html', {'data': data})

        # 🔹 Validation du téléphone
        if not re.match(r'^6\d{8}$', data['telephone']):
            messages.error(request, "📱 Entrez un numéro de téléphone valide (commençant par 6).")
            return render(request, 'inscriptions.html', {'data': data})

        # 🔹 Vérifie si le matricule existe déjà
        if EtudiantParrainage.objects.filter(matricule=data['matricule'], est_verifie=True).exists():
            messages.error(request, "❌ Ce matricule est déjà vérifié.")
            return render(request, 'inscriptions.html', {'data': data})
        # Vérifie le nombre de comptes associés à ce téléphone
        compte_existant = EtudiantParrainage.objects.filter(telephone=data['telephone']).count()
        if compte_existant >= 3:
            messages.error(request, "🚫 Vous avez déjà créé le nombre maximal de comptes autorisés (3).")
            return render(request, 'inscriptions.html', {'data': data})
        
        compte_ip = EtudiantParrainage.objects.filter(adresse_ip=ip).count()
        if compte_ip >= 3:
            messages.error(request, "🚫 Trop d'inscriptions depuis ce même appareil. Veuillez utiliser un autre appareil.")
            return render(request, 'inscriptions.html', {'data': data})

        # 🔹 Anti-bot honeypot
        if request.POST.get('website'):
            messages.error(request, "🚫 Détection d’un bot automatisé.")
            return render(request, 'inscriptions.html')

        # 🔹 Anti-spam IP (2 minutes)
        if EtudiantParrainage.objects.filter(
            date_inscription__gte=timezone.now() - timedelta(minutes=2),
            adresse_ip=ip
        ).exists():
            messages.error(request, "⏳ Merci d’attendre avant de recommencer.")
            return render(request, 'inscriptions.html', {'data': data})

        # 🔹 Anti-robots (temps de remplissage)
        start_time_str = request.POST.get('start_time', '0')
        try:
            start_time = int(start_time_str)
        except ValueError:
            start_time = 0

        if (timezone.now().timestamp() - start_time / 1000) < 3:
            messages.error(request, "🚫 Remplissage trop rapide, comportement suspect.")
            return render(request, 'inscriptions.html', {'data': data})

        # 🔹 Vérifie le CAPTCHA
        if request.POST.get('captcha_answer') != request.POST.get('captcha_correct'):
            messages.error(request, "🤖 Vérification échouée. Répondez correctement à la question.")
            return render(request, 'inscriptions.html', {'data': data})

        # 🔹 Vérifie email déjà utilisé
        if EtudiantParrainage.objects.filter(email=data['email']).exists():
            messages.error(request, "❌ Cet e-mail est déjà utilisé.")
            return render(request, 'inscriptions.html')

        # 🔹 Vérifie si une inscription récente non vérifiée existe
        etu_existant = EtudiantParrainage.objects.filter(email=data['email'], est_verifie=False).first()
        if etu_existant and (timezone.now() - etu_existant.date_inscription) < timedelta(minutes=10):
            messages.error(request, "📨 Vous avez déjà une inscription en attente.")
            return redirect('verification', token=etu_existant.token)

        # 🔹 Crée un nouvel étudiant
        etu = EtudiantParrainage(**data)
        etu.adresse_ip = ip

        # 🔹 Génère un token unique
        token = hashlib.sha256(etu.email.encode()).hexdigest()[:50]
        etu.token = token

        # 🔹 Définition du mot de passe
        mot_de_passe = request.POST.get('mot_de_passe')
        if mot_de_passe:
            etu.set_password(mot_de_passe)
            if etu.compte_bloque:
                messages.error(request, "🚫 Votre compte est temporairement bloqué. Réactivez-le via le code reçu par e-mail.")
                return redirect('reactiver_compte', token=etu.token)
    
        try:
            etu.clean()
            
            etu.generer_code()# Validation officielle
            etu.save()
    

            # 🔹 Envoie l’email de vérification
            envoyer_code_verification(etu)

            # 🔹 Enregistre la session et cookie
            request.session['etudiant_token'] = etu.token
            response = redirect('verification', token=etu.token)
            messages.success(request, "✅ Inscription réussie ! Un code vous a été envoyé.")
            return response

        except Exception as e:
            messages.error(request, f"❌ Erreur lors de l’inscription : {str(e)}")

    # 🔹 Affichage du formulaire vide
    return render(request, 'inscriptions.html')
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.cache import never_cache
from django.core.cache import cache
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.http import HttpResponseForbidden
from django.conf import settings
import threading, logging

logger = logging.getLogger('security')

MAX_ATTEMPTS = 5
BLOCK_DURATION = 5 * 60  # 5 minutes

@csrf_protect
@never_cache
@inscription_requise
@etudiant_connecte_requis
def verification_view(request, token):
    etu = get_object_or_404(EtudiantParrainage, token=token)

    # 🔒 Blocage des comptes verrouillés
    if etu.compte_bloque:
        messages.error(request, "🚫 Votre compte est temporairement bloqué. Réactivez-le via le mail reçu.")
        return redirect('reactiver_compte', token=etu.token)

    # 🔄 Si déjà vérifié → dashboard
    if etu.est_verifie:
        return redirect('dashboard', token=etu.token)

    cache_key = f"verify_attempts_{etu.email}"
    blocked_key = f"blocked_{etu.email}"

    # 🚫 Si bloqué → message et sortie
    if cache.get(blocked_key):
        messages.error(request, "🚫 Trop de tentatives. Réessayez dans 5 minutes.")
        return render(request, 'verification.html', {'etu': etu})

    if request.method == 'POST':
        code = request.POST.get('code', '').strip()

        if not code:
            messages.error(request, "⚠️ Veuillez entrer le code de vérification.")
        elif etu.code_verification == code and etu.code_est_valide():
            etu.est_verifie = True
            etu.save(update_fields=['est_verifie'])
            cache.delete(cache_key)

            logger.info(f"[VERIFICATION OK] {etu.email} — IP: {request.META.get('REMOTE_ADDR')}")
            messages.success(request, "🎉 Compte vérifié avec succès !")
            return redirect('dashboard', token=etu.token)
        else:
            # 🧮 Incrémente les tentatives
            attempts = cache.get(cache_key, 0) + 1
            cache.set(cache_key, attempts, timeout=BLOCK_DURATION)

            if attempts >= MAX_ATTEMPTS:
                # 🔒 Bloque l’utilisateur pour 5 minutes
                cache.set(blocked_key, True, timeout=BLOCK_DURATION)
                # 🔹 Ajoute cette ligne :
                blocked_keys = cache.get('blocked_list', [])
                if blocked_key not in blocked_keys:
                    blocked_keys.append(blocked_key)
                    cache.set('blocked_list', blocked_keys, timeout=None)
                logger.warning(f"[SECURITY] Trop de tentatives pour {etu.email} — IP: {request.META.get('REMOTE_ADDR')}")

                # 📨 Envoi d’un e-mail à l’administrateur
                def _send_admin_alert():
                    context = {
                        'etudiant': etu,
                        'ip': request.META.get('REMOTE_ADDR', 'Inconnue'),
                        'user_agent': request.META.get('HTTP_USER_AGENT', 'Inconnu'),
                    }
                    html_msg = render_to_string('emails/alerte_admin_tentatives.html', context)
                    plain_msg = strip_tags(html_msg)
                    send_mail(
                        subject="🚨 Trop de tentatives de vérification — Billet Parrainage IUT",
                        message=plain_msg,
                        from_email="siddick369@gmail.com",
                        recipient_list=[settings.ADMINS[0][1]],
                        html_message=html_msg,
                        fail_silently=True,
                    )

                threading.Thread(target=_send_admin_alert).start()

                messages.error(request, "🚫 Trop de tentatives infructueuses. Réessayez dans 5 minutes.")
                return render(request, 'verification.html', {'etu': etu})

            else:
                restants = MAX_ATTEMPTS - attempts
                messages.error(request, f"❌ Code incorrect ({restants} essais restants).")

    return render(request, 'verification.html', {
        'etu': etu,
        'temps_restant': etu.delai_restant(),
    })
# ------------------- RENVOYER LE CODE -------------------
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib import messages
from .models import EtudiantParrainage
from .utils import envoyer_code_verification
from django.utils import timezone
@inscription_requise
@etudiant_connecte_requis
def renvoyer_code(request, token):
    """
    Permet à un étudiant de redemander un code de vérification via son token sécurisé.
    """
    etu = get_object_or_404(EtudiantParrainage, token=token)
    if etu.compte_bloque:
        messages.error(request, "🚫 Votre compte est temporairement bloqué. Réactivez-le via le code reçu par e-mail.")
        return redirect('reactiver_compte', token=etu.token)
    

    # Si l’étudiant est déjà vérifié, inutile de renvoyer un code
    if etu.est_verifie:
        messages.info(request, "✅ Votre compte est déjà vérifié, vous n’avez plus besoin de code.")
        return render(request, 'verification.html', {'etu': etu})

    # Vérifie si le délai minimum est respecté
    if not etu.peut_renvoyer_code():
        restant = etu.delai_restant()
        messages.error(request, f"⏳ Veuillez patienter {restant} secondes avant de demander un nouveau code.")
        return render(request, 'verification.html', {'etu': etu})

    # Génère un nouveau code
    etu.generer_code()
    etu.dernier_envoi_code = timezone.now()
    etu.save(update_fields=['code_verification', 'dernier_envoi_code'])

    # Envoie le mail
    envoyer_code_verification(etu)

    messages.success(request, f"📩 Un nouveau code a été envoyé à votre adresse e-mail ({etu.email}).")
    return render(request, 'verification.html', {'etu': etu})

from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from .models import EtudiantParrainage
@verification_requise
@etudiant_connecte_requis
def annuler_inscription_view(request, token):
    etudiant = get_object_or_404(EtudiantParrainage, token=token)
    if etudiant.compte_bloque:
        messages.error(request, "🚫 Votre compte est temporairement bloqué. Réactivez-le via le code reçu par e-mail.")
        return redirect('reactiver_compte', token=etudiant.token)
    

    if request.method == "POST":
        mot_de_passe = request.POST.get("mot_de_passe", "").strip()

        if etudiant.check_password(mot_de_passe):
            etudiant.annuler_inscription()
            messages.success(request, "✅ Votre inscription a été annulée avec succès.")
            return redirect('dashboard',token=etudiant.token)
        else:
            etudiant.enregistrer_tentative(request)
            messages.error(request, f"❌ Mot de passe incorrect. Tentatives restantes : {etudiant.tentatives_restantes}")
            return redirect('annuler_inscription', token=token)

    return render(request, "dashboard.html", {"etudiant": etudiant})
from django.shortcuts import render

def test_404(request):
    return render(request, '404.html', status=404)

def test_500(request):
    return render(request, '500.html', status=500)

def test_403(request):
    return render(request, '403.html', status=403)

def test_400(request):
    return render(request, '400.html', status=400)

from django.shortcuts import render
from django.contrib import messages

def verrouillage_view(request):
    messages.error(request, "🚫 Votre compte est temporairement bloqué pour des raisons de sécurité. Réessayez dans 10 minutes.")
    return render(request, 'security/lockout.html',status=403)

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import EtudiantParrainage


import qrcode
import io
import base64
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import EtudiantParrainage
@etudiant_connecte_requis
def dashboard_view(request, token):
    """Affiche le billet avec QR code redirigeant vers le profil"""
    etudiant = get_object_or_404(EtudiantParrainage, token=token)
    if etudiant.compte_bloque:
        messages.error(request, "🚫 Votre compte est temporairement bloqué. Réactivez-le via le code reçu par e-mail.")
        return redirect('reactiver_compte', token=etudiant.token)
    

    if not etudiant.est_verifie:
        messages.warning(request, "⚠️ Vous devez d’abord vérifier votre compte avant d’accéder à votre billet.")
        return redirect('verification', token=token)
    
    raw_signature = f"{etudiant.token}{settings.SCAN_SECURITY_KEY}"
    signature = hashlib.sha256(raw_signature.encode()).hexdigest()

    # 🔗 Le QR code contient le lien avec la signature
    profil_url = request.build_absolute_uri(f"/profil/{etudiant.token}/?sig={signature}")


    qr = qrcode.make(profil_url)
    buffer = io.BytesIO()
    qr.save(buffer, format='PNG')
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()

    return render(request, "dashboard.html", {
        "etudiant": etudiant,
        "qr_code": qr_base64
    })
    
from django.shortcuts import render, get_object_or_404
from .models import EtudiantParrainage
def profil_view(request, token):
    """
    Page publique consultée via le QR code.
    Affiche le nom, prénom, email et une version partielle du mot de passe.
    """
    etudiant = get_object_or_404(EtudiantParrainage, token=token)

    if etudiant.compte_bloque:
        messages.error(request, "🚫 Votre compte est temporairement bloqué. Réactivez-le via le code reçu par e-mail.")
        return redirect('reactiver_compte', token=etudiant.token)

    if request.method == "POST":
        # 🔐 Gestion des tentatives du mot de passe vigile
        ip = request.META.get('REMOTE_ADDR', 'inconnue')
        key = f"vigile_attempts_{ip}"
        tentatives = cache.get(key, 0)

        if tentatives >= 5:
            # ⚠️ Trop de tentatives — envoyer un mail d’alerte à l’admin
            def _send_alert():
                context = {
                    'ip': ip,
                    'user_agent': request.META.get('HTTP_USER_AGENT', 'Inconnu'),
                    'etudiant': etudiant,
                }
                html_message = render_to_string('emails/alerte_vigile.html', context)
                message = (
                    f"⚠️ Tentatives multiples de mot de passe du vigile détectées.\n\n"
                    f"Adresse IP : {context['ip']}\n"
                    f"Appareil : {context['user_agent']}\n"
                    f"Étudiant concerné : {etudiant.nom} {etudiant.prenom}\n\n"
                    "Veuillez vérifier s’il ne s’agit pas d’un accès non autorisé."
                )

                send_mail(
                    subject="🚨 Tentatives suspectes — Mot de passe du vigile",
                    message=message,
                    from_email="siddick369@gmail.com",
                    recipient_list=[settings.ADMINS[0][1]],  # Premier admin défini
                    html_message=html_message,
                    fail_silently=True,
                )

            threading.Thread(target=_send_alert).start()
            return HttpResponseForbidden("🚫 Trop de tentatives infructueuses. Accès bloqué 5 minutes.")

        # 🔸 Vérification du mot de passe du vigile
        code_vigile = request.POST.get("code_vigile", "").strip()
        if code_vigile != settings.VIGILE_SECRET_CODE:
            cache.set(key, tentatives + 1, timeout=300)  # 🔁 blocage pendant 5 minutes
            messages.error(request, "❌ Mot de passe du vigile incorrect.")
            return render(request, 'profil.html', {'etudiant': etudiant})

        # ✅ Si correct, on réinitialise le compteur d’échecs
        cache.delete(key)

        # 🔹 Marquer la présence
        if etudiant.est_present:
            messages.warning(request, "⚠️ Cet étudiant a déjà été marqué présent.")
            return render(request, 'profil.html', {'etudiant': etudiant})

        etudiant.est_present = True
        etudiant.date_presence = timezone.now()
        etudiant.save()

        # 🔹 Envoi d’e-mail de confirmation (dans un thread)
        def _send_confirmation():
            context = {
                'prenom': etudiant.prenom,
                'nom': etudiant.nom,
                'date': timezone.localtime(etudiant.date_presence).strftime("%d/%m/%Y à %Hh%M"),
            }
            html_message = render_to_string('emails/presence_confirmee.html', context)
            send_mail(
                subject="🎉 Confirmation de présence — Soirée de Parrainage IUT",
                message=f"Bonjour {etudiant.prenom}, votre présence a été confirmée.",
                from_email="siddick369@gmail.com",
                recipient_list=[etudiant.email],
                html_message=html_message,
                fail_silently=True,
            )

        threading.Thread(target=_send_confirmation).start()
        messages.success(request, "✅ Présence confirmée et e-mail envoyé à l'étudiant.")
        return redirect('profil', token=etudiant.token)

    # 🔏 Vérifie la signature QR code
    sig = request.GET.get("sig")
    expected_sig = hashlib.sha256(f"{etudiant.token}{settings.SCAN_SECURITY_KEY}".encode()).hexdigest()
    if sig != expected_sig:
        return HttpResponseForbidden("⛔ Accès non autorisé — QR code invalide ou modifié.")

    # 🔹 Tronquer le mot de passe (affichage partiel)
    mot_de_passe_clair = getattr(etudiant, 'mot_de_passe_clair', None)
    mot_de_passe_tronque = (
        mot_de_passe_clair[:3] + "•••••" + mot_de_passe_clair[-2:]
        if mot_de_passe_clair and len(mot_de_passe_clair) > 5
        else "•••••"
    )

    context = {
        "etudiant": etudiant,
        "mot_de_passe_clair": mot_de_passe_tronque,
    }
    return render(request, "profil.html", context)

from django.shortcuts import redirect
from django.contrib import messages
@etudiant_connecte_requis
def deconnexion_view(request,token):
    
    etudiant = get_object_or_404(EtudiantParrainage, token=token)
    
    if etudiant.compte_bloque:
        messages.error(request, "🚫 Votre compte est temporairement bloqué. Réactivez-le via le code reçu par e-mail.")
        return redirect('reactiver_compte', token=etudiant.token)
    """
    Supprime la session et le cookie de l’étudiant.
    Redirige ensuite vers la page d’inscription.
    """

    # 🧹 Supprime la session et le cookie
    request.session.flush()
    

    messages.success(request, "👋 Vous avez été déconnecté avec succès.")
    return redirect('connexion')
    


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import EtudiantParrainage

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.core.cache import cache
from django.views.decorators.csrf import csrf_protect
from django.conf import settings
import threading
from django.core.mail import send_mail
from django.template.loader import render_to_string

@csrf_protect
@inscription_requise
def reactiver_compte_view(request, token):
    """
    Vue sécurisée pour réactiver un compte bloqué après 5 tentatives infructueuses.
    Inclut :
    - Limitation des tentatives de réactivation
    - Expiration du code de réactivation
    - Journalisation et alerte admin si abus
    """
    etudiant = get_object_or_404(EtudiantParrainage, token=token)

    # 🧱 Vérifie que le compte est bien bloqué
    if not etudiant.compte_bloque:
        messages.warning(request, "⚠️ Ce compte n'est pas bloqué. Accès non nécessaire.")
        return redirect('dashboard', token=etudiant.token)

    # 🕒 Vérifie si le code de réactivation est encore valide (15 minutes)
    if etudiant.date_code_genere and timezone.now() - etudiant.date_code_genere > timezone.timedelta(minutes=15):
        messages.error(request, "⏰ Le code de réactivation a expiré. Veuillez demander un nouveau.")
        return redirect('inscription')

    # 🔐 Gestion des tentatives par adresse IP
    ip = request.META.get('REMOTE_ADDR', 'inconnue')
    cache_key = f"reactivation_attempts_{ip}"
    attempts = cache.get(cache_key, 0)

    if attempts >= 5:
        # 🚨 Alerte admin si abus
        def _send_alert():
            context = {
                'ip': ip,
                'user_agent': request.META.get('HTTP_USER_AGENT', 'Inconnu'),
                'etudiant': etudiant,
            }
            html_message = render_to_string('emails/alerte_reactivation.html', context)
            message = (
                f"Trop de tentatives de réactivation détectées.\n\n"
                f"Adresse IP : {ip}\n"
                f"Étudiant : {etudiant.nom} {etudiant.prenom}\n"
                f"Appareil : {context['user_agent']}\n\n"
                f"Action automatique : tentative bloquée pendant 10 minutes."
            )

            send_mail(
                subject="🚨 Tentatives suspectes de réactivation",
                message=message,
                from_email="siddick369@gmail.com",
                recipient_list=[settings.ADMINS[0][1]],
                html_message=html_message,
                fail_silently=True,
            )

        threading.Thread(target=_send_alert).start()
        return render(request, 'erreurs/trop_tentatives.html', status=403)

    # 🧠 Si formulaire soumis
    if request.method == 'POST':
        code = request.POST.get('code', '').strip()

        if not code:
            messages.error(request, "Veuillez entrer le code de réactivation.")
            return render(request, 'reactivation.html', {'etudiant': etudiant})

        # Mauvais code → incrémenter le compteur
        if etudiant.code_reactivation != code:
            cache.set(cache_key, attempts + 1, timeout=600)  # 10 min de blocage
            messages.error(request, "❌ Code de réactivation invalide.")
            return render(request, 'reactivation.html', {'etudiant': etudiant})

        # ✅ Code correct
        etudiant.compte_bloque = False
        etudiant.est_verifie = True
        etudiant.tentatives_restantes = 5
        etudiant.code_reactivation = None
        etudiant.save()

        cache.delete(cache_key)  # Réinitialise le compteur d’échec
        request.session.flush()  # Supprime anciennes sessions
        messages.success(request, "✅ Compte réactivé avec succès. Vous pouvez reprendre vos actions.")
        return redirect('dashboard', token=etudiant.token)

    return render(request, 'reactivation.html', {'etudiant': etudiant})


from django.shortcuts import render, redirect
from django.contrib import messages
from .models import EtudiantParrainage

def connexion_view(request):
    ip = request.META.get('REMOTE_ADDR')
    now = timezone.now()

    # Vérifie le nombre de tentatives pour cette IP
    tentatives = cache.get(f"tentatives_{ip}", 0)
    blocage = cache.get(f"blocage_{ip}")

    if blocage and (now - blocage) < timedelta(minutes=5):
        messages.error(request, "🚫 Trop de tentatives, réessayez dans 5 minutes.")
        return render(request, "connexion.html")
    
    """
    Vue pour permettre à un étudiant déjà inscrit et vérifié
    de se reconnecter à son dashboard.
    """
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        mot_de_passe = request.POST.get("mot_de_passe", "").strip()

        if not email or not mot_de_passe:
            messages.error(request, "⚠️ Veuillez remplir tous les champs.")
            return render(request, "connexion.html")

        try:
            etu = EtudiantParrainage.objects.get(email=email)
        except EtudiantParrainage.DoesNotExist:
            messages.error(request, "❌ Aucun compte trouvé avec cet email.")
            return render(request, "connexion.html")
        
        cache.set(f"tentative_{ip}",tentatives + 1, timeout=600)
        if tentatives + 1 >= 5:
            cache.set(f"blocage_{ip}", now, timeout=300)
            return render(request, "connexion.html")

        # Vérifie le mot de passe
        if not etu.check_password(mot_de_passe):
            messages.error(request, "🔒 Mot de passe incorrect.")
            return render(request, "connexion.html")
        
        cache.set(f"tentatives_{ip}", tentatives + 1, timeout=600)
        if tentatives + 1 >= 5:
            cache.set(f"blocage_{ip}", now, timeout=300)
            return render(request, "connexion.html")

        # Réinitialise les tentatives après succès
        cache.delete(f"tentatives_{ip}")
        
        # 🔹 Anti-bot honeypot
        if request.POST.get('website'):
            messages.error(request, "🚫 Détection d’un bot automatisé.")
            return render(request, 'inscriptions.html')


        # Vérifie si le compte est bloqué
        if getattr(etu, "compte_bloque", False):
            messages.error(request, "🚫 Ce compte est temporairement bloqué. Vérifiez vos emails.")
            return render(request, "connexion.html")

        # Connexion réussie : crée la session
        request.session['etudiant_token'] = etu.token
        messages.success(request, f"🎉 Bienvenue {etu.prenom} !")
        return redirect('dashboard', token=etu.token)
    

    return render(request, "connexion.html")


from django.shortcuts import render
from django.template import RequestContext

def csrf_failure_view(request, reason=""):
    """Affiche une page CSRF stylisée"""
    context = {'reason': reason}
    response = render(request, 'csrf_403.html', context)
    response.status_code = 403
    return response



import threading, random
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings

def envoyer_code_reset(etudiant):
    """Envoie le code de réinitialisation par e-mail en thread séparé"""
    def _send():
        context = {
            'prenom': etudiant.prenom,
            'nom': etudiant.nom,
            'code': etudiant.code_reset,
        }
        html_message = render_to_string('emails/reset_code.html', context)
        message = f"Bonjour {etudiant.prenom},\n\nVotre code de réinitialisation est : {etudiant.code_reset}\n\nUniversité de Ngaoundéré — IUT"
        send_mail(
            subject="🔐 Code de réinitialisation de mot de passe — IUT Ngaoundéré",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[etudiant.email],
            html_message=html_message,
            fail_silently=True,
        )
    threading.Thread(target=_send).start()
    
    
    
from datetime import timedelta

@etudiant_connecte_requis
def demander_reinitialisation_view(request, token):
    etudiant = get_object_or_404(EtudiantParrainage, token=token)

    if etudiant.compte_bloque_reset and timezone.now() < (etudiant.date_blocage_reset + timedelta(days=1)):
        messages.error(request, "🚫 Votre compte est temporairement bloqué suite à des tentatives échouées.")
        return redirect('dashboard', token=etudiant.token)

    # Génère un code à 6 chiffres
    etudiant.code_reset = str(random.randint(100000, 999999))
    etudiant.date_reset_genere = timezone.now()
    etudiant.tentatives_reset = 5
    etudiant.save()

    envoyer_code_reset(etudiant)

    messages.info(request, "📧 Un code de réinitialisation vous a été envoyé par e-mail.")
    return redirect('verifier_code_reset', token=etudiant.token)



from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone
from django.conf import settings
import threading

from .models import EtudiantParrainage


def verifier_code_reset_view(request, token):
    """
    Vérifie le code de réinitialisation envoyé par e-mail.
    - Décrémentation des tentatives
    - Blocage temporaire après 5 échecs
    - Alerte admin + utilisateur
    - Affichage du modal dans le dashboard
    """
    etudiant = get_object_or_404(EtudiantParrainage, token=token)

    # 🚫 1️⃣ Vérifie si le compte est bloqué
    if etudiant.compte_bloque_reset:
        # Si 24h sont passées → déblocage automatique
        if etudiant.date_blocage_reset and timezone.now() - etudiant.date_blocage_reset > timezone.timedelta(hours=24):
            etudiant.compte_bloque_reset = False
            etudiant.tentatives_reset = 5
            etudiant.save(update_fields=["compte_bloque_reset", "tentatives_reset"])
        else:
            # 🔒 Toujours bloqué → affiche la page de blocage
            return render(request, "compte_bloque.html", {"etudiant": etudiant})

    # 🧩 2️⃣ Si le formulaire est soumis
    if request.method == "POST":
        code_saisi = request.POST.get("code", "").strip()

        if not code_saisi:
            messages.error(request, "⚠️ Veuillez entrer le code reçu par e-mail.")
            return render(request, "dashboard.html", {"etudiant": etudiant})

        # ✅ 3️⃣ Si le code correspond
        if code_saisi == etudiant.code_reset:
            etudiant.tentatives_reset = 5  # Réinitialise les tentatives
            etudiant.save(update_fields=["tentatives_reset"])
            messages.success(request, "✅ Code vérifié avec succès ! Vous pouvez réinitialiser votre mot de passe.")
            request.session["reset_autorise_token"] = etudiant.token
            return redirect('reset_password', token=etudiant.token)

        # ❌ 4️⃣ Si le code est incorrect → décrémente et enregistre l’échec
        etudiant.tentatives_reset -= 1
        etudiant.save(update_fields=["tentatives_reset"])
        etudiant.enregistrer_echec_reset(request)

        # 🚫 5️⃣ Si le compte vient d’être bloqué
        if etudiant.compte_bloque_reset:
            def _send_alert():
                context = {
                    'etudiant': etudiant,
                    'ip': request.META.get('REMOTE_ADDR', 'Inconnue'),
                    'user_agent': request.META.get('HTTP_USER_AGENT', 'Inconnu'),
                }
                html_msg = render_to_string('emails/reset_bloque.html', context)
                plain_msg = (
                    f"Trop de tentatives échouées pour {etudiant.email}. "
                    "Le compte est bloqué pour 24h."
                )
                send_mail(
                    subject="🚨 Compte bloqué — Trop de tentatives de réinitialisation",
                    message=plain_msg,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[etudiant.email, settings.ADMINS[0][1]],
                    html_message=html_msg,
                    fail_silently=True,
                )

            threading.Thread(target=_send_alert).start()

            messages.error(request, "🚫 Trop de tentatives. Votre compte est bloqué pendant 24 heures.")
            return render(request, "compte_bloque.html", {"etudiant": etudiant})

        # ⚠️ 6️⃣ Si juste une erreur simple
        messages.error(request, f"❌ Code incorrect. Tentatives restantes : {etudiant.tentatives_reset}")

    # 🧾 7️⃣ Retour au dashboard (où le modal sera réaffiché automatiquement)
    return render(request, "dashboard.html", {"etudiant": etudiant})

import threading
from django.utils import timezone
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
@reset_code_requis
def reset_password_view(request, token):
    etudiant = get_object_or_404(EtudiantParrainage, token=token)

    if request.method == "POST":
        new_password = request.POST.get("password", "").strip()
        confirm = request.POST.get("confirm_password", "").strip()

        if new_password != confirm:
            messages.error(request, "⚠️ Les mots de passe ne correspondent pas.")
            return render(request, "reset.html", {"etudiant": etudiant})

        if len(new_password) < 8:
            messages.error(request, "🔒 Le mot de passe doit contenir au moins 8 caractères.")
            return render(request, "reset.html", {"etudiant": etudiant})

        etudiant.set_password(new_password)
        etudiant.code_reset = None
        etudiant.save()

        # ✉️ Envoi du mail de confirmation dans un thread
        def _send_confirmation():
            context = {
                'prenom': etudiant.prenom,
                'nom': etudiant.nom,
                'date': timezone.localtime(timezone.now()).strftime("%d/%m/%Y à %Hh%M"),
            }
            html_message = render_to_string('emails/reset_success.html', context)
            plain_message = (
                f"Bonjour {etudiant.prenom},\n\n"
                f"Votre mot de passe a été réinitialisé avec succès le {context['date']}.\n\n"
                "Si vous n'êtes pas à l'origine de cette action, contactez immédiatement le service de sécurité de l'IUT."
            )
            send_mail(
                subject="✅ Réinitialisation de mot de passe réussie — IUT Ngaoundéré",
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[etudiant.email],
                html_message=html_message,
                fail_silently=True,
            )

        threading.Thread(target=_send_confirmation).start()

        messages.success(request, "✅ Mot de passe réinitialisé avec succès ! Un e-mail de confirmation vous a été envoyé.")
        request.session.pop("reset_autorise_token", None)
        return redirect('dashboard', token=etudiant.token)

    return render(request, "reset.html", {"etudiant": etudiant})


from django.shortcuts import render
from django.utils import timezone

def home_view(request):
    """
    🏠 Page d'accueil principale du projet.
    Présente le concept, la sécurité et les capacités IA du système.
    """
    context = {
        "year": timezone.now().year,
    }
    return render(request, "home.html", context)


def mention_view(request):
    """
    🏠 Page d'accueil principale du projet.
    Présente le concept, la sécurité et les capacités IA du système.
    """
    context = {
        "year": timezone.now().year,
    }
    return render(request, "mentions.html", context)

