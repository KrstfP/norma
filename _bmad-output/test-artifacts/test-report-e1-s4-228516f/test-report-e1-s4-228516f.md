# Rapport de test : story 4, commit 228516f

**Auteur :** Tess, 2026-12-27. **Statut :** `Proposed`. L'avis qualité revient à Murat, l'acceptation au sponsor.

## Conclusion

- **Prouvé :** tous les critères de la story, E01-REQ-22 à 25, sur la source simulée. Les 18 tests de la story 4 réussissent.
- **Échoué :** un test de la story 2, `1.2-E2E-003`, une fois. L'affichage s'est arrêté 626 ms pendant que le gain bougeait, pour une limite de 500 ms. L'échec ne s'est pas reproduit et sa cause est inconnue : anomalie `e1-s4-228516f-A1`, ouverte.
- **Non vérifié :** la CI, l'image Docker ARM64 et le contrôle visuel du sponsor sur son Mac. INV-4 n'est donc pas entièrement prouvé.

La stratégie de test demande une réussite complète, sans nouvelle tentative qui masque un échec. Cette condition n'est pas remplie tant que l'anomalie A1 n'est pas tranchée.

## Exécution

| Élément | Valeur |
|---|---|
| Commit | `228516f`, branche `feat/story-4-reading-and-palettes`. Aucun changement non commité dans le code ou les tests |
| Date | 2026-12-27, de 18:49 à 18:56 UTC |
| Environnement | Conteneur de développement, Linux 6.10.14 ARM64, 8 cœurs, Python 3.14.11, Chromium de Playwright sans fenêtre, 1 280 × 720 |
| Source | Simulateur de SDR Lab ; lignes choisies par un faux backend pour les tests `COMP`. Aucune SDR |

Depuis la racine du dépôt, avec `R` le chemin absolu du dossier `raw` de ce rapport :

```bash
(cd backend && uv run --locked pytest tests/acceptance -v)
(cd frontend && npm run build && npx playwright test --retries=0 --reporter=list)
(cd backend && uv run --locked pytest --ignore=tests/acceptance --cov=sdrlab.core --cov-fail-under=80)
(cd backend && uv run --locked ruff check && uv run --locked ruff format --check && uv run --locked lint-imports)
(cd frontend && npm test && npm run lint && npm run typecheck)
node $R/measure-browser.mjs $PWD $R
```

Sorties brutes : [API](raw/api.txt), [navigateur](raw/browser.txt), [mesures](raw/measure-browser.txt) et [leur script](raw/measure-browser.mjs), unitaires [backend](raw/unit-backend.txt) et [frontend](raw/unit-frontend.txt), contrôles [backend](raw/checks-backend.txt) et [frontend](raw/checks-frontend.txt), [capture en Viridis](raw/screen-viridis.png). Les fichiers de l'anomalie sont cités plus bas.

## Résultats

« Test réussi » signifie que le test ne publie pas de valeur. Les tests cités sans préfixe sont ceux de la story 4 (`1.4-…`). « Mesure » désigne le script, sur le vrai backend.

