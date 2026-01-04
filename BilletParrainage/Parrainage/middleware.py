from django.shortcuts import redirect
from django.urls import reverse

class VerificationInscriptionMiddleware:
    """
    Middleware qui redirige automatiquement un utilisateur
    non inscrit vers la page d'inscription.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Liste des pages où le middleware NE doit PAS rediriger
        exempt_paths = [
            reverse('inscription'),
            reverse('verification', kwargs={'token': 'dummy'}).replace('dummy/', ''),  # pour éviter les erreurs
            '/admin/',  # permet à l'admin Django de fonctionner
            '/static/', # ressources statiques
        ]

        # Récupère le token dans la session
        token = request.session.get('etudiant_token')

        # Vérifie si la page courante n’est pas exclue
        if not any(request.path.startswith(path) for path in exempt_paths):
            # Si pas de token → redirige vers inscription
            if not token:
                return redirect('inscription')

        # Continue normalement
        response = self.get_response(request)
        return response
    
    
    
from django.shortcuts import redirect
from django.urls import reverse
from .models import EtudiantParrainage
from django.shortcuts import redirect
from django.urls import reverse
from .models import EtudiantParrainage
from django.shortcuts import redirect
from django.urls import reverse
from .models import EtudiantParrainage

class AutoRedirectEtudiantMiddleware:
    """
    Redirige un étudiant déjà inscrit vers le dashboard ou la vérification
    sans créer de boucle de redirection.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        # Exemples de chemins techniques à ignorer
        exempt_paths = ['/admin/', '/static/', '/media/',reverse('accueil'),
                           reverse('inscription'),
                           reverse('connexion'),
                           ]
        

        if any(path.startswith(p) for p in exempt_paths):
            return self.get_response(request)
        
        if request.method == 'POST':
            return self.get_response(request)


        # Récupération du token en session ou cookie
        token = request.session.get('etudiant_token')

        # Si pas de token → on laisse passer l'inscription
        if not token:
            return self.get_response(request)

        try:
            etudiant = EtudiantParrainage.objects.get(token=token)
        except EtudiantParrainage.DoesNotExist:
            request.session.pop('etudiant_token', None)
            return self.get_response(request)
        

        # 🔹 Évite la boucle : ne redirige pas si déjà sur le dashboard ou profil
        if path.startswith(reverse('dashboard', kwargs={'token': etudiant.token})) or path.startswith('/profil/'):
            return self.get_response(request)
        
        if not request.session.get('etudiant_token') and '/dashboard' in request.path:
            return redirect('inscription')

        # 🔹 Si vérifié → accès direct au dashboard
        if etudiant.est_verifie:
            # S'il essaye d'aller sur inscription ou vérification
            if path.startswith(reverse('inscription')) or path.startswith(reverse('verification', kwargs={'token': 'dummy'}).replace('dummy/', '')):
                return redirect('dashboard', token=etudiant.token)

        # 🔹 S’il n’est pas vérifié → vers la page de vérification
        else:
            if not path.startswith(reverse('verification', kwargs={'token': etudiant.token})):
                return redirect('verification', token=etudiant.token)

        # Par défaut, on laisse continuer
        return self.get_response(request)
    

class NoCacheMiddleware:
    """Empêche la mise en cache pour les pages sensibles."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Ignorer fichiers statiques ou médias
        if request.path.startswith(('/static/', '/media/')):
            return response

        # Désactiver le cache sur les pages sensibles
        if request.path.startswith(('/connexion', '/dashboard', '/profil', '/verification')):
            response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
        return response
    
    
    
from django.shortcuts import redirect
from django.urls import reverse

class RedirectNewUserToHomeMiddleware:
    """
    Redirige les nouveaux visiteurs (sans session ni cookie)
    vers la page d'accueil avant toute autre page.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        # Chemins à ignorer pour éviter les boucles
        exempt_paths = [
            reverse('accueil'),
            reverse('inscription'),
            reverse('verification', kwargs={'token': 'dummy'}).replace('dummy/', ''),
            '/admin/',
            '/static/',
            '/media/',
        ]

        # Vérifie si le chemin est exclu
        if any(path.startswith(p) for p in exempt_paths):
            return self.get_response(request)
        

        # Vérifie si l’utilisateur a un token (session ou cookie)
        token = request.session.get('etudiant_token') or request.COOKIES.get('etudiant_token')
        if path == reverse('accueil'):
            return self.get_response(request)

        # ✅ Si aucun token → redirige vers la page d'accueil
        if not token:
            return redirect('accueil')

        # Sinon on continue normalement
        return self.get_response(request)