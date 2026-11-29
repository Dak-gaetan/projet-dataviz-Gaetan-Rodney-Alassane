# Collecte des données : volume, période et interruptions

**Source :** Vélib Métropole, disponibilité en temps réel (Paris Data). Un instantané de l'état des ~1 500 stations est
enregistré environ toutes les 2 minutes par `src/collecter_velib.py` (service Docker `collector`).

| | |
|---|---|
| Premier instantané | 09/11/2026 à 16 h 58 (heure de Paris) |
| Dernier instantané | 28/11/2026 à 00 h 49 (heure de Paris) |
| Durée de la période | environ 18 jours et 8 heures (440 h) |
| Fichiers CSV collectés | 10 297 |
| Instantanés distincts dans la couche silver | 10 102 |
| Stations | 1 507 |
| Lignes brutes (bronze) | 15 698 489 (objectif de 2 millions dépassé près de 8 fois) |
| Lignes après nettoyage (silver) | 15 144 884 |

Les CSV sont archivés dans une release GitHub (`velib_collecte_2026-11.zip`, 637 Mo) et se récupèrent avec
`python scripts/telecharger_donnees.py` : voir le README.

## Interruptions de la collecte

La collecte a été interrompue à 18 reprises (plus de 10 minutes sans instantané), au total environ 114 heures, soit
26 % de la période. Les causes sont des arrêts de l'ordinateur qui héberge Docker (extinction, veille). Aucune donnée
n'a été recréée pour combler ces trous. Depuis le 25/11 à 10 h 26, la collecte est continue jusqu'à son arrêt.

| Début | Fin | Durée |
|---|---|---|
| 10/11 11:24 | 10/11 12:27 | 1 h 03 |
| 10/11 20:02 | 10/11 22:04 | 2 h 02 |
| 10/11 23:04 | 11/11 01:06 | 2 h 02 |
| 11/11 04:24 | 11/11 05:56 | 1 h 32 |
| 11/11 12:38 | 11/11 12:49 | 11 min |
| 13/11 09:15 | 13/11 09:50 | 34 min |
| 13/11 19:35 | 14/11 10:05 | 14 h 29 |
| 14/11 15:45 | 15/11 20:31 | 28 h 45 |
| 16/11 06:55 | 16/11 09:04 | 2 h 09 |
| 16/11 10:09 | 16/11 10:19 | 10 min |
| 16/11 12:19 | 17/11 09:42 | 21 h 23 |
| 17/11 16:56 | 17/11 19:43 | 2 h 47 |
| 18/11 07:16 | 18/11 08:58 | 1 h 42 |
| 18/11 16:58 | 18/11 19:57 | 2 h 59 |
| 19/11 07:32 | 19/11 08:41 | 1 h 09 |
| 19/11 14:18 | 19/11 19:33 | 5 h 15 |
| 24/11 03:49 | 24/11 09:24 | 5 h 35 |
| 24/11 14:15 | 25/11 10:26 | 20 h 11 |

## Instantanés par jour (heure de Paris)

| Jour | Instantanés | Jour | Instantanés |
|---|---|---|---|
| 09/11 (à partir de 16 h 58) | 208 | 19/11 | 546 |
| 10/11 | 607 | 20/11 | 710 |
| 11/11 | 632 | 21/11 | 693 |
| 12/11 | 709 | 22/11 | 685 |
| 13/11 | 554 | 23/11 | 700 |
| 14/11 | 334 | 24/11 | 391 |
| 15/11 | 105 | 25/11 | 427 |
| 16/11 | 322 | 26/11 | 703 |
| 17/11 | 394 | 27/11 | 697 |
| 18/11 | 661 | 28/11 (jusqu'à 00 h 49) | 24 |

Un jour complet compte environ 700 instantanés (un toutes les 2 minutes).

## Ce que cela change pour l'analyse

- **Les 168 créneaux de la semaine (7 jours × 24 h) ont des mesures** : la table `gold.reseau_heure` contient bien 168 lignes.
- **Les week-ends du 21 et 22/11 sont complets** (693 et 685 instantanés) ; celui du 14 et 15/11 est très partiel
  (samedi de 10 h 05 à 15 h 45, dimanche à partir de 20 h 31).
- Les taux (pénurie, saturation) sont des **proportions de mesures** : ils restent justes malgré les trous, mais les
  créneaux les moins mesurés sont moins précis. Les taux regroupés sont pondérés par le nombre de mesures.
- Le dashboard et les graphiques indiquent la période étudiée ; les cases trop peu mesurées sont grisées.
