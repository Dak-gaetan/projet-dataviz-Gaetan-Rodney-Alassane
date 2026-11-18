"""Calculs communs au dashboard et aux notebooks de visualisation."""
MESURES = {
    "taux_penurie": "Pénurie de vélos",
    "taux_saturation": "Saturation des bornes",
}
COULEURS = {"Pénurie de vélos": "#A84025", "Saturation des bornes": "#14766B"}
JOURS = ["Lun.", "Mar.", "Mer.", "Jeu.", "Ven.", "Sam.", "Dim."]
MIN_MESURES = 30
COMPTEURS = {"taux_penurie": "nb_penuries", "taux_saturation": "nb_saturations"}


def pondérer(table, clés):
    """Regroupe des taux en les pondérant par les mesures qui les sous-tendent."""
    colonnes = ["nb_mesures", *COMPTEURS.values()]
    résumé = table.groupby(clés, dropna=False, as_index=False)[colonnes].sum()
    for mesure, compteur in COMPTEURS.items():
        résumé[mesure] = résumé[compteur] / résumé["nb_mesures"]
    return résumé


def taux_global(table, mesure):
    return table[COMPTEURS[mesure]].sum() / table["nb_mesures"].sum()


def classer_stations(table, mesure, minimum=MIN_MESURES):
    métadonnées = (
        table.sort_values(["nb_mesures", "nom_station"], ascending=[False, True])
        .drop_duplicates("station_id")
        .set_index("station_id")[["nom_station", "commune", "lat", "lon"]]
    )
    stations = pondérer(table, ["station_id"]).join(métadonnées, on="station_id")
    return stations.loc[stations["nb_mesures"] >= minimum].sort_values(
        [mesure, "nb_mesures", "station_id"], ascending=[False, False, True]
    )


def sans_anomalies(table):
    return table.loc[~table["station_morte"]].copy()


def formater_nombre(nombre):
    return f"{nombre:,}".replace(",", " ")


def formater_taux(taux):
    return f"{taux:.1%}".replace(".", ",").replace("%", " %")
