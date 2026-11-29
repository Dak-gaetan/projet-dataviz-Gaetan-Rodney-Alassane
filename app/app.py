"""Dashboard Streamlit : récit contexte -> constat -> recommandation.

Lit uniquement la couche gold dans PostgreSQL (schéma gold, écrit par le notebook 02).
Les KPI sont décrits dans docs/kpi.md.
"""
import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import create_engine

st.set_page_config(page_title="Vélib : disponibilité", layout="wide")

# --- Réglages de lecture (modifiables) ---
SEUIL_FORTE_TENSION = 0.30   # une station est « en forte tension » au-dessus de ce taux de pénurie
SEUIL_CRENEAU = 0.30         # un créneau est « en tension » au-dessus de ce taux (recommandations)
MIN_MESURES = 20             # créneaux (station, heure) avec moins de mesures : ignorés
MIN_INSTANTANES_CASE = 15    # case (jour, heure) de la carte de chaleur : grisée sous ce nombre d'instantanés

COUL_PENURIE = "#c0392b"
COUL_SATURATION = "#2a6f97"
COUL_NEUTRE = "#8a8f98"


@st.cache_resource
def get_engine():
    url = (
        f"postgresql+psycopg2://{os.environ['POSTGRES_USER']}:{os.environ['POSTGRES_PASSWORD']}"
        f"@{os.environ.get('POSTGRES_HOST', 'localhost')}:{os.environ.get('POSTGRES_PORT', '5432')}"
        f"/{os.environ['POSTGRES_DB']}"
    )
    return create_engine(url)


@st.cache_data(ttl=300)
def charger(table: str) -> pd.DataFrame:
    return pd.read_sql(f"SELECT * FROM {table}", get_engine())


def pct(x, d=1):
    return "—" if pd.isna(x) else f"{x * 100:.{d}f} %".replace(".", ",")


def nombre(n):
    return f"{int(n):,}".replace(",", " ")


def ponderer(df, par, colonnes):
    """Moyenne des taux pondérée par le nombre de mesures (une mesure = une station à un instant)."""
    d = df.copy()
    for c in colonnes:
        d[c + "_w"] = d[c] * d["nb_mesures"]
    g = d.groupby(par).agg(nb_mesures=("nb_mesures", "sum"), **{c + "_w": (c + "_w", "sum") for c in colonnes})
    for c in colonnes:
        g[c] = g[c + "_w"] / g["nb_mesures"]
        g = g.drop(columns=c + "_w")
    return g.reset_index()


# ------------------------------------------------------------------ données
try:
    resume = charger("gold.station_resume")
    heure = charger("gold.station_heure")
    reseau = charger("gold.reseau_heure")
except Exception as e:  # base absente, notebook 02 non exécuté...
    st.error("Impossible de lire la couche gold dans PostgreSQL. Vérifier que `docker compose up -d` tourne "
             "et que le notebook 02 a été exécuté.")
    st.exception(e)
    st.stop()

try:
    meta = charger("gold.meta_collecte").iloc[0]
except Exception:
    meta = None

actives = heure[~heure["station_morte"].astype(bool)].copy()
actives = actives[actives["nb_mesures"] >= MIN_MESURES]
mortes = resume[resume["station_morte"].astype(bool)]
n_stations_actives = int((~resume["station_morte"].astype(bool)).sum())

# ------------------------------------------------------------------ filtres
st.sidebar.header("Filtres")
type_jour = st.sidebar.radio("Type de jour", ["semaine", "week-end"], format_func=str.capitalize)
h_min, h_max = st.sidebar.slider("Plage d'heures (heure de Paris)", 0, 23, (0, 23))
communes_dispo = (
    resume[~resume["station_morte"].astype(bool)].groupby("commune").size().sort_values(ascending=False).index.tolist()
)
communes = st.sidebar.multiselect("Communes", communes_dispo, placeholder="Toutes les communes")
st.sidebar.caption("Les stations « mortes » (sans vélo plus de 99 % du temps) sont exclues des calculs.")

sel = actives[(actives["jour_type"] == type_jour) & actives["heure"].between(h_min, h_max)]
if communes:
    sel = sel[sel["commune"].isin(communes)]
if sel.empty:
    st.warning("Aucune donnée pour ces filtres.")
    st.stop()

# ------------------------------------------------------------------ en-tête
st.title("Vélib : où et quand manque-t-il des vélos ?")
st.caption("Persona : le responsable de la régulation du parc Vélib, qui décide où et quand déplacer des vélos "
           "entre stations. Question : quelles stations et quels secteurs manquent de vélos ou de places, "
           "et à quelles heures de la semaine ?")

