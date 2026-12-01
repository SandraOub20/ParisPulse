# Rapport de l'équipe 1 : données et contexte

Équipe : Tasnim, Nihed, Sabrina, Zeineb. Le détail et les preuves sont dans les fiches d'expérience `reports/experiments/E1-*` et dans les journaux `reports/individual/E1-*`.

## 1. Question étudiée

Toutes les autres équipes prévoient à partir de nos données. Notre question : **comment fournir aux équipes 2 à 5 des comptages et un contexte sûrs, et le prouver ?**

« Sûr » veut dire ici :
1. **reproductible** : les mêmes fichiers donnent les mêmes résultats, même si on les retélécharge plus tard ;
2. **honnête sur les manques** : une heure absente reste absente, un zéro reste un zéro, et toute valeur remplacée est marquée ;
3. **sans information du futur** : chaque donnée de contexte porte l'heure à laquelle elle était réellement connue ;
4. **traçable** : chaque transformation est écrite dans un manifeste, avec les empreintes SHA-256 des fichiers.

Question autonome (approfondissement) : pour apprendre, faut-il garder les longues suites de zéros ou les remplacer par les valeurs de l'année d'avant ?

## 2. Sources de données

| Source | Contenu | Licence |
| --- | --- | --- |
| Open Data Paris, `comptage-velo-donnees-compteurs` (API v2.1) | Flux courant : comptages horaires sur une fenêtre glissante de 13 mois | Licence ODbL |
| Open Data Paris, `comptage-velo-historique-donnees-compteurs` | Archives annuelles 2023-2025 | Licence ODbL |
| calendrier.api.gouv.fr | Jours fériés de métropole | Licence Ouverte 2.0, à confirmer |
| data.education.gouv.fr | Vacances scolaires, zone C | Licence Ouverte 2.0, à confirmer |
| Référentiel E1 (`data/reference/`, Zeineb) | Grèves des transports d'Île-de-France, liste manuelle datée, avec ses sources | sources citées jour par jour |
| Open-Meteo, Previous Runs API | Météo **prévue à J-2** (température, pluie, vent), point Hôtel de Ville | CC BY 4.0 |
| Météo-France, Paris-Montsouris | Météo **observée**, pour l'analyse après coup uniquement | Licence Ouverte 2.0 |

## 3. Ce que nous avons livré

