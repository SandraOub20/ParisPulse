# E5-CACHE-001 - Quand un cache réduit-il le temps d'attente ?

> **MESURES INTERMÉDIAIRES DE L'IMPLÉMENTATION ACTUELLE.** Les caches testés sont des
> prototypes isolés dans `src/app/cache_experiment.py` ; ils ne sont **pas** intégrés au
> service, au parcours, au traitement par lot ni à l'interface. Ces mesures ne décrivent
> pas les performances d'une application intégrée finale.

- **Date, équipe, responsable :** 24/11/2026, E5, responsabilité « Application et passage
  à l'échelle ». Question E5 du plan (`PLAN_PROJET.md` §5). Partenaires : aucun contacté.
- **Statut de la fiche :** **pré-enregistrée** avant toute mesure. Les sections
  « Question », « Couches », « Mesures » et « Règle de décision » ne sont plus modifiées
  après le calcul ; tout écart est consigné au § « Écarts au plan ».

## Question

Quelle couche de cache, s'il y en a une, réduit nettement le temps d'attente, à sorties
strictement identiques et avec une invalidation fiable ?

## Couches testées (prototypes isolés)

- **C1 - historique analysé par instantané** : un fichier `pickle` par compteur, écrit une
  fois ; index avec empreinte de l'instantané et empreinte de chaque fichier.
- **C2 - résultat de prévision routée** : clé = empreinte de l'instantané, version du
  contexte, protocole, cas, budget et bornes du support, version du routage, latence de
  publication, seuil de fraîcheur, empreinte du catalogue des méthodes (disponibilités),
  version du format de cache.
- **C3 - index des prévisions E3 enregistrées** : `case_id` → lignes, construit une fois,
  invalidé si un fichier source change.

Format : `pickle` uniquement (Parquet exclu : `pyarrow` n'est pas une dépendance déclarée).
Fichiers de cache écrits hors dépôt (dossier de travail temporaire), jamais dans
`artifacts/cache/`. Avant tout `pickle.loads`, l'empreinte SHA-256 du fichier est vérifiée.

## Mesures (processus Python neuf pour chaque mesure)

| Scénario | Froid | Chaud | Répétitions |
|---|---|---|---|
| S1 - un compteur (usage interactif) | lecture V1 par balayage du CSV | lecture C1 | 5 |
| S2 - même cas redemandé | routage et prévision | lecture C2 | 5 |
| S3 - lot de 25 cas (mêmes cas que E5-SCALE-001) | lecture complète du CSV + routage | C1 + routage ; C2 seul | 3 |
| S4 - 15 cas E3 enregistrés | balayage du fichier E3 par cas | C3 | 5 |

Rapportés : médiane, min, max, temps de construction de chaque couche, taille sur disque,
pic mémoire, point d'équilibre (nombre de requêtes à partir duquel la construction est
amortie). Les temps « froids » sont **remesurés dans la même session** (variations de
vitesse de la machine observées le même jour).

Données : instantané réel `hist-20261117` (archive du dépôt) ; cas E4 `proto-v1`
(branche `Team4`, empreintes contrôlées), split validation, origine `2026-06-30T22:00Z`.

## Contrôles

- Sorties identiques avec et sans cache (S1, S2, S3, S4).
- Chaque composante de la clé C2 modifiée → échec de lecture (miss).
- Entrée corrompue ou manquante → recalcul normal, jamais de valeur inventée.
- `use_cache=False` → le cache n'est jamais lu ni écrit.
- Changement d'instantané ou de fichier source → C1 / C3 invalidés.

## Règle de décision (fixée avant mesure)

Une couche est **recommandée** seulement si :
1. sa médiane à chaud est **≤ 50 %** de sa médiane à froid ;
2. les sorties sont **identiques** ;
3. **tous** les tests d'invalidation passent.

Sinon : « pas de gain significatif », documenté comme tel. Aucune intégration n'est faite
dans cette expérience ; une intégration éventuelle serait une étape séparée et approuvée.

## Garde-fou de durée