# ------------------------------------------------------------------ KPI
global_ = ponderer(sel.assign(g="tout"), "g", ["taux_penurie", "taux_saturation", "taux_penurie_elec", "taux_penurie_meca"]).iloc[0]
par_station = ponderer(sel, ["station_id", "nom_station", "commune", "lat", "lon", "capacite"],
                       ["taux_penurie", "taux_saturation"])
n_tension = int((par_station["taux_penurie"] >= SEUIL_FORTE_TENSION).sum())
par_heure = ponderer(sel, "heure", ["taux_penurie", "taux_saturation"])
h_pic = par_heure.loc[par_heure["taux_penurie"].idxmax()]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Pénurie de vélos", pct(global_["taux_penurie"]),
          help="Part du temps où une station n'a aucun vélo (stations en service, filtres appliqués).")
k2.metric("Saturation", pct(global_["taux_saturation"]),
          help="Part du temps où une station n'a aucune place libre.")
k3.metric("Stations en forte tension", nombre(n_tension),
          help=f"Stations sans vélo au moins {SEUIL_FORTE_TENSION:.0%} du temps sur la sélection, "
               f"sur {nombre(len(par_station))} stations.")
k4.metric("Heure la plus tendue", f"{int(h_pic['heure'])} h", delta=pct(h_pic["taux_penurie"]) + " de pénurie",
          delta_color="off", help="Heure où la pénurie est la plus fréquente sur la sélection.")
ecart = global_["taux_penurie_elec"] - global_["taux_penurie_meca"]
k5.metric("Pénurie de vélos électriques", pct(global_["taux_penurie_elec"]),
          delta=f"{ecart * 100:+.1f} pts vs mécaniques".replace(".", ","), delta_color="off",
          help="Part du temps où la station n'a aucun vélo électrique, comparée aux vélos mécaniques.")

# ------------------------------------------------------------------ 1. contexte
st.header("1. Contexte")
if meta is not None:
    st.markdown(
        f"Le réseau compte **{nombre(meta['nb_stations'])} stations**. Nous avons enregistré l'état de chacune "
        f"toutes les 2 à 3 minutes, du **{pd.to_datetime(meta['debut']):%d/%m/%Y}** au "
        f"**{pd.to_datetime(meta['fin']):%d/%m/%Y}** : **{nombre(meta['nb_instantanes'])} instantanés**, "
        f"soit **{nombre(meta['nb_lignes_silver'])} mesures** après nettoyage."
    )
else:
    st.markdown("Nous avons enregistré l'état de chaque station Vélib toutes les 2 à 3 minutes.")
st.markdown(
    "Une station est **en pénurie** quand elle n'a plus aucun vélo, et **saturée** quand elle n'a plus aucune place "
    "libre. Dans les deux cas, l'usager est mal servi et l'équipe de régulation doit intervenir. La collecte a "
    "connu des interruptions : les créneaux peu mesurés apparaissent en gris sur la carte de chaleur."
)
with st.expander(f"Stations mortes exclues ({len(mortes)})"):
    st.write("Ces stations n'ont presque jamais de vélo : elles sont probablement en panne alors qu'elles sont "
             "déclarées en fonctionnement. Elles sont retirées des classements pour ne pas masquer les vraies tensions.")
    st.dataframe(mortes[["station_id", "nom_station", "commune", "taux_penurie"]]
                 .rename(columns={"station_id": "Station", "nom_station": "Nom", "commune": "Commune",
                                  "taux_penurie": "Taux de pénurie"}), hide_index=True)

# ------------------------------------------------------------------ 2. constat
st.header("2. Constat")

# --- Quand ? profil horaire semaine / week-end ---
st.subheader("Quand le réseau manque-t-il de vélos ?")
base_profil = actives if not communes else actives[actives["commune"].isin(communes)]
profil = ponderer(base_profil, ["jour_type", "heure"], ["taux_penurie"])
fig = go.Figure()
for jt, coul, dash in (("semaine", COUL_PENURIE, "solid"), ("week-end", COUL_NEUTRE, "solid")):
    d = profil[profil["jour_type"] == jt].sort_values("heure")
    fig.add_trace(go.Scatter(x=d["heure"], y=d["taux_penurie"], mode="lines", name=jt.capitalize(),
                             line=dict(color=coul, width=3 if jt == type_jour else 1.5),
                             opacity=1 if jt == type_jour else 0.6))
    if not d.empty:
        fig.add_annotation(x=d["heure"].iloc[-1], y=d["taux_penurie"].iloc[-1], text=jt.capitalize(),
                           showarrow=False, xanchor="left", font=dict(color=coul))
