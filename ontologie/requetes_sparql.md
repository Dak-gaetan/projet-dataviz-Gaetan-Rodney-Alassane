# Trois questions de régulation en SPARQL

Le notebook 03 exécute ces trois requêtes sur les profils de `gold.station_heure` chargés dans le graphe. Il précise leur périmètre de communes et de créneaux. Les taux sont pondérés par le nombre de mesures. Les stations signalées sans vélo dans au moins 99 % des mesures de la période sont exclues du graphe.

## 1. Quelles stations faut-il réapprovisionner en priorité le matin en semaine ?

Retourne les dix stations ayant les taux de pénurie les plus élevés entre 7 h et 9 h incluses, du lundi au vendredi, avec au moins 30 mesures.

```sparql
PREFIX v: <http://example.org/velib#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?id ?nom ?commune (SUM(?n) AS ?mesures)
       (SUM(?penurie) / SUM(?n) AS ?tauxPenurie)
WHERE {
  ?profil a v:ProfilHoraire ; v:profilDe ?station ; v:jourSemaine ?jour ;
          v:heureLocale ?heure ; v:nbMesures ?n ; v:nbPenuries ?penurie .
  ?station v:stationId ?id ; v:nom ?nom ; v:situeDans ?zone .
  ?zone rdfs:label ?commune .
  FILTER(?jour <= 5 && ?heure >= 7 && ?heure <= 9)
}
GROUP BY ?id ?nom ?commune
HAVING (SUM(?n) >= 30 && SUM(?penurie) > 0)
ORDER BY DESC(?tauxPenurie) DESC(?mesures) ?id
LIMIT 10
```

## 2. Dans quelles communes faut-il dégager des bornes le soir ?

Compare les communes entre 17 h et 19 h incluses, tous jours confondus. Une commune est retenue si au moins 30 mesures et une saturation ont été observées.

```sparql
PREFIX v: <http://example.org/velib#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?commune (COUNT(DISTINCT ?station) AS ?stations)
       (SUM(?n) AS ?mesures) (SUM(?saturation) / SUM(?n) AS ?tauxSaturation)
WHERE {
  ?profil a v:ProfilHoraire ; v:profilDe ?station ; v:heureLocale ?heure ;
          v:nbMesures ?n ; v:nbSaturations ?saturation .
  ?station v:situeDans/rdfs:label ?commune .
  FILTER(?heure >= 17 && ?heure <= 19)
}
GROUP BY ?commune
HAVING (SUM(?n) >= 30 && SUM(?saturation) > 0)
ORDER BY DESC(?tauxSaturation) DESC(?mesures) ?commune
```

## 3. Quels jours et quelles heures présentent le plus de pénuries ?

Classe les créneaux disponibles sur le périmètre du graphe pour préparer la tournée hebdomadaire. Le jour 1 correspond au lundi.

```sparql
PREFIX v: <http://example.org/velib#>
SELECT ?jour ?heure (SUM(?n) AS ?mesures)
       (SUM(?penurie) / SUM(?n) AS ?tauxPenurie)
       (SUM(?saturation) / SUM(?n) AS ?tauxSaturation)
WHERE {
  ?profil a v:ProfilHoraire ; v:jourSemaine ?jour ; v:heureLocale ?heure ;
          v:nbMesures ?n ; v:nbPenuries ?penurie ; v:nbSaturations ?saturation .
}
GROUP BY ?jour ?heure
HAVING (SUM(?n) >= 30 && SUM(?penurie) > 0)
ORDER BY DESC(?tauxPenurie) DESC(?mesures) ?jour ?heure
LIMIT 10
```
