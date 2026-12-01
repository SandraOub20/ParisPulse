# Journal individuel - Rachad (équipe 5, application et intégration)

Format : [doc/SUIVI_ET_REMISE.md §4](../../doc/SUIVI_ET_REMISE.md). Deux missions, dans l'ordre :
la fiabilité (branche `Team5-fiabilité`), puis la documentation (branche `Team5-VF-docs`).
Outils : VS Code, Claude Code, Python 3.11, pandas, Streamlit, pytest et Git.

---

## Mission 1 - Fiabilité, export et tests (24 au 27/11/2026)

**Objectif** : que l'application réagisse correctement quand les données manquent ou qu'un
modèle échoue, et exporter les résultats sans dévoiler les vraies mesures trop tôt.

**Travail réalisé**

- **Module de fiabilité** (`src/app/reliability.py`). Il agit à trois moments :
  - **avant le calcul**, il vérifie l'historique. Pour prévoir demain à 8 h, la méthode
    « semaine précédente » lit la mesure d'il y a 7 jours à 8 h, soit 24 mesures pour une
    journée. L'écran affiche « suffisant », « 3 des 24 mesures manquent », ou
    « insuffisant ». Dans ce dernier cas, le bouton de calcul est désactivé ;
  - **après le calcul**, il signale les heures manquantes, par exemple « sans prévision de la
    21e à la 24e heure » ;
  - **en cas de panne**, il affiche une phrase claire au lieu d'une page d'erreur technique.
- **Export** (`src/app/export.py`). Le fichier ZIP contient :
  - un fichier de scores, présent **seulement après** la révélation des mesures ;
  - une empreinte numérique de chaque fichier, une sorte de signature qui prouve qu'il n'a
    pas été modifié.
- **88 tests automatiques**, dont 6 parcours sur de vrais compteurs parisiens.

**Contrôles et résultats chiffrés**

- **Aucune mesure dévoilée avant la révélation**, et aucune information du futur utilisée.
- **Validé sur 3 783 vrais cas** (97 compteurs × 39 dates) : le nombre de mesures manquantes
  annoncé avant le calcul correspond **à 100 %** aux heures ensuite remplacées.
- **Cas normal** (avenue de la Grande Armée, 13/10/2026) : 24 heures prévues sur 24, erreur
  moyenne de 7,0 vélos par heure.
- **Cas difficile** (même compteur, 25/10/2026) : la source n'a aucune mesure ce jour-là.
  L'application n'invente pas de score, elle l'explique.
- **Installation depuis une copie neuve** : 17 secondes, tests réussis, application lancée.

**Analyse critique**

- **Ma première version donnait trop d'alertes** : 1 437 cas sur 3 783, alors que les
  prévisions étaient complètes. En ne comptant que les mesures réellement lues par la
  méthode, je suis descendu à 310 cas.
- **Je ne bloque le calcul que s'il n'y a aucune mesure sur 4 semaines**, car la méthode peut
  encore utiliser les semaines plus anciennes.
- **Les vraies données ont révélé un plantage** du modèle Chronos-2 de l'équipe 3. Il est
  maintenant affiché comme un message clair, et le bug a été signalé puis corrigé par
  l'équipe 3.
- **Limite** : mes 6 cas réels sont en octobre, période réservée au test final. Ils vérifient
  le code, pas les modèles.

**Suite** : la branche est sur GitHub mais pas encore intégrée à la version commune `dev`.

---

## Mission 2 - Documentation, rapport et démonstration (27 et 28/11/2026)

**Objectif** : décrire l'application telle qu'elle fonctionne vraiment et préparer la
présentation, avec des exemples tirés de vrais calculs.

**Travail réalisé**

- **Fichiers mis à jour** :
  - `README.md` : présentation principale du projet ;
  - `src/app/README.md` : guide de l'application, réécrit ;
  - `doc/ARCHITECTURE.md` : comment les équipes 1 à 4 transmettent données et modèles à
    l'application.
- **Fichiers créés dans `reports/teams/`** : le rapport de l'équipe 5 en 10 parties, le guide
  des 3 démonstrations et le plan des 10 diapositives.

**Contrôles**

- **Les chiffres du README** correspondent aux scores officiels de l'équipe 4. Par exemple, le
  modèle HGB a une erreur moyenne de 22,25 vélos par heure.
- **L'adaptation de Chronos-2 a été relue** dans le code. Le modèle n'est pas réentraîné : on
  mélange sa prévision avec la moyenne locale de la même heure, par exemple 85 % de Chronos-2
  et 15 % de moyenne locale avec 7 jours d'historique.
- **Les démonstrations ont été choisies après calcul** sur 291 cas, puis rejouées dans
  l'application. Elles utilisent uniquement des dates de juin à août, hors du test final.

**Résultats des 3 démonstrations** (erreur moyenne en vélos par heure)

1. **Site connu**, boulevard de Magenta, 31/08/2026 : 45,5 avec le modèle HGB, contre 47,2 et
   67,3 avec les deux méthodes simples.
2. **Nouveau site**, boulevard Kellermann, 12/08/2026 : 16,3 sans adaptation et 14,4 avec,
   pour 1 jour d'historique. Avec 7 jours : 6,8 et 6,5. **L'historique compte plus que
   l'adaptation.**
3. **Cas difficiles** :
   - Porte de Bagnolet, 20/06/2026 : le modèle HGB refuse la date et une méthode simple prend
     le relais ;
   - quai de la Tournelle, 12/08/2026 : seulement 12 heures mesurées sur 24.

**Analyse critique**

- **Correction** : la documentation disait que les poids de l'adaptation avaient été
  « appris ». Ils ont été **choisis**, en essayant les valeurs de 0 à 100 % par pas de 5 %.
  Comme ils ont été choisis sur les cas qui servent ensuite à les évaluer, le gain annoncé est
  probablement trop optimiste.
- **Problème trouvé** : le modèle HGB prévoit « 39 quai François Mauriac » alors que ce
  compteur ne mesure plus rien depuis 57 jours, et il n'affiche aucun avertissement. À
  signaler à l'équipe 2.
- **Erreur de ma part, corrigée** : un premier calcul faux venait d'un mauvais nom de jeu de
  données.

**Suite** :
- mettre la documentation à jour après les 78 changements arrivés sur `dev` ;
- ajouter les captures d'écran au rapport ;
- transformer le plan en diapositives.

---

## Travail en équipe

Chacun avait ses missions, mais nous avons travaillé ensemble sur l'ensemble du projet
ParisPulse : intégration, vérifications, résolution des problèmes et finalisation. Nous nous
sommes entraidés tout au long du projet, et les différentes missions ont été menées dans un
esprit de collaboration au sein de l'équipe 5.