fig.add_vrect(x0=h_min - 0.5, x1=h_max + 0.5, fillcolor="#000000", opacity=0.04, line_width=0)
# Repère de l'heure la plus tendue (KPI 4) : le lecteur voit tout de suite quand intervenir
fig.add_vline(x=int(h_pic["heure"]), line_dash="dot", line_color=COUL_PENURIE,
              annotation_text=f"Pic : {int(h_pic['heure'])} h", annotation_position="top",
              annotation_font_color=COUL_PENURIE)
fig.update_layout(height=340, margin=dict(l=10, r=70, t=10, b=10), showlegend=False,
                  xaxis=dict(title="Heure (Paris)", dtick=2), yaxis=dict(title="Part du temps sans vélo", tickformat=".0%",
                                                                          rangemode="tozero"),
                  plot_bgcolor="white")
st.plotly_chart(fig, width="stretch")
st.caption("Zone grisée : plage d'heures choisie dans le filtre. Le trait épais est le type de jour sélectionné.")

# --- Carte de chaleur jour x heure ---
st.subheader("Quel jour et à quelle heure ?")
jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
grille = reseau.pivot_table(index="jour_semaine", columns="heure", values="taux_penurie").reindex(index=range(1, 8), columns=range(24))
mesures = reseau.pivot_table(index="jour_semaine", columns="heure", values="nb_mesures").reindex(index=range(1, 8), columns=range(24))
grille = grille.where(mesures >= MIN_INSTANTANES_CASE * max(n_stations_actives, 1))
fig = px.imshow(grille.values, x=list(range(24)), y=jours, aspect="auto", color_continuous_scale="Reds",
                labels=dict(x="Heure (Paris)", y="", color="Pénurie"), zmin=0)
fig.update_traces(hovertemplate="%{y} %{x} h : %{z:.1%}<extra></extra>")
fig.update_layout(height=330, margin=dict(l=10, r=10, t=10, b=10), coloraxis_colorbar=dict(tickformat=".0%"),
                  xaxis=dict(dtick=2))
st.plotly_chart(fig, width="stretch")
st.caption("Gris : créneau trop peu mesuré (interruptions de collecte) ; on ne conclut pas sur ces cases.")

# --- Où ? top stations et carte ---
st.subheader("Quelles stations ?")
c1, c2 = st.columns([1, 1.2])
top = par_station[par_station["nb_mesures"] >= MIN_MESURES * 3].nlargest(10, "taux_penurie").sort_values("taux_penurie")
top["etiquette"] = top["nom_station"] + " (" + top["commune"] + ")"
fig = go.Figure(go.Bar(x=top["taux_penurie"], y=top["etiquette"], orientation="h", marker_color=COUL_PENURIE,
                       text=[pct(v, 0) for v in top["taux_penurie"]], textposition="outside"))
fig.update_layout(height=420, margin=dict(l=10, r=40, t=10, b=10), xaxis=dict(tickformat=".0%", range=[0, max(top["taux_penurie"].max() * 1.2, 0.05)],
                                                                            showgrid=False, title="Part du temps sans vélo"),
                  plot_bgcolor="white")
c1.plotly_chart(fig, width="stretch")
c1.caption("10 stations les plus souvent sans vélo sur la sélection.")

carte = par_station.dropna(subset=["lat", "lon"])
fig_carte = px.scatter_map(carte, lat="lat", lon="lon", color="taux_penurie", size="capacite", size_max=14,
                           hover_name="nom_station", hover_data={"commune": True, "taux_penurie": ":.1%", "lat": False,
                                                                 "lon": False, "capacite": True},
                           color_continuous_scale="Reds", range_color=(0, max(carte["taux_penurie"].quantile(0.98), 0.05)),
                           zoom=10, height=420, map_style="open-street-map")
fig_carte.update_layout(margin=dict(l=0, r=0, t=0, b=0), coloraxis_colorbar=dict(title="Pénurie", tickformat=".0%"))
c2.plotly_chart(fig_carte, width="stretch")
c2.caption("Chaque point est une station : plus il est foncé, plus elle manque de vélos.")

# --- Quels secteurs ? communes ---
st.subheader("Quels secteurs ?")
com = ponderer(actives[(actives["jour_type"] == type_jour) & actives["heure"].between(h_min, h_max)],
               "commune", ["taux_penurie", "taux_saturation"])
