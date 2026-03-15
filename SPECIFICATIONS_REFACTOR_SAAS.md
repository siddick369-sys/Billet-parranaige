# REFACTOR SaaS Multi-Événements — Spécifications Complètes

## Plan de transformation de Billet-Parrainage en plateforme SaaS événementielle camerounaise

---

## TABLE DES MATIÈRES

1. [Restructuration des Modèles (Base de Données)](#1-restructuration-des-modèles)
2. [Système d'Authentification Multi-Rôles](#2-système-dauthentification-multi-rôles)
3. [Marketplace d'Événements](#3-marketplace-dévénements)
4. [Intégration Mobile Money](#4-intégration-mobile-money)
5. [Système de Billets Multi-Types](#5-système-de-billets-multi-types)
6. [PWA + Mode Hors-Ligne](#6-pwa--mode-hors-ligne)
7. [Bot WhatsApp](#7-bot-whatsapp)
8. [Accès USSD/SMS](#8-accès-ussdsms)
9. [Dashboard Organisateur](#9-dashboard-organisateur)
10. [Billet Solidaire (Tontine)](#10-billet-solidaire-tontine)
11. [Réseau d'Agents de Vente](#11-réseau-dagents-de-vente)
12. [Certificats de Participation](#12-certificats-de-participation)
13. [Système de Fidélité](#13-système-de-fidélité)
14. [Notifications & Communication](#14-notifications--communication)
15. [API REST Publique](#15-api-rest-publique)
16. [Refonte Frontend](#16-refonte-frontend)
17. [Infrastructure & Performance](#17-infrastructure--performance)
18. [Sécurité Renforcée](#18-sécurité-renforcée)
19. [Modifications des Fichiers Existants](#19-modifications-des-fichiers-existants)

---

## 1. RESTRUCTURATION DES MODÈLES

### Contexte actuel
Votre `models.py` contient 3 modèles liés à un seul événement :
- `EtudiantInscrit` — base officielle étudiants
- `EtudiantParrainage` — inscription au parrainage (mono-événement)
- `JournalActivite` — audit log

### Nouveaux modèles à créer

#### 1.1 `Utilisateur` (remplace le système de tokens actuel)
```
Remplace : EtudiantParrainage (partie authentification)
Pourquoi : Votre auth actuelle est artisanale (token SHA256, mot_de_passe hashé manuellement).
           Django a un système User intégré robuste qu'il faut utiliser.

Approche : Étendre AbstractUser de Django

Champs :
- telephone (CharField, regex ^6\d{8}$) — GARDER votre validation existante
- type_compte (choices: 'participant', 'organisateur', 'agent')
- photo_profil (ImageField, nullable)
- ville (CharField) — Yaoundé, Douala, Ngaoundéré, Bafoussam, etc.
- points_fidelite (IntegerField, default=0)
- est_agent (BooleanField, default=False)
- parrain (ForeignKey vers self, nullable) — qui l'a recruté
- date_inscription (DateTimeField, auto_now_add)
- langue (choices: 'fr', 'en', default='fr')
- accepte_sms (BooleanField, default=True)
- accepte_whatsapp (BooleanField, default=True)

Migrations depuis l'existant :
- Récupérer nom, prenom, email, telephone, mot_de_passe de EtudiantParrainage
- Convertir le hash existant vers le format Django User
- Le token SHA256 actuel sera remplacé par le session framework Django natif
```

#### 1.2 `Organisateur` (NOUVEAU)
```
Pourquoi : Actuellement seul l'admin Django peut gérer.
           Il faut un profil organisateur autonome.

Champs :
- utilisateur (OneToOneField vers Utilisateur)
- nom_structure (CharField) — ex: "BDE IUT Ngaoundéré", "Comité des Fêtes"
- description (TextField)
- logo (ImageField)
- telephone_structure (CharField)
- ville (CharField)
- adresse (TextField)
- numero_contribuable (CharField, nullable) — pour la légalité
- est_verifie (BooleanField, default=False) — vérifié par admin
- commission_taux (DecimalField, default=4.0) — % commission négociable
- solde_disponible (DecimalField, default=0) — gains non retirés
- solde_en_attente (DecimalField, default=0) — en cours de clearing
- momo_numero (CharField) — pour les payouts
- momo_operateur (choices: 'mtn', 'orange')
- nombre_evenements (IntegerField, default=0)
- note_moyenne (DecimalField, nullable) — notation par participants
- date_creation (DateTimeField, auto_now_add)
```

#### 1.3 `Evenement` (NOUVEAU — modèle central)
```
Pourquoi : Votre app est mono-événement. Tout est codé en dur pour "le parrainage".
           Chaque organisateur doit pouvoir créer N événements.

Champs :
- organisateur (ForeignKey vers Organisateur)
- titre (CharField, max=200)
- slug (SlugField, unique) — URL friendly
- description (TextField)
- description_courte (CharField, max=300) — pour les cartes
- categorie (ForeignKey vers Categorie)
- image_couverture (ImageField)
- images_galerie (ManyToMany vers ImageEvenement, nullable)
- date_debut (DateTimeField)
- date_fin (DateTimeField)
- lieu_nom (CharField) — ex: "Amphi 500 IUT"
- lieu_adresse (TextField)
- ville (CharField)
- latitude (DecimalField, nullable) — géolocalisation
- longitude (DecimalField, nullable)
- capacite_max (PositiveIntegerField)
- places_restantes (PositiveIntegerField)
- est_gratuit (BooleanField, default=False)
- est_en_ligne (BooleanField, default=False) — événement virtuel
- lien_streaming (URLField, nullable)
- statut (choices: 'brouillon', 'publie', 'complet', 'en_cours', 'termine', 'annule')
- est_mis_en_avant (BooleanField, default=False) — promotion payante
- delai_annulation_auto (IntegerField, default=30) — minutes, GARDER votre logique existante
- mot_de_passe_vigile (CharField) — GARDER votre système vigile
- cle_scan (CharField) — GARDER votre SCAN_SECURITY_KEY par événement
- tags (ManyToMany vers Tag)
- date_creation (DateTimeField, auto_now_add)
- vues (PositiveIntegerField, default=0)

Méthodes à migrer depuis views.py :
- La logique de annuler_absents_task → devient par événement
- La logique du QR + signature → par événement avec sa propre clé
```

#### 1.4 `Categorie` (NOUVEAU)
```
Champs :
- nom (CharField) — Universitaire, Concert, Conférence, Religieux, Sportif, Mariage, Festival
- slug (SlugField)
- icone (CharField) — classe CSS ou emoji
- ordre (IntegerField) — pour le tri sur la marketplace
```

#### 1.5 `TypeBillet` (NOUVEAU)
```
Pourquoi : Actuellement un seul type de billet. Les événements camerounais
           ont souvent VIP, Standard, Étudiant, etc.

Champs :
- evenement (ForeignKey vers Evenement)
- nom (CharField) — "Standard", "VIP", "Étudiant", "Early Bird"
- prix (DecimalField) — en FCFA
- quantite_totale (PositiveIntegerField)
- quantite_restante (PositiveIntegerField)
- description (TextField, nullable)
- date_debut_vente (DateTimeField)
- date_fin_vente (DateTimeField)
- est_actif (BooleanField, default=True)
```

#### 1.6 `Billet` (remplace partiellement EtudiantParrainage)
```
Remplace : EtudiantParrainage (partie billet/présence)

Champs :
- reference (CharField, unique) — ex: "BP-2026-A7X3K"
- utilisateur (ForeignKey vers Utilisateur)
- evenement (ForeignKey vers Evenement)
- type_billet (ForeignKey vers TypeBillet)
- paiement (OneToOneField vers Paiement, nullable)
- qr_code_data (TextField) — données signées pour QR
- statut (choices: 'en_attente', 'confirme', 'utilise', 'annule', 'expire', 'rembourse')
- est_present (BooleanField, default=False) — GARDER votre logique
- date_presence (DateTimeField, nullable)
- annule_auto (BooleanField, default=False) — GARDER votre logique
- agent_vente (ForeignKey vers Utilisateur, nullable) — quel agent a vendu
- date_achat (DateTimeField, auto_now_add)
- adresse_ip (GenericIPAddressField) — GARDER pour sécurité

Méthodes à migrer :
- generer_qr_code() — adapter depuis votre profil_view actuel
- verifier_signature() — adapter depuis votre logique existante
- annuler() — adapter depuis annuler_inscription_view
```

#### 1.7 `Paiement` (NOUVEAU)
```
Champs :
- reference_interne (CharField, unique) — "PAY-2026-XXXXX"
- reference_externe (CharField, nullable) — ID transaction MoMo/OM
- montant (DecimalField) — en FCFA
- commission_plateforme (DecimalField) — calculé automatiquement
- montant_organisateur (DecimalField) — montant - commission
- methode (choices: 'momo_mtn', 'orange_money', 'cash_agent', 'gratuit', 'tontine')
- statut (choices: 'en_attente', 'reussi', 'echoue', 'rembourse')
- telephone_payeur (CharField)
- operateur_callback_id (CharField, nullable)
- date_creation (DateTimeField, auto_now_add)
- date_confirmation (DateTimeField, nullable)
```

#### 1.8 `Retrait` (NOUVEAU)
```
Pourquoi : L'organisateur doit pouvoir retirer ses gains vers son MoMo.

Champs :
- organisateur (ForeignKey vers Organisateur)
- montant (DecimalField)
- frais (DecimalField) — 1% frais de retrait
- montant_net (DecimalField)
- numero_momo (CharField)
- operateur (choices: 'mtn', 'orange')
- statut (choices: 'en_attente', 'traite', 'echoue')
- reference_transaction (CharField, nullable)
- date_demande (DateTimeField, auto_now_add)
- date_traitement (DateTimeField, nullable)
```

#### 1.9 `TontineGroupe` (NOUVEAU — INNOVATION UNIQUE)
```
Champs :
- nom (CharField) — ex: "Groupe GL2 Parrainage"
- createur (ForeignKey vers Utilisateur)
- evenement (ForeignKey vers Evenement)
- type_billet (ForeignKey vers TypeBillet)
- montant_cible (DecimalField) — prix du billet
- montant_collecte (DecimalField, default=0)
- nombre_participants_max (IntegerField)
- beneficiaire (ForeignKey vers Utilisateur, nullable) — qui recevra le billet
- mode_attribution (choices: 'tirage_sort', 'premier_rempli', 'choix_createur')
- statut (choices: 'en_cours', 'complet', 'expire', 'annule')
- date_limite (DateTimeField)
- date_creation (DateTimeField, auto_now_add)
```

#### 1.10 `ContributionTontine` (NOUVEAU)
```
Champs :
- groupe (ForeignKey vers TontineGroupe)
- contributeur (ForeignKey vers Utilisateur)
- montant (DecimalField)
- paiement (ForeignKey vers Paiement)
- date_contribution (DateTimeField, auto_now_add)
```

#### 1.11 `Agent` (NOUVEAU)
```
Champs :
- utilisateur (OneToOneField vers Utilisateur)
- code_agent (CharField, unique) — "AG-XXXX"
- ville (CharField)
- quartier (CharField)
- commission_taux (DecimalField, default=2.0) — % par vente
- solde_commissions (DecimalField, default=0)
- nombre_ventes (IntegerField, default=0)
- est_actif (BooleanField, default=True)
- parrain_agent (ForeignKey vers self, nullable)
- date_activation (DateTimeField, auto_now_add)
```

#### 1.12 `PointsFidelite` (NOUVEAU)
```
Champs :
- utilisateur (ForeignKey vers Utilisateur)
- points (IntegerField)
- type_action (choices: 'achat_billet', 'presence', 'parrainage', 'vente_agent', 'avis')
- description (CharField)
- billet (ForeignKey vers Billet, nullable)
- date (DateTimeField, auto_now_add)
```

#### 1.13 `Avis` (NOUVEAU)
```
Champs :
- utilisateur (ForeignKey vers Utilisateur)
- evenement (ForeignKey vers Evenement)
- note (IntegerField, 1-5)
- commentaire (TextField, nullable)
- date (DateTimeField, auto_now_add)
```

#### 1.14 `Certificat` (NOUVEAU)
```
Champs :
- billet (OneToOneField vers Billet)
- code_verification (CharField, unique)
- fichier_pdf (FileField, nullable) — généré automatiquement
- template (ForeignKey vers TemplateCertificat)
- date_generation (DateTimeField, auto_now_add)
```

#### 1.15 `Notification` (NOUVEAU)
```
Champs :
- utilisateur (ForeignKey vers Utilisateur)
- titre (CharField)
- message (TextField)
- type (choices: 'rappel', 'paiement', 'annulation', 'tontine', 'promotion')
- canal (choices: 'email', 'sms', 'whatsapp', 'push')
- est_lu (BooleanField, default=False)
- date_envoi (DateTimeField, auto_now_add)
```

#### Modèle à GARDER tel quel
```
JournalActivite — GARDER intégralement, étendre pour loguer aussi
les actions des organisateurs (pas seulement l'admin)
```

#### Modèle à SUPPRIMER
```
EtudiantInscrit — Remplacé par le système Utilisateur universel.
                   La vérification d'éligibilité par matricule sera
                   une option configurable par événement (pas global).
```

---

## 2. SYSTÈME D'AUTHENTIFICATION MULTI-RÔLES

### Ce qui change

#### Actuellement (à remplacer)
```python
# decorators.py — vos 5 décorateurs artisanaux
@inscription_requise        # vérifie session['etudiant_token']
@verification_requise       # vérifie est_verifie=True
@etudiant_connecte_requis   # vérifie existence en DB
@etudiant_non_connecte_requis
@reset_code_requis
```

#### Nouveau système
```
Utiliser : django.contrib.auth + django-allauth

Rôles :
1. Participant — peut acheter des billets, rejoindre des tontines
2. Organisateur — peut créer des événements, voir analytics, retirer ses gains
3. Agent — peut vendre des billets en physique, toucher des commissions
4. Admin — accès total (garder votre admin Jazzmin)

Un utilisateur peut cumuler les rôles (ex: agent + participant)

Méthodes d'inscription :
- Email + mot de passe (GARDER votre flow, mais via Django User)
- Téléphone + OTP SMS (NOUVEAU — pour les utilisateurs sans email)
- WhatsApp login (NOUVEAU — via OTP WhatsApp)

Vérification :
- GARDER votre système de code 6 chiffres par email
- AJOUTER vérification par SMS (OTP via API SMS locale)
- GARDER votre rate limiting (5 tentatives → blocage)
- GARDER votre système de réactivation par code

Session :
- Remplacer vos tokens SHA256 par le session framework Django natif
- GARDER session_expire_at_browser_close pour les appareils partagés
- AJOUTER "Se souvenir de moi" (30 jours, comme votre config actuelle)
```

### Middleware à modifier
```
middleware.py — vos 4 middleware actuels :

1. VerificationInscriptionMiddleware → GARDER la logique, adapter pour Django User
   Au lieu de chercher session['etudiant_token'], utiliser request.user.is_authenticated

2. AutoRedirectEtudiantMiddleware → MODIFIER pour router selon le rôle
   - Participant vérifié → marketplace (pas un seul dashboard)
   - Organisateur → dashboard organisateur
   - Agent → dashboard agent

3. NoCacheMiddleware → GARDER tel quel

4. RedirectNewUserToHomeMiddleware → GARDER tel quel
```

---

## 3. MARKETPLACE D'ÉVÉNEMENTS

### Nouvelle page d'accueil (remplace home.html)
```
Actuellement : Page statique avec animations (particles.js, sphère 3D, typing effect)
Nouveau : Marketplace dynamique d'événements

Sections :
1. Barre de recherche avec filtres (ville, catégorie, date, prix)
2. Événements mis en avant (payant pour les organisateurs)
3. Événements populaires (triés par ventes)
4. Événements à venir près de chez vous (par ville)
5. Événements gratuits
6. Catégories avec icônes

Filtres :
- Par ville : Ngaoundéré, Yaoundé, Douala, Bafoussam, Bamenda, Maroua, etc.
- Par catégorie : Universitaire, Concert, Conférence, Religieux, Sportif, etc.
- Par prix : Gratuit, < 2000 FCFA, 2000-5000, 5000-10000, > 10000
- Par date : Aujourd'hui, Cette semaine, Ce mois, Date précise

Page détail événement :
- Image de couverture
- Description complète
- Types de billets disponibles avec prix
- Nombre de places restantes
- Localisation avec carte (OpenStreetMap, pas Google Maps — gratuit)
- Bouton "Acheter" → flow paiement MoMo
- Bouton "Tontine" → créer/rejoindre un groupe
- Avis des participants (événements passés de l'organisateur)
- Partage WhatsApp/Facebook

Garder de l'existant :
- Votre design beige/or/bleu nuit est cohérent, l'adapter au format marketplace
- Garder les animations subtiles (pas la sphère 3D qui est lourde)
```

---

## 4. INTÉGRATION MOBILE MONEY

### MTN MoMo (Priorité 1 — plus gros réseau au Cameroun)
```
API : MTN MoMo Open API (Collections API)
Sandbox : Disponible sur momodeveloper.mtn.com
Environnement : Sandbox → Production après certification

Flow d'achat :
1. Utilisateur choisit billet → clique "Payer par MoMo"
2. Backend crée un Paiement(statut='en_attente')
3. POST vers MTN Collections API : requestToPay
   - amount: prix en FCFA
   - currency: "XAF"
   - externalId: reference_interne du Paiement
   - payer: {partyIdType: "MSISDN", partyId: "237XXXXXXXXX"}
   - payerMessage: "Billet [nom_événement] - [type_billet]"
4. MTN envoie un prompt USSD au téléphone de l'utilisateur
5. L'utilisateur confirme avec son PIN MoMo
6. Webhook/callback → met à jour Paiement(statut='reussi')
7. Billet généré avec QR code
8. SMS + Email de confirmation

Nouveaux fichiers :
- payments/momo.py — client MTN MoMo API
- payments/callbacks.py — endpoints webhook
- payments/utils.py — génération de références, calcul commissions

Dépendances à ajouter :
- requests (pour les appels API)
- hmac/hashlib (pour la signature des callbacks)
```

### Orange Money (Priorité 2)
```
Option A : API Orange Money directe (nécessite partenariat)
Option B : Via agrégateur CinetPay (supporte OM + MoMo + carte)
           → Recommandé pour commencer, plus simple à intégrer
           → 1 seule intégration pour tous les moyens de paiement

CinetPay :
- SDK Python disponible
- Supporte FCFA XAF
- Commission : ~2% (à ajouter à votre commission)
- Webhook pour confirmation
```

### Paiement en Cash (via Agent)
```
Flow :
1. Client va voir un agent physiquement
2. Agent ouvre l'app → cherche l'événement → sélectionne le billet
3. Client paie en cash à l'agent
4. Agent clique "Confirmer paiement cash"
5. Billet créé avec Paiement(methode='cash_agent', agent=agent)
6. SMS envoyé au client avec son code de billet
7. Agent reçoit sa commission
```

---

## 5. SYSTÈME DE BILLETS MULTI-TYPES

### Ce qui change
```
Actuellement : 1 événement = 1 billet par étudiant, pas de prix, pas de types
Nouveau : 1 événement = N types de billets, chacun avec prix et quotas

Exemple pour un concert :
- Early Bird : 2000 FCFA (100 places, vente jusqu'au 15 mars)
- Standard : 3000 FCFA (500 places)
- VIP : 10000 FCFA (50 places, accès backstage)
- Étudiant : 1500 FCFA (200 places, vérification matricule)

QR Code :
- GARDER votre système de signature cryptographique
- MODIFIER pour inclure : reference_billet + type + evenement_id
- Chaque événement a sa propre cle_scan (pas une globale)

Scan de présence :
- GARDER votre système vigile avec mot de passe
- AJOUTER : chaque événement a son propre mot de passe vigile
- GARDER : la page profil_view avec vérification signature
- MODIFIER : afficher le type de billet lors du scan (VIP → traitement différent)
```

---

## 6. PWA + MODE HORS-LIGNE

### Progressive Web App
```
Fichiers à créer :
- static/manifest.json
  {
    "name": "Billet Parrainage",
    "short_name": "Billet",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#0f2027",
    "theme_color": "#d4af37",
    "icons": [...]
  }

- static/js/sw.js (Service Worker)
  Cache strategies :
  - Pages statiques (home, mentions) → Cache First
  - Marketplace → Network First avec fallback cache
  - Dashboard utilisateur → Network First
  - Images événements → Cache First (économise la data)
  - API calls → Network Only avec queue offline

- Modifier base.html :
  Ajouter <link rel="manifest"> et enregistrement du Service Worker

Objectif : L'app doit se charger en < 3 secondes sur 2G
```

### Mode Hors-Ligne pour le Scan (CRITIQUE)
```
Pourquoi : Votre profil_view actuel REQUIERT une connexion pour vérifier le QR.
           En salle au Cameroun, pas de réseau = plus de scan = file d'attente = chaos.

Solution :
1. Page "Préparer le scan" pour le vigile :
   - Télécharge la liste des billets de l'événement (JSON chiffré AES-256)
   - Stocké dans IndexedDB du navigateur
   - Contient : reference, qr_data, nom, type_billet, statut

2. Scan hors-ligne :
   - Le vigile scanne le QR
   - Vérification de la signature localement (JS, votre algo existant)
   - Recherche dans IndexedDB
   - Marque comme "présent" localement
   - Affiche vert/rouge immédiatement

3. Synchronisation :
   - Quand le réseau revient → sync automatique
   - Queue de synchro avec gestion de conflits
   - Si 2 vigiles scannent le même billet → le premier gagne

Votre code existant à réutiliser :
- La logique de signature dans profil_view (hmac + SCAN_SECURITY_KEY)
- Le rendu de profil.html avec les infos du billet
- Adapter en JavaScript côté client pour le mode offline
```

---

## 7. BOT WHATSAPP

### Architecture
```
API : WhatsApp Business API (via Meta Cloud API — gratuit jusqu'à 1000 conversations/mois)
Alternative : Twilio WhatsApp API (plus simple mais payant)

Nouveau fichier : whatsapp/bot.py

Flow conversationnel :
1. Client envoie "Bonjour" au numéro WhatsApp
2. Bot : "Bienvenue sur Billet Parrainage ! Que voulez-vous faire ?"
   - 1. Voir les événements
   - 2. Acheter un billet
   - 3. Voir mes billets
   - 4. Rejoindre une tontine

3. Si "1" → Liste des 5 prochains événements populaires
   "Concert Afrobeats Yaoundé - 15 Mars - 3000F
    Tapez EVT1 pour voir les détails"

4. Si achat →
   "Entrez votre numéro MTN MoMo : 6XXXXXXXX"
   → Déclenchement paiement MoMo
   → Envoi QR code en image dans WhatsApp

5. Rappel automatique J-1 et H-2 avant l'événement

Endpoint webhook : /api/whatsapp/webhook/
```

---

## 8. ACCÈS USSD/SMS

### USSD (nécessite partenariat opérateur)
```
Partenaire : MTN Cameroun ou Orange Cameroun (USSD gateway)
Alternative : Infobip ou Africa's Talking (agrégateur USSD)

Code USSD exemple : *123*55#

Menu :
1. Événements à venir
2. Acheter un billet (EVENT_ID)
3. Mes billets
4. Devenir agent

Flow achat USSD :
*123*55# → "Événements" → sélection → "Payer 3000F par MoMo ? 1=Oui" → prompt MoMo → SMS confirmation
```

### SMS (plus accessible, sans partenariat opérateur)
```
Service : Twilio SMS ou Infobip ou API SMS locale

Flow :
- Envoyer "EVENTS" au numéro → reçoit liste événements par SMS
- Envoyer "ACHETER EVT123" → reçoit prompt de paiement
- Envoyer "BILLETS" → reçoit liste de ses billets avec codes

Validation à l'entrée :
- Le participant montre son SMS avec le code alphanumérique
- Le vigile entre le code sur la page de scan
- Validation sans QR (pour les feature phones)
```

---

## 9. DASHBOARD ORGANISATEUR

### Nouvelle section complète (remplace l'admin Django pour les organisateurs)
```
URL : /organisateur/dashboard/
Pourquoi : Votre admin Jazzmin est pour le super-admin uniquement.
           Les organisateurs ont besoin de leur propre interface.

Pages :
1. /organisateur/dashboard/ — Vue d'ensemble
   - Nombre total de billets vendus (tous événements)
   - Revenus totaux et solde disponible
   - Graphique de ventes des 30 derniers jours
   - Événements actifs

2. /organisateur/evenements/ — Liste des événements
   - Créer un nouvel événement
   - Modifier/dupliquer un événement existant
   - Voir les stats par événement

3. /organisateur/evenement/<id>/stats/ — Analytics détaillé
   - Ventes par jour (graphique ligne)
   - Répartition par type de billet (camembert)
   - Ventes par canal (MoMo/OM/Agent/WhatsApp/USSD)
   - Taux de remplissage
   - Top agents vendeurs
   - Villes d'origine des acheteurs
   - Heures de pointe d'achat

4. /organisateur/scanner/<id>/ — Page de scan
   - GARDER votre système vigile
   - AJOUTER le mode hors-ligne
   - Compteur de présents en temps réel

5. /organisateur/finances/ — Gestion financière
   - Historique des paiements reçus
   - Demander un retrait vers MoMo
   - Factures et reçus

6. /organisateur/equipe/ — Gestion d'équipe
   - Ajouter des vigiles (avec mots de passe individuels)
   - Ajouter des co-organisateurs
   - Permissions par rôle
```

---

## 10. BILLET SOLIDAIRE (TONTINE)

### Fonctionnalité unique — aucun concurrent ne l'a
```
Concept : Un groupe contribue ensemble pour acheter un billet.
          Culturellement adapté au Cameroun où la tontine est omniprésente.

Flow :
1. Un utilisateur crée un groupe tontine pour un événement
   - Choisit le type de billet
   - Définit le nombre de participants max (ex: 5)
   - Choisit le mode d'attribution : tirage au sort / premier rempli / choix
   - Partage un lien WhatsApp d'invitation

2. Les membres rejoignent et contribuent
   - Chacun paie ce qu'il peut (minimum 500 FCFA)
   - Paiement via MoMo/OM
   - Progression visible en temps réel (barre de progression)

3. Quand le montant cible est atteint :
   - Si tirage au sort → tirage automatique, le gagnant reçoit le billet
   - Si premier rempli → celui qui a le plus contribué
   - Si choix créateur → le créateur désigne le bénéficiaire

4. Les non-bénéficiaires :
   - Option A : remboursement automatique
   - Option B : report vers une prochaine tontine
   - Option C : conversion en points fidélité (bonus 10%)

Pages :
- /tontine/creer/<evenement_id>/
- /tontine/<groupe_id>/ — vue du groupe avec barre de progression
- /tontine/<groupe_id>/contribuer/ — page de contribution
- /tontine/mes-groupes/ — liste de mes groupes
```

---

## 11. RÉSEAU D'AGENTS DE VENTE

### Modèle "Agent Mobile Money" adapté à la billetterie
```
Concept : Chaque étudiant, commerçant, ou propriétaire de boutique de recharge
          peut devenir point de vente. Zéro investissement initial.

Inscription agent :
- /agent/inscription/
- Fournir : nom, téléphone, ville, quartier
- Validation par l'admin (vérification basique)
- Reçoit un code agent unique (AG-XXXX)

Dashboard agent : /agent/dashboard/
- Événements disponibles à la vente dans sa ville
- Scanner un QR organisateur pour accéder à l'événement
- Bouton "Vendre un billet" :
  1. Sélectionner l'événement
  2. Sélectionner le type de billet
  3. Entrer le téléphone du client
  4. Le client paie en cash OU par MoMo
  5. L'agent confirme le paiement
  6. Le client reçoit un SMS avec son code de billet
  7. L'agent gagne 2% de commission

Commissions :
- 2% par vente (prélevé sur la commission plateforme, pas sur l'organisateur)
- Retrait vers MoMo dès 1000 FCFA minimum
- Bonus parrainage : +500 FCFA quand un agent recruté fait sa première vente

Classement :
- Top agents par ville (motivation gamifiée)
- Badge "Agent Or" après 100 ventes
```

---

## 12. CERTIFICATS DE PARTICIPATION

### Génération automatique post-événement
```
Déclencheur : Quand est_present=True ET l'événement est terminé

Flow :
1. L'organisateur active l'option "Certificats" lors de la création
2. Il choisit un template (3-4 templates inclus) ou upload le sien
3. Après l'événement, tous les présents reçoivent automatiquement :
   - Email avec PDF attaché
   - Lien de vérification unique : /certificat/verifier/<code>/
   - QR code sur le certificat pour vérification

Template par défaut :
- Nom du participant
- Nom de l'événement
- Date et lieu
- Logo de l'organisateur
- QR de vérification
- Numéro unique

Dépendance à ajouter : reportlab (génération PDF en Python)

Utile pour :
- Conférences académiques (LinkedIn)
- Formations professionnelles
- Séminaires religieux
- Événements associatifs
```

---

## 13. SYSTÈME DE FIDÉLITÉ

### Points et récompenses
```
Actions qui rapportent des points :
- Acheter un billet : 10 points par 1000 FCFA
- Être présent à un événement : 50 points bonus
- Parrainer un ami qui s'inscrit : 100 points
- Laisser un avis après l'événement : 20 points
- Partager un événement sur WhatsApp : 10 points
- Être agent et vendre : 5 points par vente

Utilisation des points :
- 500 points = 500 FCFA de réduction sur un billet
- 1000 points = badge "Fidèle" affiché sur le profil
- 5000 points = statut "Ambassadeur" (accès early bird automatique)

Niveaux :
- Bronze : 0-499 points
- Argent : 500-1999 points
- Or : 2000-4999 points
- Ambassadeur : 5000+ points
```

---

## 14. NOTIFICATIONS & COMMUNICATION

### Canaux multiples
```
Actuellement : Email uniquement (Brevo SMTP)
Nouveau : Email + SMS + WhatsApp + Push

Email (GARDER) :
- GARDER tous vos templates existants (email_template.html, reset_code.html, etc.)
- AJOUTER : template confirmation d'achat, rappel événement, certificat

SMS (NOUVEAU) :
- Via Twilio ou Infobip ou API locale
- Pour : OTP de connexion, confirmation achat, rappel J-1, code billet
- Format court : "Billet confirmé ! Concert Afrobeats 15/03. Code: AB7X3K. Présentez ce SMS à l'entrée."

WhatsApp (NOUVEAU) :
- Via WhatsApp Business API
- Pour : même contenu que SMS mais avec image QR attachée
- Templates pré-approuvés par Meta

Push (NOUVEAU via PWA) :
- Pour : rappels, nouveaux événements dans votre ville, tontine remplie
- Via Service Worker + Push API

Préférences utilisateur :
- Chaque utilisateur choisit ses canaux préférés
- Par défaut : SMS + WhatsApp activés (les plus utilisés au Cameroun)
```

### Modification de task.py (Celery)
```
Tâches actuelles à GARDER :
- annuler_absents_task → adapter pour fonctionner par événement
- purge_blocages_expirés → GARDER tel quel
- debloquer_comptes_resets → GARDER tel quel

Nouvelles tâches :
- envoyer_rappel_j1(evenement_id) — rappel la veille
- envoyer_rappel_h2(evenement_id) — rappel 2h avant
- generer_certificats(evenement_id) — après l'événement
- calculer_commissions_agents() — quotidien
- nettoyer_tontines_expirees() — quotidien
- sync_paiements_en_attente() — toutes les 5 minutes
- envoyer_rapport_hebdo_organisateur() — chaque lundi
```

---

## 15. API REST PUBLIQUE

### Pour les intégrations tierces
```
Framework : Django REST Framework (DRF)

Dépendances à ajouter :
- djangorestframework
- djangorestframework-simplejwt (auth JWT)
- drf-spectacular (documentation OpenAPI)

Endpoints publics :
GET  /api/v1/evenements/               — liste paginée
GET  /api/v1/evenements/<slug>/        — détail
GET  /api/v1/categories/               — liste catégories
GET  /api/v1/villes/                   — villes avec événements

Endpoints authentifiés :
POST /api/v1/auth/register/            — inscription
POST /api/v1/auth/login/               — connexion (retourne JWT)
POST /api/v1/auth/otp/send/            — envoyer OTP
POST /api/v1/auth/otp/verify/          — vérifier OTP

GET  /api/v1/mes-billets/              — mes billets
POST /api/v1/billets/acheter/          — acheter un billet
POST /api/v1/paiements/momo/initier/   — initier paiement MoMo
POST /api/v1/paiements/callback/       — webhook paiement

POST /api/v1/tontine/creer/            — créer groupe
POST /api/v1/tontine/<id>/contribuer/  — contribuer
GET  /api/v1/tontine/mes-groupes/      — mes groupes

Endpoints organisateur :
POST /api/v1/organisateur/evenements/  — créer événement
GET  /api/v1/organisateur/stats/<id>/  — analytics
POST /api/v1/organisateur/retrait/     — demander retrait

Endpoints agent :
POST /api/v1/agent/vendre/             — vendre un billet
GET  /api/v1/agent/commissions/        — historique commissions

Webhooks :
POST /api/v1/webhooks/momo/            — callback MTN MoMo
POST /api/v1/webhooks/orange/          — callback Orange Money
POST /api/v1/webhooks/whatsapp/        — messages WhatsApp

Pourquoi une API :
- Permettra de créer une app mobile native plus tard
- Intégrations avec d'autres services camerounais
- Bot WhatsApp consomme cette API
- Agents utilisent cette API
```

---

## 16. REFONTE FRONTEND

### Ce qui change
```
Actuellement :
- Templates Django avec CSS inline massif (chaque template a 200+ lignes de <style>)
- Animations lourdes (particles.js, sphère 3D Canvas, typing effect)
- Pas responsive optimisé pour les petits écrans africains

Nouveau :
- Tailwind CSS (léger, utilitaire, rapide à charger)
- HTMX pour les interactions dynamiques sans SPA lourde
  → Pas besoin de React/Vue → Django templates restent pertinents
  → Parfait pour les connexions lentes (pas de gros bundle JS)
- Alpine.js pour les petites interactions (menus, modals)

Dépendances à ajouter :
- django-tailwind
- django-htmx

Pages à créer/refondre :
- / → Marketplace (remplace home.html)
- /evenement/<slug>/ → Détail événement + achat
- /inscription/ → GARDER le flow, moderniser le design
- /connexion/ → GARDER le flow, ajouter login téléphone
- /dashboard/ → Dashboard participant (mes billets, mes tontines, mes points)
- /organisateur/* → Suite complète organisateur
- /agent/* → Suite agent
- /tontine/* → Suite tontine
- /scanner/<event>/ → Page scan (GARDER votre design profil.html adapté)

Optimisation performance :
- Supprimer particles.js (90 Ko) → remplacer par CSS gradients animés
- Supprimer la sphère 3D Canvas → trop lourd pour mobiles camerounais
- Images en WebP avec lazy loading
- CSS critique inliné, reste en async
- Objectif : < 200 Ko première charge (vs ~500 Ko actuellement)
```

---

## 17. INFRASTRUCTURE & PERFORMANCE

### Modifications Docker
```
docker-compose.yml — à modifier :

Services à AJOUTER :
- celery-beat (séparé du worker, pour les tâches planifiées)
  Actuellement dans votre Procfile mais pas dans docker-compose

Services à GARDER :
- web (Django + Gunicorn)
- db (MySQL 8.0)
- redis (cache + broker)
- celery (worker)
- nginx (reverse proxy)

Base de données :
- GARDER MySQL (pas besoin de migrer vers PostgreSQL)
- AJOUTER des index sur les champs fréquemment filtrés :
  - Evenement: ville, categorie, date_debut, statut
  - Billet: utilisateur, evenement, statut
  - Paiement: statut, date_creation
```

### Hébergement
```
Actuellement : Render.com (bon choix pour commencer)
Évolution :
- GARDER Render pour le MVP
- Migrer vers un VPS local (Hostinger, DigitalOcean) quand le trafic augmente
- Raison : latence plus faible depuis le Cameroun
```

### Cache
```
Actuellement : Redis basique
Améliorer :
- Cache les événements populaires (5 min TTL)
- Cache les pages de catégories (10 min TTL)
- Cache les résultats de recherche (2 min TTL)
- Invalidation intelligente quand un billet est vendu (places restantes)
```

---

## 18. SÉCURITÉ RENFORCÉE

### Ce qui est déjà excellent (GARDER)
```
- Rate limiting multi-couches (login, verification, reset, reactivation)
- django-axes pour le fail2ban
- CSRF protection
- HSTS + Secure cookies
- Honeypot anti-bot
- Form timing validation (3 sec minimum)
- Sentry monitoring
- Audit log (JournalActivite)
- Email alertes admin pour activités suspectes
```

### À ajouter pour le SaaS
```
1. Protection des paiements :
   - Signature HMAC sur tous les callbacks MoMo/OM
   - Double vérification du montant (côté client vs côté serveur)
   - Détection de fraude : même IP achetant 10+ billets
   - Blocage des numéros MoMo signalés

2. Protection multi-tenant :
   - Chaque organisateur ne voit QUE ses données
   - Isolation stricte des requêtes (filtrer par organisateur dans chaque queryset)
   - Pas de IDOR (Insecure Direct Object Reference)

3. Anti-scalping :
   - Limite d'achat par utilisateur par événement (configurable)
   - CAPTCHA sur les achats (pas seulement inscription comme actuellement)
   - Détection de comptes multiples (même téléphone/IP)

4. GARDER votre security.py et l'étendre avec :
   - Content Security Policy (CSP) headers
   - Permissions-Policy header
```

---

## 19. MODIFICATIONS DES FICHIERS EXISTANTS — RÉSUMÉ

### Fichiers à MODIFIER fortement
| Fichier | Modification |
|---------|-------------|
| `models.py` | Refonte complète : 15 modèles au lieu de 3 |
| `views.py` | Scinder en modules : auth/, events/, payments/, tontine/, agent/ |
| `urls.py` | Refonte complète avec namespace par module |
| `settings.py` | Ajouter DRF, allauth, tailwind, htmx, channels |
| `middleware.py` | Adapter les 4 middleware pour multi-rôles |
| `decorators.py` | Adapter pour Django User + ajouter role decorators |
| `admin.py` | Étendre pour tous les nouveaux modèles |
| `task.py` | Ajouter 7+ nouvelles tâches Celery |
| `utils.py` | Ajouter utils paiement, SMS, WhatsApp |
| `docker-compose.yml` | Ajouter celery-beat |
| `requirements.txt` | Ajouter ~15 nouvelles dépendances |
| `base.html` | Ajouter PWA manifest, SW, Tailwind |
| `home.html` | Remplacer par marketplace |

### Fichiers à GARDER quasi intacts
| Fichier | Raison |
|---------|--------|
| `admin_custom.css` | Design admin OK |
| `admin_custom.js` | Particules admin OK |
| Templates email | Adapter mais garder la structure |
| `security.py` | Étendre, pas remplacer |
| Error pages (400/403/404/500) | Garder, adapter le design |

### Nouveaux fichiers à créer
```
BilletParrainage/
├── accounts/              (NOUVEAU — app auth)
│   ├── models.py          — Utilisateur, Organisateur, Agent
│   ├── views.py           — inscription, connexion, profil
│   ├── serializers.py     — pour l'API
│   └── urls.py
├── events/                (NOUVEAU — app événements)
│   ├── models.py          — Evenement, Categorie, TypeBillet, Tag
│   ├── views.py           — marketplace, détail, recherche
│   ├── serializers.py
│   └── urls.py
├── tickets/               (NOUVEAU — app billets)
│   ├── models.py          — Billet, Certificat
│   ├── views.py           — achat, scan, annulation
│   ├── serializers.py
│   └── urls.py
├── payments/              (NOUVEAU — app paiements)
│   ├── models.py          — Paiement, Retrait
│   ├── momo.py            — client MTN MoMo API
│   ├── orange.py          — client Orange Money API
│   ├── callbacks.py       — webhooks
│   └── urls.py
├── tontine/               (NOUVEAU — app tontine)
│   ├── models.py          — TontineGroupe, ContributionTontine
│   ├── views.py
│   └── urls.py
├── agents/                (NOUVEAU — app agents)
│   ├── models.py          — Agent, VenteAgent
│   ├── views.py
│   └── urls.py
├── loyalty/               (NOUVEAU — app fidélité)
│   ├── models.py          — PointsFidelite
│   ├── views.py
│   └── urls.py
├── notifications/         (NOUVEAU — app notifications)
│   ├── models.py          — Notification
│   ├── sms.py             — envoi SMS
│   ├── whatsapp.py        — bot WhatsApp
│   └── tasks.py           — tâches Celery notification
├── api/                   (NOUVEAU — API REST)
│   ├── urls.py
│   ├── permissions.py
│   └── throttling.py
├── static/
│   ├── manifest.json      (NOUVEAU — PWA)
│   ├── js/sw.js           (NOUVEAU — Service Worker)
│   └── js/offline-scan.js (NOUVEAU — scan hors-ligne)
```

### Nouvelles dépendances (requirements.txt)
```
# API REST
djangorestframework==3.15.*
djangorestframework-simplejwt==5.*
drf-spectacular==0.28.*

# Auth
django-allauth==65.*

# Frontend
django-tailwind==3.*
django-htmx==1.*

# Paiements
requests==2.32.*

# SMS
twilio==9.*  # ou infobip-api-python-sdk

# PDF (certificats)
reportlab==4.*

# PWA
django-pwa==1.*

# Géolocalisation
django-leaflet==0.30.*  # cartes OpenStreetMap

# Performance
django-debug-toolbar==5.*  # dev uniquement
django-silk==5.*           # profiling
```

---

## ORDRE DE PRIORITÉ D'IMPLÉMENTATION

### Sprint 1 (Semaines 1-4) — Fondations
1. Restructuration modèles (Utilisateur, Organisateur, Evenement, TypeBillet, Billet)
2. Auth multi-rôles (Django User + allauth)
3. Marketplace basique (liste + détail + recherche)
4. Création d'événement par l'organisateur

### Sprint 2 (Semaines 5-8) — Monétisation
5. Intégration MTN MoMo (paiement)
6. Système de billets multi-types avec QR
7. Dashboard organisateur (ventes + stats)
8. Système de retrait vers MoMo

### Sprint 3 (Semaines 9-12) — Différenciation
9. PWA + Service Worker
10. Mode scan hors-ligne
11. Tontine (Billet Solidaire)
12. Réseau d'agents de vente

### Sprint 4 (Semaines 13-16) — Croissance
13. Bot WhatsApp
14. SMS ticketing
15. Certificats de participation
16. Système de fidélité (points)
17. API REST publique

### Sprint 5 (Semaines 17-20) — Scale
18. USSD (nécessite partenariat opérateur)
19. Orange Money
20. Analytics avancés (ML prédictif)
21. Notifications multi-canal

---

*Document de spécifications — Version 1.0 — 15 mars 2026*
