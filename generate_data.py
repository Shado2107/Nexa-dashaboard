"""
Génération de données synthétiques pour un funnel produit AARRR.
Contexte fictif : "Nexa", une app fintech (mobile money) au Sénégal.

Produit deux fichiers :
- data/users.csv   : 1 ligne par utilisateur (attributs d'acquisition)
- data/events.csv  : 1 ligne par étape du funnel franchie par un utilisateur
"""

import numpy as np
import pandas as pd
from datetime import timedelta

np.random.seed(42)

# ------------------------------------------------------------------
# Paramètres généraux
# ------------------------------------------------------------------
N_USERS = 18000
START_DATE = pd.Timestamp("2026-01-01")
END_DATE = pd.Timestamp("2026-07-31")  # cohortes sur 7 mois

CHANNELS = ["Facebook Ads", "Google Ads", "Influenceurs", "Parrainage", "Organique", "SMS Campaign"]
CHANNEL_WEIGHTS = [0.24, 0.18, 0.10, 0.14, 0.22, 0.12]

REGIONS = ["Dakar", "Thiès", "Saint-Louis", "Ziguinchor", "Kaolack", "Touba"]
REGION_WEIGHTS = [0.42, 0.16, 0.10, 0.09, 0.13, 0.10]

DEVICES = ["Android", "iOS"]
DEVICE_WEIGHTS = [0.83, 0.17]  # marché dominé par Android

AGE_GROUPS = ["18-24", "25-34", "35-44", "45-54", "55+"]
AGE_WEIGHTS = [0.22, 0.35, 0.24, 0.13, 0.06]

FUNNEL_STEPS = [
    "visite_app",
    "inscription",
    "activation",       # 1ère transaction sous 7 jours
    "retention",         # 2e transaction sous 30 jours
    "conversion_premium",  # passage à l'offre payante
    "parrainage",        # a invité un contact
]

# Taux de conversion "de base" entre chaque étape (avant effet canal)
BASE_RATES = {
    ("visite_app", "inscription"): 0.38,
    ("inscription", "activation"): 0.58,
    ("activation", "retention"): 0.46,
    ("retention", "conversion_premium"): 0.22,
    ("conversion_premium", "parrainage"): 0.28,
}

# Multiplicateurs par canal à chaque transition -> raconte une vraie histoire growth :
# le paid acquiert du volume mais convertit moins bien ; le parrainage et l'organique
# convertissent mieux mais avec moins de volume.
CHANNEL_MULTIPLIERS = {
    "Facebook Ads":   {"inscription": 1.05, "activation": 0.80, "retention": 0.75, "conversion_premium": 0.85, "parrainage": 0.70},
    "Google Ads":     {"inscription": 1.10, "activation": 0.88, "retention": 0.82, "conversion_premium": 0.90, "parrainage": 0.75},
    "Influenceurs":   {"inscription": 1.15, "activation": 1.00, "retention": 0.95, "conversion_premium": 1.05, "parrainage": 1.20},
    "Parrainage":     {"inscription": 1.30, "activation": 1.25, "retention": 1.30, "conversion_premium": 1.20, "parrainage": 1.45},
    "Organique":      {"inscription": 0.95, "activation": 1.15, "retention": 1.20, "conversion_premium": 1.10, "parrainage": 1.15},
    "SMS Campaign":   {"inscription": 0.85, "activation": 0.90, "retention": 0.85, "conversion_premium": 0.80, "parrainage": 0.65},
}

# Temps moyen (en heures) entre deux étapes consécutives (loi exponentielle)
MEAN_HOURS_BETWEEN_STEPS = {
    ("visite_app", "inscription"): 0.5,
    ("inscription", "activation"): 30,
    ("activation", "retention"): 96,
    ("retention", "conversion_premium"): 200,
    ("conversion_premium", "parrainage"): 150,
}

# ------------------------------------------------------------------
# 1. Génération des utilisateurs
# ------------------------------------------------------------------
signup_dates = START_DATE + pd.to_timedelta(
    np.random.randint(0, (END_DATE - START_DATE).days, N_USERS), unit="D"
)

users = pd.DataFrame({
    "user_id": [f"U{100000 + i}" for i in range(N_USERS)],
    "first_seen": signup_dates,
    "acquisition_channel": np.random.choice(CHANNELS, N_USERS, p=CHANNEL_WEIGHTS),
    "region": np.random.choice(REGIONS, N_USERS, p=REGION_WEIGHTS),
    "device": np.random.choice(DEVICES, N_USERS, p=DEVICE_WEIGHTS),
    "age_group": np.random.choice(AGE_GROUPS, N_USERS, p=AGE_WEIGHTS),
})
users["cohort_month"] = users["first_seen"].dt.to_period("M").astype(str)

# ------------------------------------------------------------------
# 2. Simulation du parcours de chaque utilisateur à travers le funnel
# ------------------------------------------------------------------
events_rows = []

for row in users.itertuples(index=False):
    current_time = row.first_seen + pd.to_timedelta(np.random.uniform(0, 12), unit="h")
    events_rows.append((row.user_id, "visite_app", current_time))

    reached_step = "visite_app"
    for i in range(len(FUNNEL_STEPS) - 1):
        step_from, step_to = FUNNEL_STEPS[i], FUNNEL_STEPS[i + 1]
        base_p = BASE_RATES[(step_from, step_to)]
        mult = CHANNEL_MULTIPLIERS[row.acquisition_channel].get(step_to, 1.0)
        p = min(base_p * mult, 0.97)

        if np.random.random() < p:
            hours = np.random.exponential(MEAN_HOURS_BETWEEN_STEPS[(step_from, step_to)])
            current_time = current_time + pd.to_timedelta(hours, unit="h")
            events_rows.append((row.user_id, step_to, current_time))
            reached_step = step_to
        else:
            break  # abandon du funnel à cette étape

events = pd.DataFrame(events_rows, columns=["user_id", "event_name", "event_timestamp"])

# Montant de transaction pour les événements monétisables (pour calculer du revenu)
def transaction_amount(event_name):
    if event_name == "conversion_premium":
        return np.round(np.random.gamma(shape=4.0, scale=750), 0)  # FCFA
    return np.nan

events["revenu_fcfa"] = events["event_name"].apply(transaction_amount)

# ------------------------------------------------------------------
# 3. Sauvegarde
# ------------------------------------------------------------------
users.to_csv("data/users.csv", index=False)
events.to_csv("data/events.csv", index=False)

print(f"Utilisateurs générés : {len(users)}")
print(f"Événements générés   : {len(events)}")
print(events["event_name"].value_counts())
