# Rapport de test : story 8.4, commit 94e05ff

**Auteur :** Tess, 2027-01-01. **Statut :** `Proposed`. L'avis qualité revient à Murat, l'acceptation au sponsor.

## Conclusion

- **Échec :** un test de la story 8.3, `8.3-E2E-002`, ne passe plus en campagne complète. Il passait avant la story 8.4. C'est l'anomalie `e8-s4-94e05ff-A1`.
- **Ce qui se passe :** quand Chromium tourne sur le Pi avec le backend, l'onglet Radio peut faire perdre 21 % des échantillons. Le son est alors presque coupé et le texte RDS n'arrive pas.
- **Réussi :** les exigences propres à la story, E08-REQ-35 à 43, sur station simulée.
- **Non vérifié :** l'effet de `A1` avec le navigateur sur un autre ordinateur, la vraie clé, l'aspect et la CI.
- **Décision :** le 2027-01-01, le sponsor a classé `A1` sans correction. Il ouvre SDR Lab depuis son Mac, pas sur le Pi.

## Exécution

| Élément | Valeur |
|---|---|
| Commit | `94e05ff`, plus des changements de tests non commités, décrits plus bas |
| Date | 2026-12-31, de 21:17 à 21:59 UTC, puis 2027-01-01, de 06:43 à 06:56 UTC |
| Machine | Raspberry Pi 5, Linux 6.18.65 ARM64. 62,0 °C au plus aux relevés, sans ralentissement thermique ([31 décembre](raw/machine.txt), [1er janvier](raw/machine-3.txt)) |
| Navigateur | Chromium sans fenêtre de Playwright, image Docker `sdrlab-browser-tests`, sur le Pi lui-même |
| Sources | Station de test, pilote simulé et simulateur |
| Charge parallèle | L'application en service (`sdrlab`) tournait pendant les tests |
| CI | Non exécutée : la branche n'est pas poussée |

**Changements de tests non commités**

| Fichier | Changement |
|---|---|
| `radio-click.e2e.ts` | Marqueurs `skip` et leurs commentaires retirés, rien d'autre |
| `test_journal.py` (1.1-API-017) | L'heure de référence est tronquée à la milliseconde, comme celle du journal |
| `serve_with_test_dongle.py` (2.2-API-001) | Chaque ligne du faux pilote est écrite en une fois |

Aucune valeur attendue ni tolérance n'a changé. Les deux tests corrigés ont réussi 10 fois sur 10 ([relances](raw/unstable-tests-after.txt), [défauts mesurés](raw/unstable-tests-defects.txt)).

Depuis la racine du dépôt :

```bash
(cd backend && uv run ruff check && uv run ruff format --check && uv run lint-imports)
(cd backend && uv run pytest --ignore=tests/acceptance -q --cov=sdrlab.core --cov-fail-under=80)
(cd frontend && npm run lint && npm run build && npm test)
(cd backend && uv run --no-sync pytest -v --durations=5 tests/acceptance)
docker run --rm --init --ipc=host -u 1000:1000 -e HOME=/tmp -v $PWD:$PWD \
  -v $HOME/.local/share/uv:$HOME/.local/share/uv:ro -w $PWD/frontend \
  sdrlab-browser-tests npx playwright test --reporter=list --output=/tmp/out
```

Les commandes du 31 décembre sont reprises du rapport de la story 8.3 : leurs sorties brutes ne les contiennent pas.

## Résultats

Les tests sont précédés de `8.4-`, sauf mention contraire. « Test réussi » signifie que le test ne publie pas de valeur.

| Critère | Tests | Attendu | Mesuré | Statut |
|---|---|---|---|---|
| E08-REQ-35 | COMP-001 | Bande reçue en Viridis | Test réussi | réussi |
| E08-REQ-36 | COMP-002, E2E-001 | Repère centré sur la station | Test réussi | réussi |
| E08-REQ-37 | COMP-003, COMP-009, E2E-001 | Clic à 100,57 MHz : station 100,6 MHz | Test réussi | réussi |
| E08-REQ-37, sous 87,5 MHz | E2E-002 | Station gardée, message affiché | Test réussi | réussi |
| E08-REQ-38 | COMP-004, COMP-009, E2E-001 | 87,5, puis 108,0 MHz | Test réussi | réussi |
| E08-REQ-39, 40 | COMP-005, E2E-001 | L'aiguille suit la station, la zone claire suit la bande | Test réussi | réussi |
| E08-REQ-41 | COMP-006 | Fréquence sous le curseur | Test réussi | réussi |
| E08-REQ-42 | COMP-007 | Signaux à leur fréquence, partie inconnue noire | Test réussi | réussi |
| E08-REQ-43 | COMP-008, COMP-009 | Bande inchangée | Test réussi | réussi |
| Contrat : sans liaison ou sans SDR | COMP-010 (deux cas) | Ni clic ni lecture | Test réussi | réussi |
| UX : 1280 × 720 | COMP-011 | Pas de défilement, axe en MHz | Test réussi | réussi |
| Onglet Spectre | COMP-012 | Un simple clic n'a aucun effet | Test réussi | réussi |
| **E08-REQ-30 (story 8.3)** | **8.3-E2E-002** | **Texte de 64 caractères affiché en moins de 20 s** | **Aucun texte après 20 s** | **échoué (`A1`)** |
| INV-4 | Toutes les suites, sans SDR ni pilote | Réussies en CI | Un échec sur le Pi | non exécuté (branche non poussée) |
| Verify | Vraie clé, vraies stations | Le repère et le son suivent le clic | Aucun relevé | non exécuté (essai du sponsor) |

