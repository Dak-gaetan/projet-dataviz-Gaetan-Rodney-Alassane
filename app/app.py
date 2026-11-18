"""Tableau de bord pour la régulation du réseau Vélib’."""
import os

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import URL, create_engine
from sqlalchemy.exc import SQLAlchemyError

from indicateurs import (
    COULEURS, JOURS, MESURES, MIN_MESURES, classer_stations, formater_nombre,
    formater_taux, pondérer, sans_anomalies, taux_global,
)

st.set_page_config(page_title="Vélib’ · Régulation", page_icon="🚲", layout="wide")


@st.cache_resource
def moteur():
    return create_engine(URL.create(
        "postgresql+psycopg2", username=os.getenv("POSTGRES_USER", "velib"),
        password=os.getenv("POSTGRES_PASSWORD", "velib"),
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "velib_gold"),
    ), pool_pre_ping=True, connect_args={"connect_timeout": 5})


@st.cache_data(ttl=60)
def charger():
    return pd.read_sql_table("station_heure", moteur(), schema="gold")


st.title("Vélib’ · Régulation du réseau")
st.caption("Où et quand envoyer une équipe pour remettre des vélos ou libérer des bornes ?")

try:
    gold = charger()
except (SQLAlchemyError, ValueError):
    st.warning("La couche Gold est indisponible. Vérifiez PostgreSQL, puis exécutez les notebooks 01 et 02.")
    if st.button("Actualiser"):
        charger.clear()
        st.rerun()
    st.stop()

if not {"jour_semaine", "nb_penuries", "nb_saturations"} <= set(gold):
    st.warning("Cette version du dashboard exige les agrégats du notebook 02 mis à jour. Relancez-le.")
    st.stop()
if gold.empty:
    st.info("La couche Gold est vide. Vérifiez les données de la couche Silver.")
    st.stop()

gold["commune"] = gold["commune"].replace("", None).fillna("Commune non renseignée")

with st.sidebar:
    st.header("Périmètre d’analyse")
    communes = st.multiselect("Communes", sorted(gold["commune"].unique()),
                              placeholder="Toutes les communes")
    jours = st.multiselect("Jours de la semaine", range(1, 8),
                           format_func=lambda j: JOURS[j - 1], placeholder="Tous les jours")
    début, fin = st.slider("Heures à Paris", 0, 23, (0, 23), format="%d h")
    mesure = st.radio("Priorité de la tournée", list(MESURES), format_func=MESURES.get)

sélection = gold.loc[gold["heure"].between(début, fin)]
if communes:
    sélection = sélection.loc[sélection["commune"].isin(communes)]
if jours:
    sélection = sélection.loc[sélection["jour_semaine"].isin(jours)]
base = sans_anomalies(sélection)
if base.empty:
    st.info("Aucune mesure exploitable dans ce périmètre. Élargissez les filtres.")
    st.stop()

st.header("Contexte")
origine = {"archive": "Archive CityBikes", "instantanes": "Collecte Paris Data"}
if {"debut_local", "fin_local", "origine"} <= set(gold):
    date_min = pd.to_datetime(gold["debut_local"]).min()
    date_max = pd.to_datetime(gold["fin_local"]).max()
    source = origine.get(gold["origine"].iloc[0], "Vélib’")
    st.caption(f"{source} · Du {date_min:%d/%m/%Y} au {date_max:%d/%m/%Y} · Heure de Paris")
    if gold["origine"].iloc[0] == "archive":
        st.caption("État estimé toutes les dix minutes sur les créneaux couverts.")

colonnes = st.columns(4)
colonnes[0].metric("Pénurie", formater_taux(taux_global(base, "taux_penurie")),
                   help="Part des mesures où aucun vélo n’est disponible.")
colonnes[1].metric("Saturation", formater_taux(taux_global(base, "taux_saturation")),
                   help="Part des mesures où aucune borne n’est libre.")
colonnes[2].metric("Stations observées", formater_nombre(base["station_id"].nunique()))
colonnes[3].metric("Mesures exploitables", formater_nombre(base["nb_mesures"].sum()))
nb_exclues = sélection.loc[sélection["station_morte"], "station_id"].nunique()
st.caption(f"{nb_exclues} station(s) signalée(s) à part, sans vélo dans au moins 99 % des mesures de la période.")

