# Rapport de test : story 2.2, commit 5b90089

**Auteur :** Tess, 2026-12-29. **Statut :** `Proposed`. L'avis qualité revient à Murat, l'acceptation au sponsor.

## Conclusion

- **Prouvé, sur un pilote simulé :** la cause s'affiche, l'application reste ouverte et le signal revient seul avec les derniers réglages (E02-REQ-18 à 26). Tous les tests réussissent, anciens et nouveaux. Aucune anomalie.
- **Non vérifié :** le retrait et le retour de la vraie clé sur le Pi, avec la nouvelle commande `docker run` du README. C'est le principal risque restant : le ticket prévoit qu'une clé rebranchée puisse rester invisible du conteneur.
- **Non vérifié ici :** la CI et l'image Docker.

## Exécution

| Élément | Valeur |
|---|---|
| Commit | `5b90089`, branche `feat/story-2.2-sdr-recovery`. Code produit sans changement ; **tests de la story non commités** pendant l'exécution |
| Date | 2026-12-29 ; mesures, contrôles et API de 18:28 à 18:37 UTC ; navigateur et défauts introduits plus tôt le même jour, avec les mêmes tests |
| Environnement | Conteneur de développement, Linux 6.10.14 ARM64, Python 3.14, Chromium de Playwright sans fenêtre, 1 280 × 720 |
| Source | Pilote simulé, `cu8` à 2,4 Méch/s, une porteuse à -50 dBFS au gain de 0 dB ; source de test ou simulateur pour les autres stories. Ni SDR, ni `librtlsdr` |

Depuis la racine du dépôt, avec `R` le chemin absolu du dossier `raw` de ce rapport :

```bash
backend/.venv/bin/python $R/measure.py
(cd backend && uv run --locked pytest tests/acceptance -v)
(cd backend && uv run --locked pytest --ignore=tests/acceptance -q --cov=sdrlab.core --cov-fail-under=80)
(cd backend && uv run --locked ruff check && uv run --locked ruff format --check && uv run --locked lint-imports)
(cd frontend && npm test && npm run lint && npm run typecheck && npm run build)
(cd frontend && npx playwright test --reporter=list)
(cd frontend && npx playwright test sdr-recovery --repeat-each=3 --reporter=list)
backend/.venv/bin/python $R/defects.py
```

Sorties brutes : [API](raw/api.txt), [navigateur](raw/browser.txt), [navigateur, 3 répétitions](raw/browser-repeat.txt), [mesures](raw/measure.txt), contrôles [backend](raw/checks-backend.txt) et [frontend](raw/checks-frontend.txt), [défauts introduits](raw/defects.txt).

## Résultats

« Test réussi » signifie que le test ne publie pas de valeur. Les tests sont ceux de la story (`2.2-…`). Les délais sont mesurés cinq fois par cas, côté API.