nb_st = resume[~resume["station_morte"].astype(bool)].groupby("commune").size().rename("nb_stations")
com = com.merge(nb_st, left_on="commune", right_index=True)
com = com[com["nb_stations"] >= 5].nlargest(10, "taux_penurie").sort_values("taux_penurie")
fig = go.Figure(go.Bar(x=com["taux_penurie"], y=com["commune"] + " (" + com["nb_stations"].astype(str) + " stations)",
                       orientation="h", marker_color=COUL_PENURIE, text=[pct(v) for v in com["taux_penurie"]],
                       textposition="outside"))
fig.update_layout(height=380, margin=dict(l=10, r=40, t=10, b=10), plot_bgcolor="white",
                  xaxis=dict(tickformat=".0%", showgrid=False, title="Part du temps sans vélo",
                             range=[0, max(com["taux_penurie"].max() * 1.2, 0.05)]))
st.plotly_chart(fig, width="stretch")
st.caption("Communes d'au moins 5 stations, sur le type de jour et les heures choisis (le filtre « communes » ne s'applique pas ici).")

# ------------------------------------------------------------------ 3. recommandation
st.header("3. Recommandation")
pire = par_station[par_station["nb_mesures"] >= MIN_MESURES * 3].nlargest(3, "taux_penurie")
noms = ", ".join(f"**{r.nom_station}** ({r.commune}, {pct(r.taux_penurie, 0)})" for r in pire.itertuples())
st.markdown(
    f"- **Où réapprovisionner en priorité :** {noms}.\n"
    f"- **Quand intervenir :** la pénurie culmine à **{int(h_pic['heure'])} h** "
    f"({pct(h_pic['taux_penurie'])} du temps, {type_jour}) : prévoir les tournées avant ce créneau.\n"
    f"- **Quels vélos :** les vélos électriques manquent {'plus' if ecart > 0 else 'moins'} souvent que les mécaniques "
    f"({pct(global_['taux_penurie_elec'])} contre {pct(global_['taux_penurie_meca'])}) : "
    f"{'les privilégier dans les chargements.' if ecart > 0 else 'pas de priorité particulière pour les électriques.'}"
)

st.subheader("Déplacements courts à privilégier")
st.markdown("Paires de stations proches (même carré d'environ 1 km) où l'une manque de vélos et l'autre de places "
            "**à la même heure** : prélever dans la station saturée pour déposer dans celle en pénurie est le "
            "déplacement le plus court.")
cr = actives[(actives["jour_type"] == type_jour) & actives["heure"].between(h_min, h_max)].dropna(subset=["lat", "lon"]).copy()
if communes:
    cr = cr[cr["commune"].isin(communes)]
cr["carreau"] = cr["lat"].round(2).astype(str) + "_" + cr["lon"].round(2).astype(str)
pen = cr[cr["taux_penurie"] >= SEUIL_CRENEAU][["heure", "carreau", "nom_station", "commune", "taux_penurie", "station_id"]]
sat = cr[cr["taux_saturation"] >= SEUIL_CRENEAU][["heure", "carreau", "nom_station", "taux_saturation", "station_id"]]
paires = pen.merge(sat, on=["heure", "carreau"], suffixes=("_pen", "_sat"))
paires = paires[paires["station_id_pen"] != paires["station_id_sat"]]
if paires.empty:
    st.info("Aucune paire de stations proches en tension opposée sur cette sélection.")
else:
    paires["tension"] = paires["taux_penurie"] + paires["taux_saturation"]
    out = paires.nlargest(10, "tension")[["heure", "nom_station_sat", "nom_station_pen", "commune", "taux_saturation", "taux_penurie"]]
    out = out.rename(columns={"heure": "Heure", "nom_station_sat": "Prélever à (saturée)", "nom_station_pen": "Déposer à (en pénurie)",
                              "commune": "Commune", "taux_saturation": "Saturation", "taux_penurie": "Pénurie"})
    st.dataframe(out, hide_index=True, width="stretch",
                 column_config={"Saturation": st.column_config.NumberColumn(format="percent"),
                                "Pénurie": st.column_config.NumberColumn(format="percent"),
                                "Heure": st.column_config.NumberColumn(format="%d h")})
    # Export de la tournée : le responsable peut l'envoyer directement à ses équipes (ouvrable dans Excel)
    st.download_button(
        "Télécharger la tournée (CSV)",
        data=out.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name=f"tournee_velib_{type_jour}_{h_min}h-{h_max}h.csv",
        mime="text/csv",
    )
st.caption("Ces paires sont aussi obtenues par la requête SPARQL 4 du notebook 03.")
