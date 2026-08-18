"""
Nexa — Dashboard d'analyse de funnel de conversion (Product Analytics)
Lancer avec : streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# ==================================================================
# CONFIG
# ==================================================================
st.set_page_config(page_title="Nexa · Funnel Analytics", page_icon="📈", layout="wide")

DATA_DIR = Path(__file__).parent / "data"

FUNNEL_STEPS = ["visite_app", "inscription", "activation", "retention", "conversion_premium", "parrainage"]
STEP_LABELS = {
    "visite_app": "Visite de l'app",
    "inscription": "Inscription",
    "activation": "Activation (1ère transaction)",
    "retention": "Rétention (2e transaction < 30j)",
    "conversion_premium": "Conversion payante",
    "parrainage": "Parrainage",
}
AARRR_MAP = {
    "visite_app": "Acquisition", "inscription": "Acquisition",
    "activation": "Activation", "retention": "Retention",
    "conversion_premium": "Revenue", "parrainage": "Referral",
}

# Coût d'acquisition moyen par visiteur, par canal (hypothèse business, en FCFA)
CHANNEL_COST_PER_VISITOR = {
    "Facebook Ads": 350, "Google Ads": 400, "Influenceurs": 600,
    "Parrainage": 150, "Organique": 50, "SMS Campaign": 200,
}

# ==================================================================
# CHARGEMENT DES DONNÉES
# ==================================================================
@st.cache_data
def load_data():
    users = pd.read_csv(DATA_DIR / "users.csv", parse_dates=["first_seen"])
    events = pd.read_csv(DATA_DIR / "events.csv", parse_dates=["event_timestamp"])
    df = events.merge(users, on="user_id", how="left")
    return users, events, df

users, events, df = load_data()

# ==================================================================
# SIDEBAR — FILTRES
# ==================================================================
st.sidebar.title("🔎 Filtres")

channels = st.sidebar.multiselect("Canal d'acquisition", sorted(users["acquisition_channel"].unique()),
                                   default=sorted(users["acquisition_channel"].unique()))
regions = st.sidebar.multiselect("Région", sorted(users["region"].unique()),
                                  default=sorted(users["region"].unique()))
devices = st.sidebar.multiselect("Device", sorted(users["device"].unique()),
                                  default=sorted(users["device"].unique()))
date_range = st.sidebar.date_input(
    "Cohorte (date d'inscription)",
    value=(users["first_seen"].min().date(), users["first_seen"].max().date()),
)

users_f = users[
    users["acquisition_channel"].isin(channels)
    & users["region"].isin(regions)
    & users["device"].isin(devices)
    & (users["first_seen"].dt.date >= date_range[0])
    & (users["first_seen"].dt.date <= date_range[1])
]
df_f = df[df["user_id"].isin(users_f["user_id"])]

st.sidebar.markdown("---")
st.sidebar.caption(
    "Données synthétiques — app fintech fictive **Nexa** (mobile money, Sénégal). "
    "Projet de démonstration Product Analytics : funnel AARRR, cohortes, CAC/ROI."
)

# ==================================================================
# HEADER + KPIs
# ==================================================================
st.title("📈 Nexa — Analyse du funnel de conversion")
st.caption("Acquisition → Activation → Rétention → Revenue → Referral (framework AARRR)")

step_counts = {s: df_f.loc[df_f["event_name"] == s, "user_id"].nunique() for s in FUNNEL_STEPS}
n_visite = step_counts["visite_app"] or 1
revenu_total = df_f["revenu_fcfa"].sum()
cout_total = users_f["acquisition_channel"].map(CHANNEL_COST_PER_VISITOR).sum()
cac_moyen = cout_total / max(step_counts["inscription"], 1)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Visiteurs", f"{step_counts['visite_app']:,}")
k2.metric("Taux d'inscription", f"{step_counts['inscription']/n_visite:.1%}")
k3.metric("Taux de conversion payante", f"{step_counts['conversion_premium']/n_visite:.2%}")
k4.metric("Revenu généré", f"{revenu_total:,.0f} FCFA")
k5.metric("CAC moyen (par inscrit)", f"{cac_moyen:,.0f} FCFA")

st.divider()

# ==================================================================
# 1. FUNNEL GLOBAL
# ==================================================================
st.subheader("1. Funnel de conversion global")

col_funnel, col_dropoff = st.columns([1.3, 1])

with col_funnel:
    fig_funnel = go.Figure(go.Funnel(
        y=[STEP_LABELS[s] for s in FUNNEL_STEPS],
        x=[step_counts[s] for s in FUNNEL_STEPS],
        textposition="inside",
        textinfo="value+percent initial",
        marker={"color": ["#6366F1", "#7C7BEB", "#8B96E0", "#9AAFD3", "#A9C7C6", "#B8E0B9"]},
    ))
    fig_funnel.update_layout(margin=dict(t=10, b=10))
    st.plotly_chart(fig_funnel, use_container_width=True)

with col_dropoff:
    st.markdown("**Taux de passage étape par étape**")
    rows = []
    for i in range(len(FUNNEL_STEPS) - 1):
        a, b = FUNNEL_STEPS[i], FUNNEL_STEPS[i + 1]
        rate = step_counts[b] / step_counts[a] if step_counts[a] else 0
        rows.append({
            "Transition": f"{STEP_LABELS[a]} → {STEP_LABELS[b]}",
            "Taux": rate,
            "Perte": step_counts[a] - step_counts[b],
        })
    drop_df = pd.DataFrame(rows)
    st.dataframe(
        drop_df.style.format({"Taux": "{:.1%}", "Perte": "{:,.0f}"}),
        use_container_width=True, hide_index=True,
    )
    pire = drop_df.loc[drop_df["Taux"].idxmin()]
    st.warning(f"⚠️ Plus gros point de friction : **{pire['Transition']}** "
               f"({pire['Taux']:.1%} de passage, {pire['Perte']:,.0f} utilisateurs perdus)")

st.divider()

# ==================================================================
# 2. PERFORMANCE PAR CANAL D'ACQUISITION
# ==================================================================
st.subheader("2. Performance par canal d'acquisition")

channel_rows = []
for ch in sorted(users_f["acquisition_channel"].unique()):
    uids = users_f.loc[users_f["acquisition_channel"] == ch, "user_id"]
    sub = df_f[df_f["user_id"].isin(uids)]
    counts = {s: sub.loc[sub["event_name"] == s, "user_id"].nunique() for s in FUNNEL_STEPS}
    visiteurs = counts["visite_app"] or 1
    cout = len(uids) * CHANNEL_COST_PER_VISITOR[ch]
    revenu_ch = sub["revenu_fcfa"].sum()
    channel_rows.append({
        "Canal": ch,
        "Visiteurs": counts["visite_app"],
        "Taux inscription": counts["inscription"] / visiteurs,
        "Taux activation": counts["activation"] / max(counts["inscription"], 1),
        "Taux rétention": counts["retention"] / max(counts["activation"], 1),
        "Taux conversion payante": counts["conversion_premium"] / visiteurs,
        "CAC (FCFA)": cout / max(counts["inscription"], 1),
        "Revenu (FCFA)": revenu_ch,
        "ROI": (revenu_ch - cout) / cout if cout else 0,
    })
channel_df = pd.DataFrame(channel_rows).sort_values("Taux conversion payante", ascending=False)

col_bar, col_table = st.columns([1, 1.3])
with col_bar:
    fig_ch = px.bar(
        channel_df.melt(id_vars="Canal",
                         value_vars=["Taux inscription", "Taux activation", "Taux rétention"],
                         var_name="Étape", value_name="Taux"),
        x="Canal", y="Taux", color="Étape", barmode="group",
        title="Taux de conversion par étape et par canal",
    )
    fig_ch.update_layout(yaxis_tickformat=".0%")
    st.plotly_chart(fig_ch, use_container_width=True)

with col_table:
    st.markdown("**CAC vs ROI par canal** *(hypothèse de coût par visiteur)*")
    st.dataframe(
        channel_df[["Canal", "Visiteurs", "CAC (FCFA)", "Revenu (FCFA)", "ROI"]]
        .style.format({"CAC (FCFA)": "{:,.0f}", "Revenu (FCFA)": "{:,.0f}", "ROI": "{:+.0%}"})
        .background_gradient(subset=["ROI"], cmap="RdYlGn"),
        use_container_width=True, hide_index=True,
    )
    best = channel_df.sort_values("ROI", ascending=False).iloc[0]
    worst = channel_df.sort_values("ROI", ascending=True).iloc[0]
    st.info(f"💡 **{best['Canal']}** a le meilleur ROI ({best['ROI']:+.0%}) — "
            f"**{worst['Canal']}** le plus faible ({worst['ROI']:+.0%}), malgré souvent un fort volume.")

st.divider()

# ==================================================================
# 3. RÉTENTION PAR COHORTE
# ==================================================================
st.subheader("3. Rétention par cohorte mensuelle")
st.caption("% de chaque cohorte d'inscrits ayant atteint l'étape 'Rétention' (2e transaction avant 30 jours).")

cohort_rows = []
for cohort, grp in users_f.groupby("cohort_month"):
    uids = grp["user_id"]
    sub = df_f[df_f["user_id"].isin(uids)]
    n_inscrits = sub.loc[sub["event_name"] == "inscription", "user_id"].nunique()
    n_retention = sub.loc[sub["event_name"] == "retention", "user_id"].nunique()
    n_premium = sub.loc[sub["event_name"] == "conversion_premium", "user_id"].nunique()
    if n_inscrits > 0:
        cohort_rows.append({
            "Cohorte": cohort,
            "Inscrits": n_inscrits,
            "% Rétention": n_retention / n_inscrits,
            "% Conversion payante": n_premium / n_inscrits,
        })
cohort_df = pd.DataFrame(cohort_rows).sort_values("Cohorte")

fig_cohort = go.Figure()
fig_cohort.add_trace(go.Scatter(x=cohort_df["Cohorte"], y=cohort_df["% Rétention"],
                                 mode="lines+markers", name="% Rétention", line=dict(color="#6366F1")))
fig_cohort.add_trace(go.Scatter(x=cohort_df["Cohorte"], y=cohort_df["% Conversion payante"],
                                 mode="lines+markers", name="% Conversion payante", line=dict(color="#22C55E")))
fig_cohort.update_layout(yaxis_tickformat=".0%", legend=dict(orientation="h", y=1.15))
st.plotly_chart(fig_cohort, use_container_width=True)

st.divider()

# ==================================================================
# 4. TEMPS DE CONVERSION
# ==================================================================
st.subheader("4. Temps entre inscription et activation")
st.caption("Distribution du délai (en heures) entre l'inscription et la première transaction — révèle la friction d'onboarding.")

pivot = df_f.pivot_table(index="user_id", columns="event_name", values="event_timestamp", aggfunc="first")
if {"inscription", "activation"}.issubset(pivot.columns):
    delta_h = (pivot["activation"] - pivot["inscription"]).dt.total_seconds() / 3600
    delta_h = delta_h.dropna()
    fig_time = px.histogram(delta_h, nbins=40, labels={"value": "Heures jusqu'à l'activation"})
    fig_time.update_layout(showlegend=False, yaxis_title="Nb. utilisateurs")
    st.plotly_chart(fig_time, use_container_width=True)
    st.caption(f"Médiane : **{delta_h.median():.1f} h** · Moyenne : **{delta_h.mean():.1f} h**")

st.divider()

# ==================================================================
# 5. SEGMENTATION
# ==================================================================
st.subheader("5. Segmentation démographique")

seg_col1, seg_col2 = st.columns(2)

with seg_col1:
    seg_rows = []
    for age, grp in users_f.groupby("age_group"):
        uids = grp["user_id"]
        sub = df_f[df_f["user_id"].isin(uids)]
        v = sub.loc[sub["event_name"] == "visite_app", "user_id"].nunique() or 1
        p = sub.loc[sub["event_name"] == "conversion_premium", "user_id"].nunique()
        seg_rows.append({"Tranche d'âge": age, "Taux conversion payante": p / v})
    seg_df = pd.DataFrame(seg_rows)
    fig_age = px.bar(seg_df, x="Tranche d'âge", y="Taux conversion payante", color="Tranche d'âge")
    fig_age.update_layout(yaxis_tickformat=".1%", showlegend=False)
    st.plotly_chart(fig_age, use_container_width=True)

with seg_col2:
    seg_rows2 = []
    for dev, grp in users_f.groupby("device"):
        uids = grp["user_id"]
        sub = df_f[df_f["user_id"].isin(uids)]
        v = sub.loc[sub["event_name"] == "visite_app", "user_id"].nunique() or 1
        p = sub.loc[sub["event_name"] == "conversion_premium", "user_id"].nunique()
        seg_rows2.append({"Device": dev, "Taux conversion payante": p / v})
    seg_df2 = pd.DataFrame(seg_rows2)
    fig_dev = px.bar(seg_df2, x="Device", y="Taux conversion payante", color="Device")
    fig_dev.update_layout(yaxis_tickformat=".1%", showlegend=False)
    st.plotly_chart(fig_dev, use_container_width=True)

st.divider()

# ==================================================================
# 6. RECOMMANDATIONS (framework growth)
# ==================================================================
st.subheader("6. Recommandations & hypothèses d'optimisation")
st.caption("Priorisation ICE (Impact · Confiance · Effort) basée sur les points de friction identifiés ci-dessus.")

reco = pd.DataFrame([
    {"Hypothèse": "Simplifier l'onboarding post-inscription réduira le délai avant activation",
     "Étape ciblée": "Inscription → Activation", "Impact": 5, "Confiance": 4, "Effort": 2, "Score ICE": 10.0},
    {"Hypothèse": "Un onboarding guidé + notification J+1 augmentera la 2e transaction (rétention)",
     "Étape ciblée": "Activation → Rétention", "Impact": 5, "Confiance": 3, "Effort": 3, "Score ICE": 5.0},
    {"Hypothèse": "Réallouer le budget des canaux Ads à faible ROI vers le Parrainage",
     "Étape ciblée": "Acquisition (CAC/ROI)", "Impact": 4, "Confiance": 4, "Effort": 2, "Score ICE": 8.0},
    {"Hypothèse": "Programme de parrainage incitatif pour augmenter le taux de referral",
     "Étape ciblée": "Conversion payante → Parrainage", "Impact": 3, "Confiance": 3, "Effort": 2, "Score ICE": 4.5},
])
st.dataframe(reco.sort_values("Score ICE", ascending=False), use_container_width=True, hide_index=True)

st.markdown(
    "**Lecture :** Score ICE = (Impact × Confiance) / Effort — plus il est élevé, plus l'hypothèse "
    "doit être testée en priorité. Chaque hypothèse est reliée à une étape précise du funnel identifiée "
    "comme point de friction dans les sections précédentes."
)

st.divider()

# ==================================================================
# 7. DONNÉES DÉTAILLÉES
# ==================================================================
with st.expander("📄 Voir les données brutes filtrées"):
    st.dataframe(df_f, use_container_width=True)
    st.download_button(
        "Télécharger (CSV)",
        data=df_f.to_csv(index=False).encode("utf-8"),
        file_name="funnel_donnees_filtrees.csv",
        mime="text/csv",
    )
