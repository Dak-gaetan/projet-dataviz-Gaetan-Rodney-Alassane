# Règles de nettoyage (couche silver)

## Collecte de l’équipe du 9 au 15 novembre 2026

Bilan de l’exécution de référence, issu du notebook 02 avant l’ajout de l’archive.
Bronze : 4 849 004 lignes | Silver : 4 567 463 lignes | retirées : 281 541

| # | Règle | Justification | Lignes retirées |
|---|---|---|---|
| 1 | Identifiant de station manquant | Sans identifiant, la ligne ne peut être rattachée à aucune station. | 34 918 |
| 2 | Compteurs manquants ou illisibles | Capacité, places libres et vélos sont indispensables pour détecter pénuries et saturations. | 178 074 |
| 3 | Valeurs impossibles (négatives, capacité nulle) | Un nombre négatif de vélos ou de places, ou une capacité nulle, est une erreur de mesure. | 9 138 |
| 4 | Total de vélos différent de mécaniques + électriques | Le total doit être la somme des deux types ; sinon la ligne est incohérente. | 0 |
| 5 | Plus de vélos ou de places que la capacité | Incohérent avec la capacité de la station. | 9 025 |
| 6 | Station hors service | Une station hors service n'a pas de disponibilité réelle et fausserait les taux de pénurie. | 9 136 |
| 7 | Coordonnées manquantes ou hors Île-de-France | Sans coordonnées plausibles, la station ne peut pas être placée sur une carte. | 0 |
| 8 | Donnée non actualisée depuis plus de 6 h | Une station qui ne remonte plus d'information donne un état figé, pas la réalité. | 41 250 |
| 9 | Doublons (station, instantané) | Une même station ne doit apparaître qu'une fois par instantané. | 0 |

## Archive CityBikes de septembre 2026

Un contrôle sur l’archive complète donne **3 232 135 lignes Bronze**, **3 161 500 lignes Silver** et **70 635 lignes retirées**.

| Règle, dans l’ordre d’application | Lignes retirées |
|---|---:|
| Horodatage manquant | 0 |
| Identifiant de station manquant | 55 554 |
| Compteurs manquants ou illisibles | 3 554 |
| Valeurs impossibles | 2 |
| Total de vélos différent de mécaniques + électriques | 0 |
| Plus de vélos ou de places que la capacité | 7 808 |
| Station hors service | 2 670 |
| Coordonnées manquantes ou hors Île-de-France | 0 |
| Mesure non actualisée depuis plus de 6 h | 1 047 |
| Doublons (station, instantané) | 0 |

## Recalcul

Le notebook 02 affiche les compteurs par règle et vérifie que leur somme explique exactement la différence Bronze → Silver.
La règle « Horodatage manquant » a été ajoutée pour écarter les mesures impossibles à placer dans un créneau. Les résultats se recalculent avec les fichiers analysés, notamment pour l’archive de septembre.
