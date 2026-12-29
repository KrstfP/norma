# Rapport de test : story 2.1, commit 813a3d7

**Auteur :** Tess, 2026-12-29. **Statut :** `Proposed`. L'avis qualité revient à Murat, l'acceptation au sponsor.

## Conclusion

- **Prouvé, sur un pilote simulé :** réception, réglages, compte des pertes, refus et saturation (E02-REQ-01 à 06 et 09 à 15). Tous les tests réussissent, anciens et nouveaux. Aucune anomalie.
- **Non démontré :** l'essai d'une heure (E02-REQ-07), critère d'arrêt technique du projet. Le sponsor a accepté environ 20 minutes à la place, sans relevé du processeur, de la mémoire ni du journal. OKR-3 et OKR-4 restent donc sans preuve.
- **Non vérifié ici :** la vraie SDR, le carnet du sponsor (E02-REQ-16 et 17), la CI et l'image Docker.

## Exécution

| Élément | Valeur |
|---|---|
| Commit | `813a3d7`, branche `feat/story-2.1-live-fm-band`. Code produit sans changement ; **tests de la story non commités** |
| Date | 2026-12-29, vers 09:20 à 09:30 UTC |
| Environnement | Conteneur de développement, Linux 6.10.14 ARM64, Python 3.14, Chromium de Playwright sans fenêtre, 1 280 × 720 |
| Source | Pilote simulé, `cu8` à 2,4 Méch/s, une porteuse à -50 dBFS au gain de 0 dB ; source de test ou simulateur pour les autres. Ni SDR, ni `librtlsdr` |

Depuis la racine du dépôt, avec `R` le chemin absolu du dossier `raw` de ce rapport :

```bash
(cd backend && uv run --locked pytest tests/acceptance --ignore=tests/acceptance/test_sdr.py -v)
(cd backend && uv run --locked pytest tests/acceptance/test_sdr.py -v)
(cd backend && uv run --locked python $R/measure.py)
(cd backend && uv run --locked pytest --ignore=tests/acceptance --cov=sdrlab.core --cov-fail-under=80)
(cd backend && uv run --locked ruff check && uv run --locked ruff format --check && uv run --locked lint-imports)
(cd frontend && npm test && npm run lint && npm run typecheck && npm run build)
(cd frontend && npx playwright test --retries=0 --reporter=list)
backend/.venv/bin/python $R/defects.py
```

Les trois premières commandes ont tourné en même temps, les tests du navigateur seuls.

