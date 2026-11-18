# Vélib’ · Où et quand rééquilibrer le réseau ?

Mastère Big Data & IA, M1, Sup de Vinci, 2026–2027. Enseignant : M. L. Ndao.

Auteurs : Gaetan, Rodney et Alassane.

Le **responsable de la régulation Vélib’** décide où envoyer les équipes pour remettre des vélos ou libérer des bornes. Il prépare des tournées plusieurs fois par jour et ajuste le dispositif chaque semaine. Notre question est : **quelles stations et communes manquent de vélos ou de bornes, et à quels créneaux ?** Voir le [persona](docs/persona.md) et les [quatre fiches KPI](docs/kpi.md).

## Données

Le parcours reproductible utilise [l’archive CityBikes de septembre 2026](https://data.citybik.es/dumps/by-network/2026/202609-velib-stats.parquet). Elle contient **3 232 135 observations brutes** et **1 521 codes de station distincts**, du 1ᵉʳ au 30 septembre en UTC. Les coordonnées sont fournies par l’archive ; les communes sont ajoutées à partir du [flux Paris Data](https://opendata.paris.fr/explore/dataset/velib-disponibilite-en-temps-reel/) par code de station. Ce référentiel reflète le réseau au moment de son téléchargement : les stations sans correspondance restent dans « Commune non renseignée ». Le script vérifie le SHA-256 de l’archive. Les fichiers et bases de données sont exclus du dépôt.

Bike-share data by CityBikes contributors and available from https://data.citybik.es. Archive et flux Paris Data sous licence [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

La collecte de l’équipe du **9 au 15 novembre 2026 (UTC)** a produit **4 849 004 lignes Bronze** et **4 567 463 lignes Silver**. Ce parcours reste utilisable avec les CSV collectés par l’équipe ou avec une nouvelle collecte. Les deux périodes sont présentées séparément dans le [bilan du nettoyage](docs/regles_nettoyage.md).

## Reproduire le projet après un clone

Prérequis : Docker Desktop en mode Linux (ou Docker Engine et Compose), Git, Python ≥ 3.11 pour le téléchargement. Prévoir environ 10 Go libres et une connexion Internet pour les images et dépendances Spark.

1. Créer `.env` à partir de `.env.example` et télécharger les données à la racine du dépôt.

   ```powershell
   Copy-Item .env.example .env
   python scripts/telecharger_donnees.py
   ```

   Sous Linux/macOS : `cp .env.example .env`, puis `python3 scripts/telecharger_donnees.py`.

2. Démarrer les services et JupyterLab.

   ```bash
   docker compose up -d --build
   docker compose --profile jupyter up -d --build jupyter
   ```

3. Ouvrir JupyterLab sur <http://localhost:8888> avec le jeton `JUPYTER_TOKEN` défini dans `.env`. Exécuter toutes les cellules, dans cet ordre :

   | Notebook | Résultat |
   |---|---|
   | [01 · Extraction Bronze](notebooks/01_extraction_bronze.ipynb) | Observations brutes et référentiel dans Delta sur RustFS. Vérification du nombre de lignes. |
   | [02 · Silver et Gold](notebooks/02_silver_gold.ipynb) | Nettoyage chiffré, agrégats par station, commune et créneau, publication dans PostgreSQL. |
   | [03 · RDF et SPARQL](notebooks/03_rdf_sparql.ipynb) | Ontologie et résultats des trois questions de régulation. |
   | [04 · Perception](notebooks/04_perception_avant_apres.ipynb) | Camembert naïf, barres corrigées et justification des choix perceptifs. |
   | [05 · Exploration](notebooks/05_exploration.ipynb) | Couverture, profils horaires et classements. |

4. Ouvrir le dashboard sur <http://localhost:8501>. Filtrer par commune, jour ou heure, puis choisir la pénurie ou la saturation pour orienter la tournée.

On peut aussi exécuter les notebooks dans VS Code avec **Python 3.11 ou 3.12 et Java 17**, après `python -m pip install -r requirements.txt` dans un environnement virtuel. Renseigner `SPARK_JAVA_HOME` dans `.env` si nécessaire. Le conteneur Jupyter évite la configuration de Java et Hadoop sous Windows.

## Collecte CSV de l’équipe

Avec les fichiers de novembre, placer les CSV `velib_*.csv` dans `data/velib_status/` et choisir `SOURCE_VELIB=instantanes` dans `.env`. Relancer 01 puis 02 pour reconstruire Gold. Pour créer un instantané de test, exécuter `python scripts/telecharger_donnees.py --instantane`. Pour refaire une collecte sur plusieurs jours, lancer `docker compose --profile collect up -d collector` et suivre `docker compose logs -f collector`. Un seul instantané sert à vérifier le fonctionnement.

## Interprétation

CityBikes enregistre les changements d’état. Le notebook 02 calcule donc les taux sur une grille régulière de dix minutes. Il propage le dernier état valide pendant au plus une heure. Les périodes non couvertes sont exclues des taux. La collecte CSV utilise ses observations réelles. Les indicateurs portent sur la disponibilité observée et les recommandations guident la préparation des tournées.

Les [requêtes SPARQL](ontologie/requetes_sparql.md) et les [principes de perception du cours](https://github.com/laminendao/cours_dataviz/tree/main/seances/S04-perception) sont documentés avec les notebooks.

## Dépannage

- `docker compose ps` puis `docker compose logs rustfs postgres dashboard` pour identifier un problème de service.
- Si le dashboard affiche « couche Gold indisponible », vérifier PostgreSQL, exécuter les notebooks 01 et 02, puis cliquer sur « Actualiser ».
- La console RustFS est sur <http://localhost:9001>. Le notebook 01 crée le bucket.
- `docker compose --profile jupyter --profile collect down` arrête les services et conserve les données.

Les contributions se font sur des branches et sont relues par pull request. Les commits décrivent les changements et conservent les auteurs d’origine.
