import threading
from django.contrib import admin

# Register your models here.

from django.contrib import admin
from import_export import resources, fields
from import_export.admin import ImportExportModelAdmin
from django.core.mail import send_mail
from django.conf import settings
from .models import EtudiantInscrit, EtudiantParrainage, JournalActivite


# ------------------ RESSOURCES IMPORT/EXPORT ------------------

class EtudiantInscritResource(resources.ModelResource):
    class Meta:
        model = EtudiantInscrit
        fields = ('id', 'nom', 'prenom', 'matricule', 'mention', 'parcours', 'email')
        export_order = fields


class EtudiantParrainageResource(resources.ModelResource):
    nom_complet = fields.Field(column_name='Nom complet')

    class Meta:
        model = EtudiantParrainage
        exclude = ('email', 'code_verification', 'date_code_genere', 'dernier_envoi_code')
        export_order = (
            'id', 'nom_complet', 'matricule', 'filiere',
            'parcours', 'telephone', 'date_inscription', 'est_verifie'
        )

    def dehydrate_nom_complet(self, etudiant):
        return f"{etudiant.nom} {etudiant.prenom}"


# ------------------ OUTIL CENTRAL DE JOURNALISATION ------------------

def enregistrer_action_admin(utilisateur, action, modele, objet, description, notifier=False):
    """Crée une entrée dans le journal et envoie une alerte si nécessaire."""
    JournalActivite.objects.create(
        utilisateur=utilisateur,
        action=action,
        modele_concerne=modele,
        objet_concerne=str(objet),
        description=description or "",
    )
    def _send():
        # 🔔 Envoi d’une alerte e-mail si action sensible
        if notifier:
            try:
                sujet = f"[ALERTE ADMIN] Action sensible détectée : {action}"
                message = (
                f"Utilisateur : {utilisateur}\n"
                f"Action : {action}\n"
                f"Modèle concerné : {modele}\n"
                f"Objet : {objet}\n"
                f"Description : {description}\n\n"
                f"Heure : (UTC) — Vérifie ton admin Django pour plus de détails."
            )
                send_mail(
                sujet,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [settings.ADMIN_ALERT_EMAIL],
                fail_silently=True,
            )
            except Exception as e:
                print(f"⚠️ Erreur d’envoi d’alerte : {e}")
    
    threading.Thread(target=_send).start()
    
    


# ------------------ ADMIN : ETUDIANT INSCRIT ------------------

@admin.register(EtudiantInscrit)
class EtudiantInscritAdmin(ImportExportModelAdmin):
    resource_class = EtudiantInscritResource
    list_display = ('nom', 'prenom', 'matricule', 'mention', 'parcours', 'email')
    search_fields = ('nom', 'prenom', 'matricule', 'email')
    list_filter = ('mention', 'parcours')

    def log_addition(self, request, object, message):
        enregistrer_action_admin(request.user, "Ajout", object._meta.model_name, object, message, notifier=True)
        super().log_addition(request, object, message)

    def log_change(self, request, object, message):
        enregistrer_action_admin(request.user, "Modification", object._meta.model_name, object, message, notifier=True)
        super().log_change(request, object, message)
    
    
    def log_deletion(self, request, object, object_repr):
        super().log_deletion(request, object, object_repr)
        try:
            enregistrer_action_admin(
            request.user,
            "Suppression",
            object._meta.model_name,
            object_repr,
            "Objet supprimé",
            notifier=True
        )
            
        except Exception as e:
            print("⚠️ Erreur de journalisation après suppression :", e)


    def export_action(self, request, *args, **kwargs):
        enregistrer_action_admin(request.user, "Export", self.model._meta.model_name, "—", "Export des données effectué", notifier=True)
        return super().export_action(request, *args, **kwargs)

    def import_action(self, request, *args, **kwargs):
        enregistrer_action_admin(request.user, "Import", self.model._meta.model_name, "—", "Import de données effectué", notifier=True)
        return super().import_action(request, *args, **kwargs)


# ------------------ ADMIN : ETUDIANT PARRAINAGE ------------------

@admin.register(EtudiantParrainage)
class EtudiantParrainageAdmin(ImportExportModelAdmin):
    resource_class = EtudiantParrainageResource
    list_display = (
        'nom', 'prenom', 'matricule', 'email', 'telephone',
        'est_verifie', 'date_inscription'
    )
    search_fields = ('nom', 'prenom', 'matricule', 'email')
    list_filter = ('mention', 'parcours', 'est_verifie')
    readonly_fields = ('code_verification', 'date_code_genere', 'dernier_envoi_code')
    import_template_name = None  # 🚫 Import désactivé (export uniquement)

    def log_addition(self, request, object, message):
        enregistrer_action_admin(request.user, "Ajout", object._meta.model_name, object, message, notifier=True)
        super().log_addition(request, object, message)

    def log_change(self, request, object, message):
        enregistrer_action_admin(request.user, "Modification", object._meta.model_name, object, message, notifier=True)
        super().log_change(request, object, message)

    def log_deletion(self, request, object, object_repr):
        enregistrer_action_admin(request.user, "Suppression", object._meta.model_name, object_repr, "Objet supprimé", notifier=True)
        super().log_deletion(request, object, object_repr)

    def export_action(self, request, *args, **kwargs):
        enregistrer_action_admin(request.user, "Export", self.model._meta.model_name, "—", "Export des données effectué", notifier=True)
        return super().export_action(request, *args, **kwargs)


# ------------------ ADMIN : JOURNAL D'ACTIVITÉS ------------------

@admin.register(JournalActivite)
class JournalActiviteAdmin(admin.ModelAdmin):
    list_display = ('date_action', 'utilisateur', 'action', 'modele_concerne', 'objet_concerne')
    search_fields = ('utilisateur__username', 'modele_concerne', 'objet_concerne', 'description')
    list_filter = ('action', 'modele_concerne', 'date_action')
    readonly_fields = ('utilisateur', 'action', 'modele_concerne', 'objet_concerne', 'description', 'date_action')

    def has_add_permission(self, request):
        return False  # Lecture seule

    def has_change_permission(self, request, obj=None):
        return False  # Lecture seule
    
    
    
from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin
from .models import JournalActivite


# ------------------ RESSOURCE : JOURNAL D'ACTIVITÉS ------------------

class JournalActiviteResource(resources.ModelResource):
    class Meta:
        model = JournalActivite
        # Export uniquement les champs nécessaires
        fields = ('date_action', 'utilisateur', 'action', 'modele_concerne', 'objet_concerne', 'description')
        export_order = fields


# ------------------ ADMIN : JOURNAL D'ACTIVITÉS ------------------

class JournalActiviteAdmin(ImportExportModelAdmin):
    resource_class = JournalActiviteResource
    list_display = ('date_action', 'utilisateur', 'action', 'modele_concerne', 'objet_concerne', 'description')
    search_fields = ('utilisateur__username', 'modele_concerne', 'objet_concerne', 'description')
    list_filter = ('action', 'modele_concerne', 'date_action')
    readonly_fields = ('utilisateur', 'action', 'modele_concerne', 'objet_concerne', 'description', 'date_action')

    # Interdire l’ajout manuel
    def has_add_permission(self, request):
        return False

    # Interdire la modification manuelle
    def has_change_permission(self, request, obj=None):
        return False

    # Interdire la suppression manuelle
    def has_delete_permission(self, request, obj=None):
        return False

    # --- Permet uniquement l'export des données ---
    def has_import_permission(self, request):
        return False  # Désactive l'import

    def has_export_permission(self, request):
        return True  # Permet l'export