Durée attendue : 3 à 5 min (jusqu'à 15–20 min si la machine ralentit). Au-delà d'un budget
fixé dans la commande, l'expérience s'arrête et les résultats partiels sont rapportés,
sans relance répétée.

## Résultats mesurés

Relance du 25/11/2026, `E5-cache-rerun/` : plan complet (43 exécutions) en 140 s, aucun
événement de veille Windows pendant l'exécution, empreintes des données contrôlées.

| Couche, scénario | Froid : médiane [min–max] | Chaud : médiane [min–max] | Chaud / froid | Pic mémoire froid → chaud |
|---|---|---|---|---|
| C1, S1 (1 compteur) | 3,497 s [3,468–3,543] | 0,0025 s [0,0023–0,0027] | 0,07 % | 164 → 86 Mo |
| C2, S2 (même cas) | 0,121 s [0,113–0,127] | 0,0116 s [0,0108–0,0144] | 9,6 % | 90 → 88 Mo |
| C1, S3 (25 cas) | 9,313 s [9,267–9,391] | 1,788 s [1,779–1,818] | 19,2 % | 674 → 104 Mo |
| C2, S3 (25 cas) | 9,313 s [9,267–9,391] | 0,248 s [0,239–0,255] | 2,7 % | 674 → 87 Mo |
| C3, S4 (15 cas) | 0,925 s [0,918–0,929] | 0,095 s [0,091–0,098] | 10,3 % | 99 → 97 Mo |

| Couche | Construction | Disque | Point d'équilibre |
|---|---|---|---|
| C1 | 8,29 s | 110,1 Mo (113 compteurs) | 2,4 requêtes (S1) ; 27,5 cas, soit 1,1 lot (S3) |
| C2 | 2,67 s (25 entrées, calcul compris) | 0,1 Mo | non mesurable (voir limites) |
| C3 | 0,19 s | 2,6 Mo (930 cas) | 3,4 requêtes |

Contrôles réels : S1, S3 (25/25 lectures C2 réussies) et S4 (15/15) identiques avec et sans
cache. Le cas de S2 est le premier des 25 cas comparés en S3.

## Analyse, limites et décision

**Décision (règle pré-enregistrée).** Les trois couches sont **recommandées** : chaud ≤ 50 %
du froid, sorties identiques et tests d'invalidation passants (156 tests E5). Aucune n'est
intégrée ; l'intégration reste une étape séparée à approuver.

C1 donne le plus grand gain absolu pour un compteur isolé ; C2 pour un lot déjà calculé ;
C3 accélère un balayage déjà inférieur à 1 s pour 15 cas (gain absolu faible).

Limites :
- « Froid » signifie sans cache applicatif : le cache disque de Windows n'est pas vidé. Les
  temps excluent le démarrage de Python ; une seule machine, sur batterie au lancement.
- **Empreinte de l'instantané lue dans `context.json`, non recalculée à chaud.** Une
  intégration doit détecter un changement de `counts.csv` (414 Mo) ; ce coût n'est pas mesuré pour
  C1 et C2 et pourrait annuler le gain de C2 en S2. L'empreinte des prévisions E3 et des modèles est, elle, comptée pour C2.
- Le surcoût d'écriture de C2 ressort à 0 car il est borné à 0 : la construction profite
  d'un processus déjà amorcé, S2 froid non. Le point d'équilibre « 0 » de `summary.json`
  n'est donc **pas** interprétable.
- S2 à froid exclut le chargement de l'historique (fourni par C1) ; S3 à chaud mesure des
  cas déjà en cache.
- La clé C2 ne contient pas l'empreinte du code des méthodes : modifier un calcul E2/E3
  sans changer `ROUTING_VERSION` laisserait une entrée périmée. `context_version` vaut
  `None` dans ces mesures. À traiter avant toute intégration.
- 25 cas et une seule origine ; routage v0.3 provisoire, non validé par E4.

## Écarts au plan

Entrées 1 à 4 écrites le 25/11/2026, **avant** la seconde mesure :

1. **Première exécution invalide (24/11/2026), conservée dans `E5-cache/`.** Arrêtée avant
   `verify` : aucune mesure S1–S4. `build_c2` y vaut 7 248 s parce que le PC est entré en
   veille (journal Windows : 20:06:03 à 22:06:40) ; ce n'est pas un coût de cache. Seule
   retouche : le chemin personnel du manifeste est remplacé par `<work-dir>`.
2. **Une seule relance, approuvée par le responsable E5**, par dérogation au § « Garde-fou
   de durée » ; dossiers de travail et de sortie neufs (`E5-cache-rerun/`), veille automatique
   bloquée pendant l'exécution seulement.
3. **Clé C2 complétée** par l'empreinte du contenu des prévisions E3 enregistrées et des
   modèles (exigée par le contrat §9). Son calcul est compté dans les temps à chaud.
4. **Garde-fou renforcé** (une tâche est interrompue quand le budget est épuisé) et
   masquage du dossier de travail corrigé. Règle de décision et scénarios inchangés.

Ajouté après la mesure :

5. Un premier lancement de la relance a échoué avant le démarrage de l'expérience (chemin
   de Python introuvable dans le script de lancement) : aucune mesure, aucun fichier produit.

## Lien vers données de résultats

Relance valide : `reports/experiments/E5-cache-rerun/`. Première exécution invalide :
`reports/experiments/E5-cache/`. Contenu de chaque dossier : journal des mesures (JSONL, écrit au fil de l'eau),
synthèse, contrôles de cohérence et manifeste.
