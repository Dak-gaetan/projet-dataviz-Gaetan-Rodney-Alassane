# Requêtes SPARQL

Elles sont exécutées dans `notebooks/03_rdf_sparql.ipynb` sur le graphe `ontologie/graphe_velib.ttl` (ontologie `ontologie/ontologie_velib.ttl` + données de la couche gold).

Préfixes communs à toutes les requêtes :

```sparql
PREFIX :     <http://example.org/velib#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>
```

## 1. Quelles stations manquent le plus de vélos ?

*Utile au persona :* Choisir où envoyer les camions en priorité. Stations en service uniquement, au moins 200 mesures.

```sparql
SELECT ?station ?nom ?commune ?tauxPenurie ?tauxSaturation
WHERE {
  ?s a :StationEnService ;
     :stationId ?station ;
     :nom ?nom ;
     :nbMesures ?n ;
     :tauxPenurie ?tauxPenurie ;
     :tauxSaturation ?tauxSaturation ;
     :situeDans/:nomCommune ?commune .
  FILTER (?n >= 200)
}
ORDER BY DESC(?tauxPenurie)
LIMIT 10
```

## 2. Quelles communes sont les plus en tension ?

*Utile au persona :* Repérer les secteurs où concentrer les équipes. Communes d'au moins 5 stations.

```sparql
SELECT ?commune
       (COUNT(?s) AS ?nbStations)
       (AVG(?tp) AS ?penurieMoyenne)
       (AVG(?ts) AS ?saturationMoyenne)
WHERE {
  ?s a :StationEnService ;
     :tauxPenurie ?tp ;
     :tauxSaturation ?ts ;
     :situeDans/:nomCommune ?commune .
}
GROUP BY ?commune
HAVING (COUNT(?s) >= 5)
ORDER BY DESC(?penurieMoyenne)
LIMIT 10
```

## 3. À quelles heures les stations sont-elles en pénurie ?

*Utile au persona :* Planifier les tournées, en distinguant semaine et week-end.

```sparql
SELECT ?typeJour ?heure (COUNT(DISTINCT ?station) AS ?nbStationsEnPenurie)
WHERE {
  ?c a :CreneauPenurie ;
     :typeJour ?tj ;
     :heure ?heure ;
     :concerneStation ?station .
  ?tj rdfs:label ?typeJour .
}
GROUP BY ?typeJour ?heure
ORDER BY ?typeJour ?heure
```

## 4. Où déplacer des vélos ? (pénurie et saturation à proximité)

*Utile au persona :* Paires de stations d'un même carreau d'environ 1 km : l'une sans vélo, l'autre sans place libre, à la même heure en semaine.

```sparql
SELECT ?heure ?stationPenurie ?stationSaturee ?commune ?tauxPenurie ?tauxSaturation
WHERE {
  ?cp a :CreneauPenurie ;
      :typeJour :Semaine ;
      :heure ?heure ;
      :concerneStation ?sp ;
      :tauxCreneau ?tauxPenurie .
  ?cs a :CreneauSaturation ;
      :typeJour :Semaine ;
      :heure ?heure ;
      :concerneStation ?ss ;
      :tauxCreneau ?tauxSaturation .
  ?sp :dansCarreau ?carreau ;
      :nom ?stationPenurie ;
      :situeDans/:nomCommune ?commune .
  ?ss :dansCarreau ?carreau ;
      :nom ?stationSaturee .
  FILTER (?sp != ?ss)
}
ORDER BY DESC(?tauxPenurie + ?tauxSaturation)
LIMIT 15
```