**`hist-20261117`**, livré le 19/11/2026 (`livraison/hist-20261117.zip`, Git LFS ; mode d'emploi dans [livraison/README.md](../../livraison/README.md)). Il remplace tous les instantanés précédents.

- Comptages horaires de **113 compteurs**, du 16/10/2023 au 14/11/2026 (UTC) : 27 023 heures, **3 053 599 lignes**.
- Deux ans d'archives, puis les 13 mois du flux, sans coupure.
- L'inventaire et le statut de chaque compteur, avec les sites réservés à E3.
- Le contexte : jours fériés, vacances, grèves, météo prévue et observée.

| Instantané | Date | Contenu | Rôle |
| --- | --- | --- | --- |
| `flux-20261112` | 12/11 | 1 compteur (Totem 73 bd de Sébastopol S-N) | premier essai |
| `flux-20261115` | 15/11, régénéré le 17/11 | 13 mois, 113 compteurs, grille commune | référence jusqu'au 19/11 |
| `flux-20261116` | 16/11 | même chaîne relancée sur une copie neuve | contrôle de reproductibilité |
| **`hist-20261117`** | 17/11, rempli le 19/11 | archives + flux, valeurs remplacées, grèves | **livré, seul à utiliser** |

## 4. Méthodes

La chaîne s'exécute en quatre commandes (section 10). Chaque étape écrit ses contrôles dans le manifeste.

| Étape | Méthode | Responsable |
| --- | --- | --- |
| **Extraction** (`acquire.py`) | Export de l'API en UTC ; le fichier brut est gardé intact, avec URL, licence, date et empreinte SHA-256 | Tasnim, puis Nihed pour tout le réseau (`--tout`) |
| **Préparation** (`prepare.py`) | Grille horaire complète commune aux 113 compteurs ; la date marque le **début** de l'intervalle ; doublons et heures du changement d'heure **signalés, pas supprimés** ; drapeaux `missing`, `empty_value`, `long_zero_run`, `network_gap` | Tasnim, Nihed |
| **Archives** (`archives.py`) | Somme des canaux jumeaux (R1), suivi des renommages (R1 bis), lignes sans identifiant écartées (R2), seuls les 113 compteurs du flux gardés (R3) | Nihed |
| **Inventaire** (`quality.py`) | Statut de chaque compteur décidé avant la période de test ; groupes de sites (directions d'un même lieu, à moins de 100 m) ; **sites entiers** réservés à E3 ; voisins à moins de 300 m | Zeineb |
| **Contexte** (`context.py`) | Chaque information porte un `available_at` : calendrier connu à l'avance, grève connue 24 h avant, prévision météo de J-2 (+ 6 h de publication), observation 24 h après | Nihed ; grèves : Zeineb et Sabrina |
| **Remplacements** (`fill_counts.py`) | Heure sans mesure → valeur de J-7 ; longue suite de zéros → année d'avant ; sites réservés rendus « nouveaux ». Une valeur remplacée n'est **jamais une cible** (`is_scoreable` faux) et `count_raw` garde l'original | Sabrina |

**Choix de principe :** on signale au lieu d'effacer. Chaque équipe décide ensuite ce qu'elle fait d'une heure douteuse, et `src/data/original.py` permet de retrouver les valeurs d'origine.

## 5. Vérifications

| Point | Vérification | Résultat |
| --- | --- | --- |
| **Stabilité de la source** | Même compteur téléchargé à 3 jours d'écart, comparé heure par heure ([EXP-E1-01](../experiments/E1-extraction.md)) | 9 408 heures identiques sur 9 431 (99,8 %), aucune heure manquante comblée après coup. Les 23 différences tombent toutes sur le premier jour de la fenêtre de 13 mois, que la source rogne. **La Ville ne réécrit pas son passé : un instantané suffit pour rejouer une expérience.** |
| **Fuseau horaire** | Profils horaires des deux sens d'un même site ([alertes](../experiments/E1-alertes-manifeste.md)) | Pics à 8-9 h et 18 h (heure de Paris). Quand un sens a un pic inattendu, le sens opposé a le sien à l'heure attendue : c'est l'usage réel, pas une erreur de fuseau. |
| **Alertes du manifeste** | Chaque type d'alerte vérifié dans `counts.csv` | Flux : 229 alertes, toutes expliquées (heure perdue au passage à l'heure d'hiver, journées non publiées, pics liés au sens). Historique : 431 alertes expliquées. |
| **Relecture du code** | Chaque défaut prouvé par un test avant d'être corrigé | 4 erreurs corrigées, dont de fausses pannes (`network_gap`) sur des compteurs pas encore installés ou déjà arrêtés |
| **Archives** | Comparaison avec le flux sur la période commune | 100 % d'heures identiques après la somme des canaux jumeaux ; continuité au 16/10/2025 revérifiée |
| **Sélection sans fuite** | Test automatique | Modifier toutes les heures après la date de sélection ne change aucun statut ; aucun groupe de sites n'a deux rôles |
| **Contexte** | Audit de jointure et relecture ligne par ligne | Aucune ligne créée ni perdue (`context_join_audit.json`) ; délais de disponibilité respectés |
| **Livraison, côté consommateur** | Script indépendant qui recalcule J-7 et l'année d'avant sans réutiliser le code de remplissage ([fiche](../experiments/E1-verification-livraison)) | 52 contrôles : 47 conformes ; 36 350 valeurs remplacées recalculées, toutes conformes ; 5 écarts, dont 1 à traiter (section 7) |
| **Tests** | `pytest` et `ruff` | 140 tests verts le 24/11/2026 |

## 6. Résultats

**Contenu de `hist-20261117`** : 96,6 % d'heures observées, 104 heures de panne de tout le réseau (`network_gap`), 36 350 valeurs remplacées (18 385 par J-7, 17 965 par l'année d'avant).

**Statut des compteurs** ([EXP-E1-02](../experiments/E1-inventaire-selection.md)) :

| Statut | Compteurs | Sites | Usage |
| --- | --- | --- | --- |
| `retained` | 67 | | apprentissage (E2) |
| `robustness` | 30 | | apprentissage ; série moins favorable (manques, zéros, historique court), évaluée à part |
| `reserved_dev_new` | 5 | 4 | validation des nouveaux sites (E3) |
| `reserved_test_new` | 10 | 5 | test final des nouveaux sites (E3) |
| `excluded` | 1 | | inutilisable (106 av. Denfert-Rochereau NE-SO) |

Les 97 compteurs `retained` + `robustness` forment `S_train`, utilisé par E2.

**Intérêt du contexte, mesuré par E2** ([EXP-E2-04](../experiments/EXP-E2-04.md)) : avec notre contexte, l'erreur baisse de 0,64 vélo/h pour le HGB et de 1,15 pour le MLP, avec une amélioration sur 86 et 88 compteurs sur 95. **Le gain vient surtout du calendrier** (6 à 10 vélos/h d'erreur évités les jours fériés). La météo prévue apporte peu (0,17, sous le seuil de bruit), et les grèves rien en été, faute de grève sur la période.

**Question autonome, les longues suites de zéros** ([EXP-E1-04](../experiments/E1-zeros-apprentissage.md)) : le protocole et la règle de décision ont été fixés avant tout résultat, et le code est prêt (`zeros_experiment.py`). **La comparaison n'a pas été lancée** : elle attendait le branchement du modèle d'E2. Côté livraison, le remplacement par l'année d'avant touche peu les blocs évalués (186 heures en diagnostic et en test).

## 7. Cas d'échec et limites connues

1. **Décalage de 2 h en juillet 2026, signalé par E2.** Les 9, 10, 13 et 15 juillet, environ 90 compteurs sur 97 ont leur pic du matin à 7 h au lieu de 9 h (environ la moitié le 16 juillet). Sans ces jours, la MAE du HGB d'E2 passe de 22,25 à 19,25. 2 h, c'est l'écart entre l'UTC et l'heure de Paris en été : l'erreur vient soit de la source, soit de notre extraction. **Nous ne l'avons pas encore expliqué.** C'est la principale limite de notre livraison, et elle échappe à nos contrôles de fuseau, qui portaient sur des profils moyens.
2. **Sites de test d'E3 : 6 jours de mesures au lieu de 7** à leur première origine. Le 23/09/2026, jour de leur installation fictive, n'a pas été publié sur tout le réseau. Proposition : installer ces sites le 22/09.
3. **Journées entières sans mesure sur tout le réseau** : 22/08, 23/09, 04/10 et 25/10/2026, plus une heure à chaque passage à l'heure d'hiver.
4. **Valeurs aberrantes gardées comme cibles** : 29 heures au-dessus de 1 500 vélos/h sur 5 compteurs, signalées par E2. Celle de la rue Lecourbe NE-SO (8 190 vélos à 5 h, le 22/10/2023) est clairement une erreur ; les 20 heures du Totem Sébastopol (au plus 1 618) sont plausibles.
5. **Le drapeau `long_zero_run` est rétrospectif** : il est posé en voyant toute la série. Le remplacement par l'année d'avant s'appuie dessus, mais ces valeurs ne sont jamais des cibles, et E2 ne lit que les vraies mesures en entrée.
6. **Une valeur remplie n'est pas neutre comme entrée.** E2 l'a montré : sans précaution, 5 234 horizons auraient lu comme « même heure 7 jours avant » une valeur qui venait en réalité de 14 jours avant. E2 lit donc uniquement les mesures réelles (D-11).
7. **Pas de colonne `available_at` dans `counts.csv`** : le délai de publication de 24 h est supposé fixe.
8. **Stabilité de la source vérifiée sur un seul compteur, à 3 jours d'écart.** Direction et groupes de sites sont déduits du nom et de la distance, sans vérification sur place. Le recensement des grèves est manuel, donc peut-être incomplet.
9. **Reproductibilité** : le brut assemblé des archives n'est pas dans le zip, et les empreintes des fichiers de grèves dans le manifeste ont été calculées avec des fins de ligne Windows.

## 8. Contribution et utilisation des partenaires

**Qui a fait quoi dans l'équipe**

| Membre | Contributions principales |
| --- | --- |
| Tasnim | Extraction et préparation (`acquire.py`, `prepare.py`) ; relecture du code de la grille commune et 4 corrections ; explication des alertes ; stabilité de la source ; vérification de la livraison ; rapport d'équipe |
| Nihed | Préparation de tout le réseau, grille commune, direction, drapeau `network_gap` ; contexte sans information du futur ; assemblage des archives 2023-2025 |
| Sabrina | Étude des longues suites de zéros ; remplacements J-7 et année d'avant ; sites rendus « nouveaux » pour E3 ; grèves dans le contexte ; livraison |
| Zeineb | Inventaire et statuts (`quality.py`), groupes de sites, tirage des sites réservés, voisins ; référentiel des grèves |

**Avec les autres équipes**

| Équipe | Ce qu'E1 lui fournit | Usage vérifié |
| --- | --- | --- |
| E2 | `counts.csv`, `context.csv`, statuts, masque `is_scoreable` | Oui : 97 compteurs `S_train`, 9 groupes réservés exclus, contexte complet utilisé. Retours reçus : D-11, valeurs aberrantes, décalage de juillet |
| E3 | 9 sites réservés, rendus « nouveaux », avec 7 jours d'historique prévus | E3 travaille sur `hist-20261117` et `S_dev_new` ; l'écart de 6 jours reste à trancher |
| E4 | Statuts, listes de sites, trous du réseau | `proto-v1` aligné sur nos sites réservés et sur `hist-20261117` |
| E5 | Tout l'instantané, coordonnées pour la carte | Intégré dans l'application (rapport E5, section 4) |

## 9. Recommandation et limites

**Recommandation :**
- Utiliser **`hist-20261117` et lui seul**, en ne prenant comme entrées que les vraies mesures (`count_raw` quand `is_observed`), comme l'a fait E2.
- Garder le principe « signaler, pas effacer » : c'est grâce à lui qu'E2 a pu choisir de n'utiliser que les vraies mesures en entrée (D-11).
- Garder le contexte, surtout le calendrier : c'est la seule source dont le gain est clairement mesuré.

**À faire dans une suite :**
1. Expliquer et corriger le décalage de 2 h de juillet, puis ajouter un contrôle **jour par jour** du pic du matin, et non plus seulement sur des profils moyens.
2. Lancer l'étude A/C des suites de zéros avec le modèle d'E2.
3. Refaire le test de stabilité sur tout le réseau et à plusieurs semaines d'écart.
4. Ajouter `available_at` dans `counts.csv`.
5. Trancher les cas ouverts : date d'installation des sites E3, valeur aberrante de la rue Lecourbe, empreintes des grèves.

**Limites :** protocole `proto-v1` non validé par le professeur ; directions et groupes de sites non vérifiés sur le terrain ; grèves recensées à la main.

## 10. Refaire les données

Pour récupérer la livraison : suivre [livraison/README.md](../../livraison/README.md) (`git lfs pull`, puis `unzip`).

Pour reconstruire un instantané du flux (détail dans [src/data/README.md](../../src/data/README.md)) :

```bash
uv run python -m src.data.acquire --tout --snapshot <snapshot_id>
uv run python -m src.data.quality --snapshot <snapshot_id> --figures
uv run python -m src.data.context --snapshot <snapshot_id>
uv run python -m src.data.fill_counts --snapshot <snapshot_id>
```

Les archives s'ajoutent avec `src/data/archives.py` (voir la [fiche historique](../experiments/E1-historique.md)). Le flux de la Ville est une fenêtre glissante de 13 mois : un téléchargement fait aujourd'hui ne contient plus exactement la même période. Pour retrouver nos chiffres, il faut donc partir de l'instantané livré, dont les empreintes sont dans `data/manifests/hist-20261117.json`.
