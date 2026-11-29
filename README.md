# Projet dataviz : Vélib, où et quand manque-t-il des vélos ?

Mastère Big Data & IA, M1, Sup de Vinci, session 2026-2027. Enseignant : M. L. Ndao.
Auteurs : Gaëtan, Rodney, Alassane

### Contributions

| Auteur | Contributions principales |
|---|---|
| Gaëtan | Collecte, notebooks bronze / silver / gold, ontologie et requêtes SPARQL, dashboard, notebooks 04 et 05, documentation |
| Rodney | Pipeline reproductible et script de téléchargement vérifié, requêtes SPARQL pour les tournées (branche `rodney/velib-finalisation`) |
| Alassane | Fiches KPI (`docs/kpi.md`), repère de l'heure de pic et export CSV de la tournée dans le dashboard, relecture du README |

## 1. Jeu de données

- **Source** : Paris Open Data, Vélib Métropole (disponibilité des stations en temps réel).
- **Collecte** : un instantané de ~1 500 stations toutes les 2 minutes, du **09/11/2026 au 28/11/2026** (heure de Paris),
  par `src/collecter_velib.py`. Détail, interruptions et couverture : [`docs/collecte.md`](docs/collecte.md).
- **Volume** : 10 297 fichiers CSV, **15 698 489 lignes** (objectif : au moins 2 millions), 1 507 stations.
- **Dimensions** : temporelle (horodatage), géographique (station, commune, coordonnées).
- **Données non versionnées** : les CSV sont publiés dans une release GitHub et se téléchargent avec un script
  (étape 2 ci-dessous).

## 2. Persona

**Le décideur** : le responsable de la régulation du parc Vélib, qui pilote les équipes déplaçant les vélos entre stations.

**Ce qu'il décide** : quelles stations réapprovisionner ou désengorger, à quels créneaux horaires et dans quels secteurs.

**Fréquence** : plusieurs fois par jour (tournée du jour) et chaque semaine (plan type semaine / week-end).

**Question principale** : quelles stations et quels secteurs manquent de vélos ou de places, et à quelles heures de la semaine ?

Détails dans [`docs/persona.md`](docs/persona.md).

## 3. Architecture

Données (CSV) → **bronze** (Delta, RustFS) → **silver** (nettoyé) → **gold** (agrégats, PostgreSQL) → **Streamlit**.
Ontologie `.ttl` + requêtes SPARQL pour la couche sémantique.

| Couche | Contenu | Où |
|---|---|---|
| Bronze | 15 698 489 lignes brutes, noms de colonnes normalisés | `s3a://velib/bronze/velib_status` (RustFS) |
| Silver | 15 144 884 lignes nettoyées (9 règles, 553 605 lignes retirées) | `s3a://velib/silver/velib_status` |
| Gold | `station_heure` (72 250 lignes), `commune_heure` (3 312), `reseau_heure` (168), `station_resume` (1 507) | RustFS et schéma `gold` de PostgreSQL |

Règles de nettoyage et justifications : [`docs/regles_nettoyage.md`](docs/regles_nettoyage.md).
Fiches des KPI du dashboard : [`docs/kpi.md`](docs/kpi.md).

## 4. Lancer le projet

### Installations nécessaires (à faire une fois)

| Outil | Version | Pourquoi | Vérifier |
|---|---|---|---|
| Docker Desktop | récent, démarré (« Engine running ») | RustFS, PostgreSQL, Streamlit | `docker --version` |
| Git | récent | versionnage | `git --version` |
| Python | **3.12** (pas 3.13 : PySpark 3.5 ne le supporte pas) | notebooks et PySpark | `py -3.12 --version` |
| Java (JDK) | **17** (pas 21 ni plus récent : Spark 3.5 ne démarre pas) | requis par Spark | `java -version` |
| VS Code + extensions Python et Jupyter | récent | exécuter les notebooks | |

Ressources conseillées : **8 Go de RAM** minimum et **10 Go d'espace libre** (Docker, Spark et le téléchargement de
2,5 Go de données décompressées). Les bibliothèques Spark se téléchargent au premier lancement d'un notebook.