| Critère | Tests | Attendu | Mesuré | Statut |
|---|---|---|---|---|
| E02-REQ-18 | API-001, E2E-001 | « SDR not found », puis le conseil, à la place du graphique | Test réussi | réussi |
| E02-REQ-19, message | API-001, E2E-002 | Message exact, sans « SDR not found » | Test réussi, avec guillemets, chevrons et accent | réussi |
| E02-REQ-19, clé muette | API-002, E2E-005 | État en erreur, application ouverte | « the RTL-SDR sent nothing for 3 s » ; même processus | réussi |
| E02-REQ-20, lecture en échec | API-003, E2E-003, E2E-004, mesure | Moins de 5 s | 0,01 s au plus | réussi |
| E02-REQ-20, clé qui se tait | API-003, E2E-005, mesure | Moins de 5 s | 3,02 s au plus | réussi |
| E02-REQ-21 | API-001, E2E-001 à 004 | Page rechargée, cause affichée, même processus | Test réussi | réussi |
| E02-REQ-22, écran | E2E-001 à 005 | Fréquence, gain, palette et glissement inactifs | Test réussi ; aucune commande envoyée | réussi |
| E02-REQ-22, HTTP | API-001, API-004 | Refus, réglages inchangés | 503 `source_unavailable` | réussi |
| E02-REQ-23, retour | API-005, E2E-002 à 006, mesure | Moins de 10 s, sans geste | 0,84 s au plus après une absence ou une erreur ; 3,91 s au plus après un silence | réussi |
| E02-REQ-23, clé branchée après le démarrage | API-001, E2E-001, mesure | Moins de 10 s, 100 MHz, gain le plus bas | 1,03 s, 100 MHz, 0 dB | réussi |
| E02-REQ-24 | API-005, E2E-006 | Mêmes réglages, appliqués et affichés, deux fois | 101,3 MHz avec 19,7 dB (API) et 2,7 dB (écran) | réussi |
| E02-REQ-25 | API-006, API-007 | Un événement par changement, cause et heure UTC, sans répétition | Deux événements pour 30 s, malgré au moins 10 essais | réussi |
| Coupure au journal | API-008 | Un `display_interrupted`, puis un `display_resumed` | Test réussi, absence et erreur | réussi |
| E02-REQ-26 | E2E-006 | Aucune ligne d'avant l'absence | Test réussi, deux fois de suite | réussi |
| Pertes | API-009 | Total toujours à 1 000 | 1 000, à l'écran comme au journal | réussi |
| Liaison perdue pendant une absence | E2E-007 | Le message de liaison passe avant la cause | Test réussi | réussi |
| INV-4 | Toutes les suites | Réussies sans SDR ni pilote, en CI | Réussies dans le conteneur | non exécuté en CI (demande une pull request ou un lancement manuel) |
| INV-5 | E2E-001 à 005 | Cause lisible sans ouvrir le journal | Test réussi | réussi |
| E02-REQ-18, 20, 23, 24, 26 sur le Pi | – | Section `Verify` du ticket | – | non exécuté (SDR, sponsor) |
| Image Docker, clé rebranchée vue du conteneur | – | Clé retrouvée, sur le même port et sur un autre | – | bloqué (pas d'accès à Docker ni au Pi) |

Totaux : 63 tests d'API sur 63, dont 18 nouveaux ; 57 tests du navigateur sur 57, dont 7 nouveaux, et 21 sur 21 en les répétant 3 fois ; tests unitaires 83 sur 83 (backend) et 42 sur 42 (frontend). Ruff, oxlint, types, `lint-imports` et build sans erreur.

## Anomalies

Aucune.

## Limites

- Le pilote simulé suit le contrat d'interface. Il ne prouve pas comment `librtlsdr` réagit à un vrai retrait : la lecture peut échouer, se taire, ou ne jamais rendre la main. Dans ce dernier cas, le résultat de la story prévoit que la clé ne revient pas avant un redémarrage de l'application.
- Les 1 000 échantillons perdus sont déclarés à la sortie de la source, car l'horloge ne peut pas en compter exactement 1 000.
- Les délais viennent du conteneur de développement, plus rapide que le Pi 3, et s'arrêtent à la réception par un client, pas au dessin à l'écran.
- Les tests ont été écrits après le code. Cette conversation n'a pas écrit le code produit. Sur 26 défauts introduits, 25 sont détectés ; le dernier est sans effet visible, car deux autres protections bloquent encore le glissement.
- La stratégie de test de Murat ne couvre pas l'epic 2.
- L'auteur du code et la testeuse sont des modèles d'IA qui peuvent partager des angles morts.

## Suite proposée

| Qui | Quoi |
|---|---|
| Sponsor | Sur le Pi : recréer le conteneur avec la commande du README, puis suivre la section `Verify` du ticket, sur le même port USB et sur un autre |
| Otto | CI et image Docker ; le job `acceptance` demande environ 10 min de tests, plus l'installation, pour une limite de 15 min |
| Murat | Stratégie de test de l'epic 2 |
