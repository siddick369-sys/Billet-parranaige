from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

import threading
from django.utils import timezone

def envoyer_code_verification(etudiant):
    def _send():
        sujet = "Votre code de vérification - Billet de Parrainage IUT Ngaoundéré"
        from_email = "9f4b2a001@smtp-brevo.com"  # Ton e-mail d’envoi
        to = [etudiant.email]
        # 🧠 1️⃣ — Génère le contenu HTML à partir du template
        html_message = render_to_string('email_template.html', {
            'prenom': etudiant.prenom,
            'code': etudiant.code_verification,
            'verification_url': f"https://billet-parranaige-iut.onrender.com/verification/{etudiant.token}/",
            'current_year': timezone.now().year,
        })
        plain_message = strip_tags(html_message)
        # 📨 3️⃣ — Envoie le mail
        print(f"host: {settings.EMAIL_HOST}")
        print(f"host: {settings.EMAIL_PORT}")
        print(f"host: {settings.EMAIL_USE_TLS}")
        print(f"host: {settings.EMAIL_HOST_USER}")
        send_mail(
            subject=sujet,
            message=plain_message,     # version texte
            from_email=from_email,
            recipient_list=to,
            html_message=html_message  # version HTML (ton template)
        )
    
    threading.Thread(target=_send).start()
    
    
    
    