| Suite | Résultat |
|---|---|
| Contrôles et tests unitaires | 134 sur 134 ([backend](raw/checks-backend.txt)), 60 sur 60 ([frontend](raw/checks-frontend.txt)) ; contrôles sans erreur |
| API | [126 sur 126](raw/api.txt) |
| Navigateur, story 8.4 seule | [15 sur 15](raw/browser-story.txt) |
| Navigateur, campagne 1 | [96 sur 97](raw/browser-all.txt), échec de 8.3-E2E-002 |
| Navigateur, campagne 2 | [Interrompue après 40 réussites](raw/browser-all-2.txt), avant 8.3-E2E-002 |
| Navigateur, campagne 3 | [96 sur 97](raw/browser-all-3.txt), même échec |

## Anomalies

### e8-s4-94e05ff-A1 : l'onglet Radio surcharge le Pi quand le navigateur y tourne

- **Critères :** E08-REQ-30 (texte RDS) et écoute continue de la story 8.2.
- **Attendu :** le texte s'affiche, et aucun échantillon n'est perdu, comme avant la story.
- **Reproduire :** environ 30 s. Lancer la commande Playwright ci-dessus avec `radio-rds -g '8.3-E2E-00[12]'`. Le premier test doit précéder le second : seul, `8.3-E2E-002` réussit.

| Essai de 8.3-E2E-002 | Avant la story (`005461f`) | Avec la story (`94e05ff`) |
|---|---|---|
| Seul | [10 réussites sur 10](raw/compare-8.3-E2E-002.txt) | 10 réussites sur 10 |
| Après 8.3-E2E-001 | [3 réussites sur 3](raw/a1-sequence.txt) | 4 échecs sur 4 |
| En campagne complète | 1 réussite sur 1, à la story 8.3 | 2 échecs sur 2 |

Mesures pendant ce test, une exécution de chaque côté :

| Mesure | [Avant](raw/a1-load-before.txt) | [Avec](raw/a1-load-after.txt) |
|---|---|---|
| Échantillons perdus | 0 | 11 280 000 en 22 s, soit 21 % |
| Étape de la perte | Aucune | `queue` : le calcul du backend ne suit plus |
| Paquets de son reçus en 2 s | 39 à 43 | 31 au mieux, puis 4 à 14 |
| Lignes de spectre reçues en 2 s | 40 | 30 à 39 |

- **Établi :** le backend est identique des deux côtés. Seul le frontend diffère, donc la page provoque la surcharge. Les processus de Chromium occupent nettement plus le processeur avec la story.
- **Hypothèse, non prouvée :** le dessin du petit spectrogramme, fait sans carte graphique, prend le temps de calcul dont le backend a besoin. Chaque bloc perdu fait aussi redémarrer le récepteur FM (`play_radio.py`, `_receiver_for`), ce qui peut entretenir la panne.
- **Non expliqué :** pourquoi il faut un premier test dans le même navigateur.
- **Gravité proposée :** faible. Le sponsor ouvre la page depuis son Mac : le dessin ne charge pas le Pi. Il n'a pas réussi à reproduire l'anomalie. Le journal de son application, démarrée le 2027-01-01 à 06:38 UTC et relu à 07:02, ne montre des pertes `queue` qu'entre 06:52:03 et 06:52:38, pendant ces essais.
- **Décision du sponsor, 2027-01-01 :** classée sans correction.
- **Conséquence :** `8.3-E2E-002` peut rester rouge dans la campagne complète sur le Pi. Le résultat en CI n'est pas connu.

Les mesures viennent d'une sonde ajoutée aux tests dans une copie temporaire ([différences](raw/a1-probe.diff)). Le test échoue aussi sans elle.

## Limites

- **Charge :** un second processus Python, sans doute l'application en service, occupait 36 à 100 % d'un cœur pendant les mesures. Sans elle, `A1` pourrait ne pas apparaître. Elle tournait aussi pendant les essais d'avant la story, qui réussissent.
- **Station simulée :** elle ne prouve rien sur la vraie clé.
- **Aspect :** couleurs, graduations et consigne restent à contrôler par le sponsor.
- **Indépendance :** cette conversation n'a pas écrit le code produit. L'auteur du code et la testeuse sont des modèles d'IA qui peuvent partager des angles morts.

## Suite proposée

| Qui | Quoi |
|---|---|
| Sponsor | Confirmer l'essai depuis son Mac, avec la vraie clé : clics et aspect |
| Tess | Lire le résultat de `8.3-E2E-002` en CI, une fois la branche poussée |