### Étape 1 : récupérer le dépôt et la configuration

```bash
git clone https://github.com/Dak-gaetan/projet-dataviz-Gaetan-Rodney-Alassane.git
cd projet-dataviz-Gaetan-Rodney-Alassane
```

Créer le fichier `.env` (il n'est pas versionné, il contient les identifiants locaux) :

```powershell
# PowerShell (Windows)
Copy-Item .env.example .env
```
```bash
# Git Bash / WSL / Linux / macOS
cp .env.example .env
```

Les valeurs par défaut conviennent pour un usage local.

### Étape 2 : télécharger les données

Les données ne sont pas versionnées. Le script télécharge l'archive de la collecte de l'équipe (637 Mo, release GitHub
`Données de collecte Velib`) et la décompresse dans `data/velib_status/` (environ 1,9 Go). Depuis n'importe quel
terminal, avec Python :

```bash
python scripts/telecharger_donnees.py
```

(`bash scripts/telecharger_donnees.sh` fait la même chose.) Le script s'arrête avec un message clair si le fichier
téléchargé n'est pas une archive valide et recommence trois fois en cas d'échec réseau. Il affiche à la fin :
`10297 fichiers CSV disponibles`.

Pour collecter soi-même de nouvelles données (optionnel, les résultats du projet reposent sur l'archive) :

```bash
docker compose --profile collect up -d collector
docker compose logs -f collector
```

### Étape 3 : démarrer les services Docker

```bash
docker compose up -d rustfs postgres dashboard
```

Services démarrés : RustFS (data lake), PostgreSQL (gold), Streamlit (dashboard).
Vérifier : `docker compose ps`. Le bucket du data lake est créé par le notebook 01.

> Ne pas utiliser `docker compose up -d` sans arguments si le profil de collecte est actif dans votre configuration :
> il relancerait la collecte.

### Étape 4 : environnement Python local et notebooks

Créer l'environnement Python et installer les paquets (une seule fois, à la racine du projet) :

```bash
# Git Bash (Windows)
py -3.12 -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
```
```powershell
# PowerShell (Windows)
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
```bash
# Linux / macOS
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Dans VS Code : ouvrir un notebook, **Sélectionner le noyau** > **Environnements Python** > **`.venv`** (Python 3.12),
puis exécuter **dans l'ordre** :

1. `01_extraction_bronze.ipynb` : CSV → bronze (Delta sur RustFS)
2. `02_silver_gold.ipynb` : nettoyage → silver, agrégats → gold, export vers PostgreSQL
3. `03_rdf_sparql.ipynb` : ontologie et requêtes SPARQL
4. `04_perception_avant_apres.ipynb` : un graphique avant/après, justifié par les principes de perception
5. `05_exploration.ipynb` : exploration des données

Le notebook 01 réécrit le bronze à chaque exécution (résultat identique) ; le 02 prend plusieurs minutes.

#### Réglages Spark selon la machine

Par défaut, Spark utilise **2 Go de mémoire et 2 cœurs**, ce qui convient à un PC de 8 Go de RAM. Avec plus de
mémoire, ajouter dans `.env` : `SPARK_DRIVER_MEMORY=4g` et `SPARK_CORES=4`. Les fichiers temporaires de Spark sont
écrits dans `data/spark_tmp/` (non versionné) et non sur le disque système.

#### Problèmes fréquents

- `import pyspark` échoue : le noyau n'est pas `.venv`, ou Python n'est pas en 3.12.
- Spark ne démarre pas ou reste bloqué sans message : vérifier `java -version`. Si la version n'est pas 17 (par
  exemple 25), installer Temurin 17 et renseigner `SPARK_JAVA_HOME` dans `.env` (voir `.env.example`).
- Spark sous Windows signale `winutils` ou `HADOOP_HOME` : avertissement sans gravité pour la lecture ; si l'écriture
  échoue, installer `winutils` pour Hadoop 3.3.
- `Espace insuffisant sur le disque` ou arrêt brutal de Java (`insufficient memory`) : libérer de la place sur le
  disque système (Spark et Windows en ont besoin) et fermer les applications lourdes ; garder les réglages par défaut.
- `creer_bucket()` échoue (connexion fermée) : RustFS vient de démarrer, attendre une minute ou lancer
  `docker compose restart rustfs`.
- La connexion à PostgreSQL échoue : si un PostgreSQL est installé sur Windows, il peut occuper le port 5432 ; mettre
  `PG_HOST=127.0.0.1` dans `.env` ou changer le port.

### Étape 5 : ouvrir le dashboard

http://localhost:8501 (disponible une fois la couche gold écrite dans PostgreSQL par le notebook 02).

Le dashboard suit un récit en trois parties (contexte, constat, recommandation) avec 5 KPI décrits dans
[`docs/kpi.md`](docs/kpi.md). Filtres dans la barre latérale : type de jour, plage d'heures et communes.
Le profil horaire repère l'heure de pic, et la tournée recommandée se télécharge en CSV (ouvrable dans Excel).

```bash
docker compose up -d --build dashboard   # après une modification de app/
```

### Arrêter / réinitialiser

```bash
docker compose down        # arrête les services (données conservées)
docker compose down -v     # arrête ET supprime les volumes (lake et PostgreSQL)
```

### Dépannage rapide

- `variable is not set` / `.env not found` : le fichier `.env` n'a pas été créé (étape 1).
- `pull access denied` : vérifier que Docker Desktop est démarré et connecté à Internet.
- Un service redémarre en boucle : `docker compose logs <service>` (ex. `rustfs`, `postgres`).

## URL des services

| Service | URL |
|---|---|
| Dashboard Streamlit | http://localhost:8501 |
| Console RustFS | http://localhost:9001 |
| JupyterLab (option, `--profile jupyter`) | http://localhost:8888 |

## 5. Résultats principaux

- **1 507 stations** analysées ; **4 stations « mortes »** (sans vélo plus de 99 % du temps : Mairie du 3ème,
  Saint-Germain - Verdun, Lacépède - Monge, Rochechouart Lamartine) sont écartées des classements.
- Stations les plus souvent sans vélo (au moins 30 mesures, hors stations mortes) : Vaillant Couturier - Desmoulins à
  Arcueil (58 % du temps), Raspail - Bac (52 %), Rougemont - Poissonnière (42 %), Haxo - Darcy (38 %).
- **Point d'attention** : une station peut être à la fois sans vélo et sans borne libre (Vaillant Couturier -
  Desmoulins : 58 % de pénurie et 54 % de saturation, soit plus de 100 % cumulés). Elle est alors bloquée, ce qui
  ressemble à un défaut d'équipement et non à une demande forte : à vérifier sur place avant d'y envoyer une équipe.
- Les créneaux de forte tension et les paires de stations proches à rééquilibrer (une manque de vélos, l'autre de
  places) sont détaillés dans le dashboard et dans la requête SPARQL 4 ([`ontologie/requetes_sparql.md`](ontologie/requetes_sparql.md)).

## 6. Structure du dépôt

```
app/          dashboard Streamlit (Dockerfile, app.py)
docker/       image Jupyter/PySpark (option)
docs/         persona, fiches KPI, règles de nettoyage, collecte, figures
notebooks/    notebooks numérotés, à exécuter dans l'ordre
ontologie/    ontologie .ttl et requêtes SPARQL
scripts/      téléchargement et préparation de l'archive, diagnostic
sql/          initialisation PostgreSQL
src/          code Python partagé (config, session Spark, collecte)
data/         données (non versionnées)
```

## 7. Conventions de travail et crédits

- Une branche par personne et par tâche, fusion par pull request relue.
- Commits clairs, à l'impératif, ex. `Ajoute la règle de nettoyage des stations hors service`.
- Le script de téléchargement reprend la structure de celui de Rodney (vérification du fichier, nouvelles tentatives).
