from django.urls import path
from . import views

urlpatterns = [
    path('inscription/', views.inscription_view, name='inscription'),
    path('verification/<str:token>/', views.verification_view, name='verification'),
    path('renvoyer_code/<str:token>/', views.renvoyer_code, name='renvoyer_code'),
    path('annuler/<str:token>/', views.annuler_inscription_view, name='annuler_inscription'),
    path('verrouillage/', views.verrouillage_view, name='verrouillage'),
    path('deconnexion/<str:token>/', views.deconnexion_view, name='deconnexion'),
    path('profil/<str:token>/', views.profil_view, name='profil'),
    path('dashboard/<str:token>/', views.dashboard_view, name='dashboard'),
    path('reactivation/<str:token>/', views.reactiver_compte_view, name='reactiver_compte'),
    path("connexion/", views.connexion_view, name="connexion"),
    path("", views.home_view, name="accueil"),
    path("mention/", views.mention_view, name="mention"),
    path('reinitialiser/<str:token>/', views.demander_reinitialisation_view, name='demander_reinitialisation'),
    path('verifier-code-reset/<str:token>/', views.verifier_code_reset_view, name='verifier_code_reset'),
    path('reset-password/<str:token>/', views.reset_password_view, name='reset_password'),

    # plus tard:
    # path('generer_billet/<str:email>/', views.generer_billet, name='generer_billet'),
    # if not etudiant.est_verifie:
    #messages.error(request, "Vous devez d'abord vérifier votre compte.")
    #return redirect('verification', email=etudiant.email)
]