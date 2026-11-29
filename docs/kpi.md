# Fiches KPI

Le dashboard Streamlit (`app/app.py`) affiche **cinq KPI** en haut de page. Ils répondent tous à la question du persona :
**quelles stations et quels secteurs manquent de vélos ou de places, et à quelles heures de la semaine ?**

## Règles communes à tous les KPI

- **Source** : la couche gold dans PostgreSQL, table `gold.station_heure`, qui contient une ligne par station, type de jour et heure. Elle est écrite par le notebook `02_silver_gold.ipynb`.
- **Mesure** : l'état d'une station à un instant (un instantané toutes les 2 à 3 minutes). Un **taux** est la part des mesures où l'événement se produit. Par exemple, 0,12 signifie 12 % du temps.
- **Filtres** : les KPI sont recalculés selon les filtres de la barre latérale, à savoir le type de jour (semaine ou week-end), la plage d'heures (heure de Paris) et les communes.
- **Pondération** : quand on regroupe plusieurs lignes, on calcule une moyenne des taux **pondérée par `nb_mesures`**, ce qui revient à faire la somme des événements divisée par la somme des mesures. Ainsi, un créneau peu mesuré ne pèse pas autant qu'un créneau bien couvert.
- **Exclusions** :
  - les **stations mortes** (`station_morte = true`), sans vélo au moins 99 % du temps sur toute la période. Elles sont probablement en panne et fausseraient les classements. La liste est consultable dans la section « Contexte » du dashboard ;
  - les créneaux (station, heure) de **moins de 20 mesures** (`MIN_MESURES`), trop peu fiables.

---

## KPI 1 : Taux de pénurie de vélos

| | |
|---|---|
| **Définition** | Part du temps où une station en service n'a **aucun vélo** disponible. |
| **Calcul** | Pour chaque mesure, `penurie = 1` si `velos = 0` (seuil `SEUIL_PENURIE = 0`), sinon 0. KPI = Σ(`taux_penurie` × `nb_mesures`) / Σ(`nb_mesures`) sur la sélection filtrée. |
| **Unité** | Pourcentage du temps. |
| **Intérêt pour le persona** | C'est l'indicateur central de la régulation : un usager qui ne trouve pas de vélo est un usager perdu. Ce taux mesure l'ampleur du besoin de **réapprovisionnement**. Le responsable le suit pour juger si le réseau est globalement bien servi, et compare ses valeurs selon les filtres (semaine contre week-end, heures de pointe, communes). |
| **Lecture** | Plus il est bas, mieux c'est. Une hausse d'une semaine à l'autre signale des tournées insuffisantes ou mal placées. |

## KPI 2 : Taux de saturation

| | |
|---|---|
| **Définition** | Part du temps où une station en service n'a **aucune place libre** pour déposer un vélo. |
| **Calcul** | Pour chaque mesure, `saturation = 1` si `bornettes_libres = 0` (seuil `SEUIL_SATURATION = 0`), sinon 0. KPI = Σ(`taux_saturation` × `nb_mesures`) / Σ(`nb_mesures`) sur la sélection filtrée. |
| **Unité** | Pourcentage du temps. |
| **Intérêt pour le persona** | C'est le problème inverse de la pénurie : l'usager ne peut pas rendre son vélo. Ce taux indique où il faut **désengorger** une station en retirant des vélos. Mis en regard du KPI 1, il montre si le réseau souffre plutôt d'un manque de vélos ou d'un manque de places. Les stations saturées servent aussi de réserve pour alimenter les stations en pénurie voisines (tableau « Déplacements courts à privilégier »). |
| **Lecture** | Plus il est bas, mieux c'est. |

## KPI 3 : Nombre de stations en forte tension

| | |
|---|---|
| **Définition** | Nombre de stations en service qui sont **sans vélo au moins 30 % du temps** sur la sélection filtrée. |
| **Calcul** | Taux de pénurie pondéré calculé **par station** (`station_id`), puis comptage des stations dont le taux est ≥ `SEUIL_FORTE_TENSION = 0,30`. L'infobulle rappelle le nombre total de stations de la sélection, ce qui permet de rapporter ce chiffre au réseau. |
| **Unité** | Nombre de stations. |
| **Intérêt pour le persona** | Un taux moyen peut masquer des situations très inégales. Ce KPI donne la **taille de la liste de travail** : combien de stations demandent une intervention régulière. Il aide à dimensionner les équipes et le nombre de camionnettes. La liste détaillée figure dans le graphique « Quelles stations ? » (top 10) et sur la carte. |
| **Lecture** | Plus il est bas, mieux c'est. Le seuil de 30 % est un réglage modifiable dans `app.py`. |

## KPI 4 : Heure la plus tendue

| | |
|---|---|
| **Définition** | L'**heure de la journée** (heure de Paris) où la pénurie est la plus fréquente sur la sélection, accompagnée de son taux de pénurie. |
| **Calcul** | Taux de pénurie pondéré calculé **par heure** (0 à 23), puis sélection de l'heure dont le taux est maximal (`idxmax`). La valeur affichée sous le KPI est le taux de pénurie de cette heure. |
| **Unité** | Heure (h) et pourcentage. |
| **Intérêt pour le persona** | Il répond directement au « **quand** » de la question principale. Le responsable doit planifier ses tournées **avant** ce pic pour que les stations soient pleines au moment où la demande arrive. En comparant semaine et week-end, il ajuste son plan type hebdomadaire. |
| **Lecture** | À croiser avec le profil horaire et la carte de chaleur jour × heure de la section « Constat ». |

## KPI 5 : Pénurie de vélos électriques (écart avec les mécaniques)

| | |
|---|---|
| **Définition** | Part du temps où une station n'a **aucun vélo électrique**, et écart en points avec la même mesure pour les vélos mécaniques. |
| **Calcul** | `penurie_elec = 1` si `velos_elec = 0` et `penurie_meca = 1` si `velos_meca = 0`. KPI = taux de pénurie électrique pondéré par `nb_mesures`. Écart = taux électrique − taux mécanique, exprimé en points de pourcentage. |
| **Unité** | Pourcentage du temps et points d'écart. |
| **Intérêt pour le persona** | Il répond à la question secondaire « quel type de vélo manque ? ». Un écart positif signifie que les vélos électriques manquent plus souvent que les mécaniques : il faut alors les **privilégier dans les chargements** des camionnettes. La recommandation du dashboard reprend automatiquement cette conclusion. |
| **Lecture** | Un écart proche de 0 signifie qu'il n'y a pas de priorité à donner à un type de vélo. |

---

## Du KPI à la décision

| Question du responsable | KPI | Où approfondir dans le dashboard |
|---|---|---|
| Le réseau est-il bien servi ? | 1 et 2 | Section « Contexte » |
| Combien de stations traiter ? | 3 | « Quelles stations ? » (top 10 et carte) |
| Quand envoyer les équipes ? | 4 | Profil horaire et carte de chaleur |
| Quels vélos charger ? | 5 | Section « Recommandation » |
| D'où prendre les vélos ? | 2 | Tableau « Déplacements courts à privilégier » (aussi : requête SPARQL 4, notebook 03) |
