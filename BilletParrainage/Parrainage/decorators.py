from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from .models import EtudiantParrainage

# ✅ Décorateur 1 : L'utilisateur doit être inscrit
def inscription_requise(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        token = request.session.get('etudiant_token')
        if not token:
            messages.warning(request, "⚠️ Vous devez d'abord vous inscrire pour accéder à cette page.")
            return redirect('inscription')
        return view_func(request, *args, **kwargs)
    return wrapper


# ✅ Décorateur 2 : L'utilisateur doit avoir vérifié son code
def verification_requise(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        token = request.session.get('etudiant_token')
        if not token:
            messages.warning(request, "⚠️ Vous devez d'abord vous inscrire.")
            return redirect('inscription')

        try:
            etudiant = EtudiantParrainage.objects.get(token=token)
        except EtudiantParrainage.DoesNotExist:
            messages.error(request, "❌ Étudiant introuvable. Réinscrivez-vous.")
            return redirect('inscription')

        if not etudiant.est_verifie:
            messages.warning(request, "🔒 Vous devez d'abord vérifier votre adresse e-mail.")
            return redirect('verification', token=etudiant.token)

        return view_func(request, *args, **kwargs)
    return wrapper


from django.shortcuts import redirect
from .models import EtudiantParrainage

def etudiant_connecte_requis(view_func):
    def wrapper(request, *args, **kwargs):
        token = request.session.get('etudiant_token') 
        if not token:
            return redirect('inscription')
        try:
            EtudiantParrainage.objects.get(token=token)
        except EtudiantParrainage.DoesNotExist:
            return redirect('inscription')
        return view_func(request, *args, **kwargs)
    return wrapper


from django.shortcuts import redirect
from django.urls import reverse

def etudiant_non_connecte_requis(view_func):
    """Empêche l’accès à la page de connexion si déjà connecté"""
    def _wrapped_view(request, *args, **kwargs):
        token = request.session.get('etudiant_token')
        if token:
            # L’étudiant est déjà connecté → redirection directe
            return redirect(reverse('dashboard', kwargs={'token': token}))
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view

# decorators.py
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from Parrainage.models import EtudiantParrainage

def reset_code_requis(view_func):
    """
    🔒 Décorateur : empêche l’accès direct à la page de réinitialisation de mot de passe
    sans validation préalable du code reçu par e-mail.
    """
    @wraps(view_func)
    def _wrapped_view(request, token, *args, **kwargs):
        # Vérifie si un étudiant correspond au token fourni
        try:
            etudiant = EtudiantParrainage.objects.get(token=token)
        except EtudiantParrainage.DoesNotExist:
            messages.error(request, "Compte introuvable ou invalide.")
            return redirect('inscription')

        # Vérifie que la session a bien la clé 'reset_autorise' et qu’elle correspond à ce token
        if request.session.get("reset_autorise_token") != token:
            messages.error(request, "🚫 Accès non autorisé. Veuillez d’abord vérifier votre code.")
            return redirect('verifier_code_reset', token=token)

        # Vérifie aussi que le compte n’est pas bloqué
        if etudiant.compte_bloque_reset:
            messages.error(request, "🚫 Ce compte est actuellement bloqué. Réessayez plus tard.")
            return redirect('compte_bloque', token=token)

        # ✅ Tout est bon : accès autorisé
        return view_func(request, token, *args, **kwargs)

    return _wrapped_view