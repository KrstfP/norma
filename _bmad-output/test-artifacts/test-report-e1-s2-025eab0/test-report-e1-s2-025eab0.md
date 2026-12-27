# Rapport de test : story 2, commit 025eab0

**Auteur :** Tess, 2026-12-27. **Statut :** `Proposed`. L'avis qualité revient à Murat, l'acceptation au sponsor.

## Conclusion

- **Prouvé :** tous les critères de la story, E01-REQ-11 à 17, sur la source simulée. Les 54 tests d'acceptation des stories 1 et 2 réussissent, ainsi que 25 contrôles supplémentaires dans un navigateur relié au vrai backend.
- **Échoué :** rien. Aucune anomalie ouverte.
- **Non vérifié :** la CI, l'image Docker ARM64 et le contrôle visuel du sponsor sur son Mac. INV-4 n'est donc pas entièrement prouvé.

## Exécution

| Élément | Valeur |
|---|---|
| Commit | `025eab0`, branche `feat/story-2`. Aucun changement non commité dans le code ou les tests |
| Date | 2026-12-27, de 12:21 à 12:26 UTC |
| Environnement | Conteneur de développement, Linux 6.10.14 ARM64, 8 cœurs, Python 3.14.11, Chromium de Playwright sans fenêtre |
| Source | Simulateur de SDR Lab ; source de test scriptée pour le seuil de 1 %. Aucune SDR |
| Horloge | Surveillée pendant les 54 tests d'acceptation : [aucun saut de plus de 20 ms](raw/clock.txt) |

Depuis la racine du dépôt, avec `R` le chemin absolu du dossier `raw` de ce rapport :

```bash
(cd backend && uv run --locked pytest tests/acceptance -v)
(cd frontend && npm run build && npx playwright test --retries=0 --reporter=list)
(cd backend && uv run --locked pytest --ignore=tests/acceptance --cov=sdrlab.core --cov-fail-under=80)
(cd backend && uv run --locked ruff check && uv run --locked ruff format --check && uv run --locked lint-imports)
(cd frontend && npm test && npm run lint && npm run typecheck)
(cd backend && PYTHONPATH=tests/acceptance uv run --locked python $R/measure.py)
node $R/measure-browser.mjs
```

Sorties brutes : [API](raw/api.txt), [navigateur](raw/browser.txt), [mesures par le réseau](raw/measure.txt) et [leur script](raw/measure.py), [mesures dans le navigateur](raw/measure-browser.txt) et [leur script](raw/measure-browser.mjs), unitaires [backend](raw/unit-backend.txt) et [frontend](raw/unit-frontend.txt), contrôles [backend](raw/checks-backend.txt) et [frontend](raw/checks-frontend.txt), captures à [72 dB](raw/screen-72db.png) puis [28 dB](raw/screen-28db.png).

**Pourquoi des mesures en plus :** dans les tests du navigateur, le glissement n'est vérifié qu'avec un faux backend, et la saturation à 80 puis 0 dB au lieu de 72 puis 28 dB. Le script du navigateur rejoue ces cas avec le vrai backend, avec les valeurs de la story.

## Résultats

« Test réussi » signifie que le test ne publie pas de valeur. Les tests cités sans préfixe sont ceux de la story 2 (`1.2-…`). « Mesure » désigne les deux scripts.