| Critère | Tests | Attendu | Mesuré | Statut |
|---|---|---|---|---|
| E01-REQ-22, porteuses | E2E-001, mesure | 100,600 et 99,700 MHz à 0,002 MHz près ; -40 et -60 dBFS à 2 dB près, sur les deux zones | 100,601 et 99,701 MHz ; -40 et -60 dBFS, sur les deux zones | réussi |
| E01-REQ-22, ligne | E2E-001 | Ligne sur les deux zones | Test réussi ; un pixel de large | réussi |
| E01-REQ-22, souris immobile | E2E-002, mesure | De 28 à 40 dB : -28 dBFS à 2 dB près | -28 dBFS | réussi |
| E01-REQ-22, ancienne ligne | COMP-001, mesure | Niveau actuel, pas celui de la ligne survolée | -28 dBFS en bas du spectrogramme | réussi |
| E01-REQ-22, pic | COMP-002 | Niveau le plus haut des points du pixel | Test réussi, pour huit positions du pic | réussi |
| E01-REQ-22, bords | COMP-003, mesure | Texte entier ; 98,800 et 101,200 MHz à 0,002 MHz près | 98,801 et 101,199 MHz ; texte entier | réussi |
| E01-REQ-22, niveau inconnu | COMP-004 | « – dBFS » après le relâchement, avant la nouvelle bande ; bande changée au relâchement | Test réussi | réussi |
| E01-REQ-22, sortie et liaison | COMP-005 à COMP-007, mesure | Ni ligne ni texte | Texte masqué à l'arrêt du backend, revenu ensuite sans bouger la souris | réussi |
| E01-REQ-23 | COMP-008 | Inferno sans choix ou avec une valeur inconnue ; quatre choix | Test réussi | réussi |
| E01-REQ-24, couleurs | COMP-009, tests unitaires des palettes | Couleurs attendues sur la première et la dernière ligne, légende assortie, inconnu noir | Test réussi, quatre palettes, 600 lignes sur deux bandes | réussi |
| E01-REQ-24, délai | COMP-009, mesure | Tout l'historique en moins de 1 s | 6 à 8 ms pour 600 lignes | réussi |
| E01-REQ-24, niveaux | COMP-009, E2E-003, mesure | Échelle, fréquence et niveau inchangés | 100,601 MHz et -40 dBFS avec les quatre palettes | réussi |
| E01-REQ-25 | COMP-010, mesure | Viridis après rechargement | Viridis | réussi |
| E01-REQ-05, 06 | COMP-011, COMP-012, mesure | Palette désactivée pendant la connexion et la coupure | Désactivée | réussi |
| Journal | E2E-004, mesure | Aucun `display_interrupted` | Aucun avant l'arrêt volontaire du backend | réussi |
| Stories 1 et 2, API | 29 tests | Tous réussis | 29 sur 29 | réussi |
| Stories 1 et 2, navigateur | 25 tests | Tous réussis | 24 sur 25 ; `1.2-E2E-003` : 626 ms pour moins de 500 ms | échoué (A1) |
| INV-4, tests sans SDR | Tous | Réussite en CI, sans SDR ni pilote | Exécution dans le conteneur seulement | non exécuté (la CI demande une pull request ou un lancement manuel) |
| INV-4, image ARM64 | 1.1-E2E-004, 1.1-E2E-005 | Image construite et démarrée | – | bloqué (pas d'accès à Docker) |
| Contrôle du sponsor | « Verify » de la story | Étapes sur le Mac | – | non exécuté (manuel) |

Tests unitaires : 47 sur 47 pour le backend, 42 sur 42 pour le frontend. Couverture de `core` : 99,31 %. Ruff, oxlint, types et `lint-imports` sans erreur.

## Anomalies

### e1-s4-228516f-A1 : un arrêt de l'affichage de 626 ms pendant un geste sur le gain

- **Critère :** test `1.2-E2E-003`, limites de la story 2. Pendant 3 s de mouvement du curseur de gain, jamais plus de 500 ms entre deux lignes reçues.
- **Attendu et observé :** moins de 500 ms ; 626 ms, une fois ([sortie](raw/browser.txt)).
- **Pour reproduire :** `cd frontend && npx playwright test receiver -g E2E-003`. Je n'y suis pas arrivée :

| Essai | Résultat |
|---|---|
| Même test, 8 fois de suite (sortie non conservée) | 8 réussis sur 8 |
| Interface d'avant la story 4 (`8675008`) et interface actuelle, en même temps, 60 s de geste ([script](raw/measure-gaps.mjs), [sortie](raw/measure-gaps.txt)) | 105 ms au plus pour chacune ; aucune pause de la machine |
| Les 43 tests du navigateur, en trois parties simultanées ([1](raw/browser-rerun-1.txt), [2](raw/browser-rerun-2.txt), [3](raw/browser-rerun-3.txt)) | 43 réussis sur 43 |

- **Ce que cela montre :** aucun signe que la story 4 ralentit l'affichage, et le backend n'a pas changé depuis la story 2. Une pause passagère de la machine est possible, mais rien ne le prouve : aucun détecteur ne tournait pendant l'échec. La relance chargée montre de [courtes pauses](raw/browser-rerun-pauses.txt), toutes bien plus brèves que 626 ms.
- **Gravité proposée :** faible. Un arrêt bref, une seule fois, sans perte de réglage.
- **Suite proposée :** surveiller ce test en CI. S'il échoue encore, Amelia cherche la cause.

## Limites

- Le simulateur ne prouve rien sur la vraie SDR ni sur le Raspberry Pi.
- Les délais sont mesurés sur une seule machine, sans écran ni réseau Wi-Fi.
- Un pixel à côté de la porteuse, le niveau lu est déjà 4 dB plus bas. Le ticket ne fixe que la valeur sur la porteuse.
- Les tests de la story 4 ont été écrits après le code, dans cette même conversation, qui n'a pas écrit le code. Douze défauts introduits un par un ont tous été détectés ([résumé](../automate/automation-summary-story-sdr-lab--e1-s4.md)) ; le test du journal n'a pas été soumis à cet essai.
- La stratégie de test de Murat n'a pas de section pour la story 4.
- L'auteur du code et la testeuse sont des modèles d'IA qui peuvent partager des angles morts. Le contrôle du sponsor est la seule vérification humaine.
