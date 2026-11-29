# Règles de nettoyage (couche silver)

Le nettoyage est fait dans `notebooks/02_silver_gold.ipynb` (section 3). Les règles sont appliquées dans l'ordre du
tableau : chaque ligne indique combien de lignes **cette règle retire parmi celles qui restaient**.

Collecte du 09/11/2026 au 28/11/2026.
**Lignes bronze : 15 698 489 · Lignes silver : 15 144 884 · Lignes retirées : 553 605 (3,5 %)**

| # | Règle | Justification | Lignes retirées |
|---|---|---|---|
| 1 | Identifiant de station manquant | Sans identifiant, la ligne ne peut être rattachée à aucune station. | 118 580 |
| 2 | Compteurs manquants ou illisibles | Capacité, places libres et vélos sont indispensables pour détecter pénuries et saturations. | 178 160 |
| 3 | Valeurs impossibles (négatives, capacité nulle) | Un nombre négatif de vélos ou de places, ou une capacité nulle, est une erreur de mesure. | 48 324 |
| 4 | Total de vélos différent de mécaniques + électriques | Le total doit être la somme des deux types ; sinon la ligne est incohérente. | 0 |
| 5 | Plus de vélos ou de places que la capacité | Incohérent avec la capacité de la station. | 34 931 |
| 6 | Station hors service | Une station hors service n'a pas de disponibilité réelle et fausserait les taux de pénurie. | 23 254 |
| 7 | Coordonnées manquantes ou hors Île-de-France | Sans coordonnées plausibles, la station ne peut pas être placée sur une carte. | 0 |
| 8 | Donnée non actualisée depuis plus de 6 h | Une station qui ne remonte plus d'information donne un état figé, pas la réalité. | 148 039 |
| 9 | Doublons (station, instantané) | Une même station ne doit apparaître qu'une fois par instantané. | 2 317 |

La somme des lignes retirées (553 605) explique exactement l'écart entre bronze et silver : le notebook le vérifie avec
une assertion. Les règles 4 et 7 retirent 0 ligne : ce sont des contrôles de cohérence, conservés pour montrer qu'ils
ont été vérifiés.

## Choix du seuil de la règle 8

L'âge d'une donnée est l'écart entre l'instantané et la dernière mise à jour de la station. Le notebook 02 affiche les
percentiles de cet âge avant d'appliquer la règle ; le seuil de 6 h (360 minutes) est choisi pour ne retirer que les
cas extrêmes, c'est-à-dire des stations dont l'état n'est manifestement plus mis à jour.

## Stations « mortes » (couche gold)

Ce n'est pas une règle du silver : ces stations sont conservées dans le silver mais marquées dans le gold
(`station_morte`). Une station sans vélo plus de 99 % du temps est probablement en panne alors qu'elle est déclarée en
fonctionnement. Elles sont exclues des classements et des moyennes du réseau. Sur cette collecte : 4 stations sur 1 507.

| Station | Commune | Mesures | Part du temps sans vélo |
|---|---|---|---|
| Saint-Germain - Verdun (32305) | Romainville | 10 102 | 99,7 % |
| Lacépède - Monge (5110) | Paris | 10 102 | 100 % |
| Mairie du 3ème (3006) | Paris | 10 102 | 100 % |
| Rochechouart Lamartine (9010) | Paris | 10 102 | 100 % |