| Critère | Tests | Attendu | Mesuré | Statut |
|---|---|---|---|---|
| E01-REQ-11, saisie | API-001, COMP-001, E2E-001, mesure | `100,3` et `100.3` acceptés ; bande centrée en moins de 1 s ; porteuses à un point près | 47 ms dans le navigateur ; écart de 0 Hz ; -60,0 et -40,0 dBFS | réussi |
| E01-REQ-11, saisie illisible | COMP-002 | Fréquence active remise, aucune commande | Test réussi | réussi |
| E01-REQ-12, pendant le geste | COMP-003, courbe et spectrogramme | L'image suit la souris, bords noirs, aucune commande avant le relâchement | Test réussi | réussi |
| E01-REQ-12, relâchement | COMP-003, mesure | Bande centrée en moins de 1 s | 90 ms (spectrogramme), 111 ms (courbe) | réussi |
| E01-REQ-13, historique | COMP-004, E2E-001, mesure | Porteuses à un point près ; 0,3 MHz de noir à droite, soit 256 points | Porteuses en place ; 256 points noirs, les derniers à droite | réussi |
| E01-REQ-13, bande sans porteuse | API-002, COMP-004, mesure | Bruit seul, ancien historique noir | Test réussi à 102 et 200 MHz ; anciennes lignes entièrement noires à 200 MHz | réussi |
| E01-REQ-14, limites | API-003, COMP-005, COMP-010, COMP-011, E2E-001, mesure | `23,999` et `1766,001` refusés avec le message ; `24` et `1766` acceptés, message retiré | Conforme pour les quatre valeurs, et pour un glissement sous 24 MHz. Le message reste après un changement de gain | réussi |
| E01-REQ-15, réglage et affichage | API-004, COMP-006, mesure | 40,0 dB affichés en moins de 1 s | 281 ms dans le navigateur | réussi |
| E01-REQ-15, effet | API-004, mesure | De 28 à 40 dB : porteuses à -28 et -48 dBFS, à 2 dB près ; bruit monté d'autant | -28,0 et -48,0 dBFS ; bruit de -92,5 à -80,5 dBFS, soit 12 dB | réussi |
| E01-REQ-15, gain hors liste | API-005 | Refus, gain inchangé | Test réussi | réussi |
| E01-REQ-16, 17, 64 dB | API-006, mesure | Ni alerte, ni signal à 99,100 MHz | Pas d'alerte ; -52,0 dBFS au plus autour de 99,100 MHz, pour un bruit médian de -56,5 | réussi |
| E01-REQ-16, faux signal à 72 dB | API-007, mesure | Au-dessus de -40 dBFS à 99,100 MHz | -22,0 dBFS ; visible sur la capture | réussi |
| E01-REQ-17, délais | API-007, COMP-007, E2E-001, mesure | Alerte affichée à 72 dB, retirée à 28 dB, en moins de 2 s chacune ; faux signal disparu des nouvelles lignes | 285 ms, puis 179 ms ; -88,0 dBFS au plus après le retour | réussi |
| E01-REQ-17, AD-5, seuil de 1 % | API-008, mesure | Pas d'alerte à 0,5 % ; alerte à 2 % | Aussi vérifié plus près du seuil : non à 0,9 %, oui à 1,1 % | réussi |
| E01-REQ-08 | API-009 | `Host` puis `Origin` inconnu : deux refus, aucun réglage changé | Test réussi | réussi |
| E01-REQ-05, 06 | COMP-008, COMP-009 | Fréquence, gain et glissement sans effet pendant la connexion et la coupure | Test réussi | réussi |
| AD-3 | API-011, COMP-006 | Limites et gains lus dans l'état de la source | Test réussi, avec des pas inégaux | réussi |
| AD-6, deux pages | E2E-002 | La seconde page suit la bande et le gain | Test réussi | réussi |
| Journal | API-010, E2E-003, mesure | Ni `display_interrupted`, ni `samples_lost` ; affichage continu pendant un geste | Aucune entrée de ce type | réussi |
| Story 1, non-régression | 29 tests d'API et 25 du navigateur, dont 26 de la story 1 | Tous réussis | 54 sur 54 | réussi |
| INV-4, tests sans SDR | Tous | Réussite en CI, sans SDR ni pilote | Réussite dans le conteneur seulement | non exécuté (la CI demande une pull request ou un lancement manuel) |
| INV-4, image ARM64 | 1.1-E2E-004, 1.1-E2E-005 | Image construite et démarrée | – | bloqué (pas d'accès à Docker) |
| Contrôle du sponsor | « Verify » de la story | Étapes sur le Mac | – | non exécuté (manuel) |

Tests unitaires : 47 sur 47 pour le backend, 25 sur 25 pour le frontend. Couverture de `core` : 99,31 %. Ruff, oxlint, types et `lint-imports` sans erreur.

## Anomalies

Aucune.

**Observation, hors critère :** l'alerte de saturation pousse l'image vers le bas d'environ 20 pixels à l'écran quand elle apparaît, puis l'image remonte. Comparer les deux captures. À Sally ou au sponsor de dire si cela gêne.

## Limites

- Le simulateur ne prouve rien sur la vraie SDR : temps de changement de bande, saturation réelle et seuil de 1 % restent à vérifier en E02. La charge du Pi 3 relève du ticket 5.
- Les délais sont mesurés sur une seule machine, sans réseau Wi-Fi, et sur un seul passage.
- Chaque suite n'a tourné qu'une fois. Les deux scripts de mesure ont tourné en même temps, ce qui ne peut qu'allonger les délais mesurés.
- Les tests d'acceptation, le contrat et le code viennent de la même conversation. Cette validation a été faite dans une session séparée, qui n'a pas écrit le code ; les mesures ajoutées partent de la story.
- Je n'ai pas soumis de versions défectueuses du code aux tests. Le résultat d'Amelia en mentionne dix, pour le backend seulement.
- Les corrections faites après la revue de code n'ont pas eu de seconde revue.
- L'auteur du code et la testeuse sont des modèles d'IA qui peuvent partager des angles morts. Le contrôle du sponsor est la seule vérification humaine.

## Proposition pour Murat

Faire entrer dans la suite permanente deux cas couverts seulement par le script de mesure : le glissement avec le vrai backend, et le passage de 72 à 28 dB dans le navigateur.