Sorties brutes : [API de la story](raw/api-sdr.txt), [API de l'epic 1](raw/api-e1.txt), [navigateur](raw/browser.txt), [mesures](raw/measure.txt), contrôles [backend](raw/checks-backend.txt) et [frontend](raw/checks-frontend.txt), [défauts introduits](raw/defects.txt).

## Résultats

« Test réussi » signifie que le test ne publie pas de valeur. Les tests sont ceux de la story (`2.1-…`).

| Critère | Tests | Attendu | Mesuré | Statut |
|---|---|---|---|---|
| E02-REQ-01, 03 | API-001, E2E-001 | 98,8 à 101,2 MHz, courbe et spectrogramme animés, « SDR détectée » | Test réussi | réussi |
| E02-REQ-02, porteuse | API-002, mesure | À un point près, soit 1 172 Hz | 172 Hz d'écart au plus, quatre fréquences | réussi |
| E02-REQ-02, station réelle | – | À 0,05 MHz près | Déclaré bon par le sponsor, sans relevé | non exécuté (SDR) |
| E02-REQ-04 | API-001, E2E-001 | 0 dB appliqué et affiché | 0 dB | réussi |
| E02-REQ-05 | E2E-002 | 0, 1 000, 1 500 ; même total après rechargement | Test réussi | réussi |
| E02-REQ-06, pertes | API-003, mesure | Écran et journal à 10 % près | 1 451 151 comptés pour 1 466 368 perdus, soit -1,04 % ; journal identique | réussi |
| E02-REQ-06, retard | API-004 | Aucune perte | 0, pour des retards de 0,35 s, isolés ou pendant 1 s | réussi |
| E02-REQ-07 | – | 1 h, aucune coupure, 1 % de pertes au plus, processeur et mémoire | Environ 20 min rapportées par le sponsor, aucun relevé | non exécuté (SDR ; écart accepté par le sponsor) |
| E02-REQ-08 | API-012 | Essai à 1 Méch/s, seulement en cas d'échec | L'application affiche la bonne fréquence à 1 Méch/s, en simulation | non exécuté (sans objet : aucun échec constaté) |
| E02-REQ-09 | API-005, E2E-003 | SDR réglée au clavier et au glissement ; station en place | Test réussi | réussi |
| E02-REQ-10 | API-006, E2E-004 | Refus juste sous et juste au-dessus des limites, avec les limites de la SDR | Test réussi, à 1 Hz des deux limites | réussi |
| E02-REQ-11, 12 | API-007, API-008, E2E-005 | Valeur voisine de la liste, appliquée puis affichée | Test réussi | réussi |
| E02-REQ-13 | API-009 | Aucune ligne mêlant deux réglages ; aucune perte | Test réussi, six changements avec d'anciens échantillons en attente | réussi |
| E02-REQ-14 | API-010, E2E-006 | Ancien réglage gardé, message tel quel | Test réussi, bande et gain | réussi |
| E02-REQ-15 | API-011 | 0,5 % : pas d'alerte ; 2 % : alerte | Test réussi | réussi |
| E02-REQ-15, station forte | – | Alerte affichée puis retirée | Déclaré bon par le sponsor, sans relevé | non exécuté (SDR) |
| E02-REQ-16, 17 | – | Carnet du sponsor | Déclaré complet par le sponsor | bloqué (carnet absent du dépôt) |
| INV-3 | Relecture de `dongle.py` | Aucune fonction d'émission | Réglage, lecture et arrêt uniquement | réussi |
| INV-4 | Suites de l'epic 1 | Réussies sans SDR ni pilote, en CI | 29 tests d'API et 43 du navigateur réussis dans le conteneur | non exécuté en CI (demande une pull request ou un lancement manuel) |
| Image Docker, accès USB sans root | – | L'image démarre et ouvre la clé | – | bloqué (pas d'accès à Docker ni au Pi) |

Totaux : 45 tests d'API sur 45, dont 16 nouveaux ; 50 tests du navigateur sur 50, dont 7 nouveaux ; tests unitaires 66 sur 66 (backend) et 42 sur 42 (frontend). Couverture de `core` : 99 %. Ruff, oxlint, types, `lint-imports` et build sans erreur.

## Anomalies

Aucune.

## Limites

- Le pilote simulé suit le contrat d'interface. Il ne prouve ni le comportement de `librtlsdr`, ni la charge du Pi 3, ni l'USB.
- **Durée de stabilisation :** le produit écarte 20 ms après un réglage. Le pilote simulé se stabilise en 10 ms, une valeur que j'ai choisie. La durée réelle du tuner reste à vérifier sur la clé : une ligne fausse juste après un réglage en serait le signe.
- Les tests ont été écrits après le code. Cette conversation n'a pas écrit le code produit. Les 22 défauts introduits ont tous été détectés.
- La stratégie de test de Murat ne couvre pas l'epic 2.
- L'auteur du code et la testeuse sont des modèles d'IA qui peuvent partager des angles morts.

## Suite proposée

| Qui | Quoi |
|---|---|
| Sponsor | Décider si les 20 minutes suffisent comme critère d'arrêt, ou lancer l'essai d'une heure avec les relevés |
| Sponsor | Sur le Pi : accès USB sans root, et regarder les lignes juste après un changement de bande |
| Otto | CI et image Docker |
| Murat | Stratégie de test de l'epic 2 |
