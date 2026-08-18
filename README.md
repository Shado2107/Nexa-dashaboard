# Nexa — Dashboard d'analyse de funnel de conversion

Projet de démonstration **Product Analytics** : dashboard interactif Streamlit analysant
le funnel de conversion d'une app fintech fictive (**Nexa**, mobile money, Sénégal),
selon le framework **AARRR** (Acquisition · Activation · Retention · Revenue · Referral).

## Contexte produit

- **Objectif business** : faire adopter le paiement mobile et convertir les utilisateurs
  vers l'offre premium.
- **North Star Metric** : nombre d'utilisateurs actifs ayant réalisé une 2e transaction
  sous 30 jours (proxy de rétention/valeur).
- **Funnel suivi** :
  1. Visite de l'app
  2. Inscription
  3. Activation (1ère transaction < 7 jours)
  4. Rétention (2e transaction < 30 jours)
  5. Conversion payante (upgrade premium)
  6. Parrainage

## Ce que le dashboard démontre

- **Analyse de funnel** : volumes et taux de passage étape par étape, identification
  automatique du plus gros point de friction.
- **Performance par canal d'acquisition** : taux de conversion par étape, CAC (coût
  d'acquisition client) et ROI par canal — met en évidence l'arbitrage classique
  "le paid acquiert du volume mais convertit moins bien que le parrainage/l'organique".
- **Rétention par cohorte mensuelle** : évolution du % de rétention et de conversion
  payante cohorte par cohorte.
- **Temps de conversion** : distribution du délai entre inscription et activation
  (révèle la friction d'onboarding).
- **Segmentation** : conversion par tranche d'âge et par device.
- **Recommandations priorisées** : hypothèses growth avec scoring **ICE**
  (Impact × Confiance / Effort), chacune reliée à un point de friction identifié dans
  les données.

## Structure du projet

```
nexa-funnel-dashboard/
├── dashboard.py         # Application Streamlit (le dashboard)
├── generate_data.py      # Script de génération des données synthétiques
├── data/
│   ├── users.csv          # 1 ligne par utilisateur (canal, région, device, cohorte...)
│   └── events.csv         # 1 ligne par étape de funnel franchie
└── requirements.txt
```

## Lancer le projet

```bash
pip install -r requirements.txt
streamlit run dashboard.py
```

Les données sont déjà générées dans `data/`. Pour en régénérer de nouvelles
(avec une autre seed ou d'autres hypothèses de taux de conversion) :

```bash
python generate_data.py
```

## Notes méthodologiques

Les données sont **entièrement synthétiques**, générées avec des taux de conversion
et des effets de canal volontairement réalistes (ex : le parrainage convertit mieux
mais avec moins de volume que les Ads) pour permettre une analyse crédible et des
recommandations cohérentes. Le coût par visiteur par canal (utilisé pour le CAC/ROI)
est une hypothèse business fixée dans `dashboard.py`, à ajuster avec de vraies données
si ce projet est adapté à un contexte réel.