st.header("Constat")
profil = pondérer(base, ["jour_semaine", "heure"])
grille = profil.pivot(index="jour_semaine", columns="heure", values=mesure).reindex(
    index=range(1, 8), columns=range(24)
)
carte_chaleur = px.imshow(
    grille, x=[f"{h:02d} h" for h in range(24)], y=JOURS, aspect="auto", zmin=0, zmax=1,
    color_continuous_scale=["#FFF7E9", COULEURS[MESURES[mesure]]],
    labels={"color": "Taux", "x": "Heure de Paris", "y": "Jour"},
)
carte_chaleur.update_coloraxes(colorbar_tickformat=".0%")
carte_chaleur.update_traces(hovertemplate="%{y}, %{x}<br>%{z:.1%}<extra></extra>", hoverongaps=False)
carte_chaleur.update_layout(height=310, margin=dict(l=0, r=0, t=10, b=0))
st.subheader(f"{MESURES[mesure]} par jour et par heure")
st.plotly_chart(carte_chaleur, width="stretch")
st.caption("Une case vide indique une absence de mesures dans le périmètre sélectionné.")

secteurs = pondérer(base, ["commune"])
top_communes = secteurs.loc[secteurs["nb_mesures"] >= MIN_MESURES].nlargest(10, mesure)
if not top_communes.empty:
    st.subheader("Communes les plus touchées")
    barres = px.bar(
        top_communes.iloc[::-1], x=mesure, y="commune", orientation="h",
        hover_data={"nb_mesures": True, mesure: ":.1%"},
        labels={mesure: "Part des mesures", "commune": "Commune", "nb_mesures": "Mesures"},
        color_discrete_sequence=[COULEURS[MESURES[mesure]]],
    )
    barres.update_xaxes(tickformat=".0%", rangemode="tozero")
    barres.update_layout(height=345, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(barres, width="stretch")

st.header("Recommandation")
priorités = classer_stations(base, mesure)
priorités = priorités.loc[priorités[mesure] > 0].head(10)
if priorités.empty:
    st.info(f"Aucune station avec un incident observé et au moins {MIN_MESURES} mesures dans cette sélection.")
else:
    cible = priorités.iloc[0]
    créneaux = pondérer(base.loc[base["station_id"] == cible["station_id"]], ["jour_semaine", "heure"])
    créneaux = créneaux.loc[créneaux["nb_mesures"] >= MIN_MESURES]
    st.subheader(f"{cible['nom_station']} · {cible['commune']}")
    action = "Réapprovisionner en vélos" if mesure == "taux_penurie" else "Libérer des bornes"
    aperçu = f"{action} en priorité. Incident observé dans {formater_taux(cible[mesure])} des mesures de la sélection."
    if not créneaux.empty and créneaux[mesure].max() > 0:
        pic = créneaux.sort_values([mesure, "nb_mesures", "jour_semaine", "heure"],
                                   ascending=[False, False, True, True]).iloc[0]
        aperçu += f" Créneau à vérifier en premier : {JOURS[int(pic['jour_semaine']) - 1]} à {int(pic['heure']):02d} h."
    st.markdown(aperçu)
    st.caption(f"Classement sur au moins {MIN_MESURES} mesures par station. Vérifier l’état en direct avant d’envoyer une équipe.")

    carte, liste = st.columns([1, 1])
    with carte:
        st.map(priorités, latitude="lat", longitude="lon", size=30, color="#14766B", zoom=10)
    with liste:
        st.dataframe(
            priorités[["nom_station", "commune", mesure, "nb_mesures"]],
            column_config={
                "nom_station": "Station", "commune": "Commune",
                mesure: st.column_config.NumberColumn("Taux", format="percent"),
                "nb_mesures": "Mesures",
            },
            hide_index=True, width="stretch",
        )

if "archive" in set(gold.get("origine", [])):
    st.caption("Bike-share data by CityBikes contributors and available from https://data.citybik.es.")
