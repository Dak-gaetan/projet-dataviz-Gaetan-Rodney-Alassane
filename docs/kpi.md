# Fiches des quatre KPI

Les KPI sont calculés après les filtres de commune, jour et heure, sur les stations hors signalement « sans vélo dans au moins 99 % des mesures ». Les heures sont celles de Paris. Le profil CityBikes utilise une grille de dix minutes ; les CSV utilisent leurs instantanés.

| KPI | Définition | Calcul | Intérêt pour le responsable |
|---|---|---|---|
| Pénurie | Part des observations où la station ne propose aucun vélo | Somme de `nb_penuries` ÷ somme de `nb_mesures` | Évaluer le besoin de réapprovisionnement et repérer les heures critiques. |
| Saturation | Part des observations où la station n’a aucune borne libre | Somme de `nb_saturations` ÷ somme de `nb_mesures` | Évaluer les difficultés de restitution et les besoins d’enlèvement de vélos. |
| Stations observées | Nombre de stations couvertes dans le périmètre filtré | Nombre d’identifiants `station_id` distincts | Vérifier la portée géographique de la comparaison. |
| Mesures exploitables | Nombre d’états de station sous-jacents aux taux | Somme de `nb_mesures` | Évaluer la couverture des données avant d’interpréter les taux. |

Un taux se calcule en cumulant les numérateurs et les dénominateurs. Les graphiques de classement excluent les groupes de moins de 30 mesures et la recommandation retient uniquement les stations où l’incident sélectionné a été observé. La carte montre ces stations prioritaires. Le responsable vérifie la disponibilité actuelle avant de déclencher une tournée.

Les deux taux décrivent la disponibilité sur les périodes couvertes. Le chiffre de 99 % est un signal de contrôle, pas un diagnostic de panne. Pour l’archive, la propagation du dernier état valide est plafonnée à 60 minutes ; les périodes sans état récent sont exclues du dénominateur.
