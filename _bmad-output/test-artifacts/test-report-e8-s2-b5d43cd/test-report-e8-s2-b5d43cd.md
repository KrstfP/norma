# Rapport de test : story 8.2, commit b5d43cd

**Auteur :** Tess, 2026-12-31. **Statut :** `Proposed`. L'avis qualité revient à Murat, l'acceptation au sponsor.

## Conclusion

- **Prouvé, sur station et pilote simulés :** tous les critères de la story (E08-REQ-05 à 28) ont au moins un test, et tous réussissent, sur le Pi et en CI. Aucune anomalie.
- **Prouvé, sur la vraie clé :** 30 s de radio à 103,9 MHz en stéréo, sans paquet manquant ni échantillon perdu. Le retour au spectre garde la bande.
- **Non exécuté :** le retrait et le retour de la vraie clé pendant l'écoute, demandés par le ticket. Le sponsor a déclaré ce point validé, mais les journaux du Pi n'en gardent aucune trace (voir Limites). C'est le principal risque restant.

## Exécution

| Élément | Valeur |
|---|---|
| Commit | `b5d43cd`, `main` après la fusion de la PR #13. Code et tests identiques à `1546349`. Aucun changement non commité, sauf ce rapport |
| Date | 2026-12-31, de 08:15 à 08:33 UTC |
| Machine | Raspberry Pi 5, Linux 6.18.65 ARM64, Python 3.14.11. De 65 à 84,5 °C, avec ralentissement thermique par moments ([relevés](raw/machine.txt)) |
| Navigateur | Chromium sans fenêtre de Playwright 1.66.1, dans l'image Docker `sdrlab-browser-tests` |
| Sources | Station de test, pilote simulé et simulateur ; puis clé Nooelec NESDR SMArt v5 avec l'application en service (image `sdrlab:radio2`, même code backend) |
| CI | Exécutions 52927612871 (PR, `1546349`) et 52929424282 (`main`, `b5d43cd`) : tous les jobs réussis |

**Activation des tests.** Depuis le commit des tests rouges (`245542b`), seuls les marqueurs `skip` ont été retirés, avec leur commentaire et un retour à la ligne. Aucune valeur attendue ni tolérance n'a changé. Je confirme cette activation.

Depuis la racine du dépôt, avec `R` le chemin absolu du dossier `raw` de ce rapport :

```bash
(cd backend && uv run ruff check && uv run ruff format --check && uv run lint-imports)
(cd backend && uv run pytest --ignore=tests/acceptance -q --cov=sdrlab.core --cov-fail-under=80)
(cd frontend && npm run lint && npm run build && npm test)
# In backend/tests/acceptance: three groups at the same time, then the sound alone
#   test_radio_commands test_radio_failures | test_journal test_origin test_receiver test_spectrum
#   test_sdr test_sdr_recovery test_slow_browser
(cd backend && uv run --no-sync pytest -v --durations=5 tests/acceptance/<files>)
docker run --rm --init --ipc=host -u 1000:1000 -e HOME=/tmp -v $PWD:$PWD \
  -v $HOME/.local/share/uv:$HOME/.local/share/uv:ro -w $PWD/frontend \
  sdrlab-browser-tests npx playwright test --reporter=list --output=/tmp/out
backend/.venv/bin/python $R/measure.py
backend/.venv/bin/python $R/real-sdr.py 103900000 8.7    # changes the settings of the running application
```

Un premier lancement du navigateur hors de l'image a échoué avant tout test : il manque `libatk-1.0.so.0` sur le Pi. Il ne dit rien du produit, et sa sortie a été remplacée par celle du second lancement.

Sorties brutes : API [radio](raw/api-radio.txt), [son](raw/api-sound.txt), [spectre](raw/api-spectrum.txt), [SDR](raw/api-sdr.txt) ; [navigateur](raw/browser.txt) ; mesures [simulées](raw/measure.txt) et [vraie clé](raw/real-sdr.txt) ; contrôles [backend](raw/checks-backend.txt) et [frontend](raw/checks-frontend.txt).

## Résultats

« Test réussi » signifie que le test ne publie pas de valeur. Les tests sont précédés de `8.2-`.

| Critère | Tests | Attendu | Mesuré | Statut |
|---|---|---|---|---|
| E08-REQ-05 | API-001, 002 ; E2E-001 | 100,0 MHz, puis 105,5 MHz ; son reçu | Test réussi | réussi |
| E08-REQ-06 | API-020, 021, 022 ; mesure | Au moins 20 dB de séparation | 29,0 dB à gauche, 26,0 dB à droite | réussi |
| E08-REQ-07 | API-003, 004 ; E2E-002 | L'autre page suit | Test réussi | réussi |
| E08-REQ-08 | API-016, 025, 031 ; E2E-001 ; mesure | Plus aucun paquet de son | Aucun paquet après la commande | réussi |
| E08-REQ-09 | API-025 ; mesure sur la clé | Bande inchangée | 103,6 MHz avant et après | réussi |
| E08-REQ-10 | API-005, 006, 007, 014 ; E2E-003 | Onglet Spectre, message en alerte, pour trois refus | Test réussi, trois refus | réussi |
| E08-REQ-11 | E2E-004 | 105,5 MHz les deux fois | Test réussi | réussi |
| E08-REQ-12 | API-008, 014, 032 ; E2E-005 | Station gardée, message exact | Test réussi | réussi |
| E08-REQ-13 | API-009, 010, 022, 032 | Bande gardée, ou centre 300 kHz sous la station | Test réussi | réussi |
| E08-REQ-14, fréquence | E2E-001, 004 | « 98.5 », puis « 105.5 » | Test réussi | réussi |
| E08-REQ-14, premier chiffre éteint | – | Chiffre éteint à 98,5 MHz | Vu dans le code, pas à l'écran | non exécuté (contrôle visuel du sponsor) |
| E08-REQ-15 | API-023, 024 ; E2E-006 | Témoin allumé, puis éteint | Test réussi | réussi |
| E08-REQ-16 | E2E-007 | 60 au départ ; silence, puis maximum | Test réussi | réussi |
| E08-REQ-17, 18 | E2E-008 | Silence et témoin, puis même volume | Test réussi | réussi |
| E08-REQ-19 | E2E-009 | « ▶ Écouter », puis son au clic | Test réussi, blocage imité | réussi |
| E08-REQ-20 | API-013 ; E2E-010 | Valeur voisine, appliquée puis affichée | Test réussi | réussi |
| E08-REQ-21 | E2E-011 | Source, pertes, saturation | Test réussi | réussi |
| E08-REQ-22 | API-030 ; E2E-012 ; mesure | Silence, cause exacte | Cause après 0,01 s, aucun paquet ensuite | réussi |
| E08-REQ-23 | E2E-013, 014 | Silence, message de liaison perdue | Test réussi | réussi |
| E08-REQ-24, 25 | API-028, 031 ; E2E-012, 013, 014 | Station et gain désactivés, témoins éteints | Test réussi | réussi |
| E08-REQ-26 | API-028, 030 ; E2E-012, 013 ; mesure | Même station, sans clic | Son de retour en 1,12 s au plus après une panne de la clé | réussi |
| E08-REQ-27 | API-026 ; mesure | Son repris, stéréo séparée | 84 ms d'attente au plus, puis au moins 26,1 dB | réussi |
| E08-REQ-28 | API-027 | La page lente perd ses paquets anciens, l'autre rien | Test réussi | réussi |
| INV-2 | API-011, 012 | Refus `wrong_mode`, rien ne change | Test réussi | réussi |
| INV-3 | Revue de code | Aucune fonction d'émission | Aucune ; adaptateur RTL-SDR inchangé par la story | réussi |
| INV-4 | Toutes les suites | Réussies sans SDR, en CI | Réussies | réussi |
| INV-5 | E2E-003, 012, 013 | Erreurs visibles | Test réussi | réussi |
| INV-7 | API-015 | Refus 403 | Test réussi | réussi |
| Vraie station | Mesure sur la clé, 30 s | Son continu | 600 paquets, 0 manquant, 111 ms d'attente au plus, 0 échantillon perdu, stéréo détectée | réussi |
| Écoute de dix minutes sans trou, depuis le Mac | – | Section `Verify` | Déclarée validée par le sponsor | non exécuté par Tess (écoute humaine) |
| E08-REQ-22, 24, 25, 26 avec la vraie clé | – | Section `Verify` | Déclaré validé par le sponsor, sans trace sur le Pi | non exécuté (geste du sponsor) |

Totaux sur le Pi : 104 tests d'API sur 104, dont 41 de la story ; 74 tests du navigateur sur 74, dont 18 ; tests unitaires 111 sur 111 (backend) et 52 sur 52 (frontend). Ruff, `lint-imports`, oxlint, types et build sans erreur.

`1.4-COMP-001`, instable à chaud selon le compte rendu de la story, a réussi dans cette exécution. Cela ne prouve pas qu'il est devenu stable.

## Anomalies

Aucune.

## Limites

- **Débranchement :** le journal du noyau ne montre qu'un seul branchement de la clé, au démarrage du Pi à 07:59 (heure locale). Le journal de l'application, relancée à 07:43 UTC, ne montre aucune absence de la SDR. Le pilote simulé ne prouve pas comment la vraie clé et le conteneur réagissent.
- **Mesure sur la clé :** le script a reçu 10 paquets après la demande de retour au spectre. Ils attendaient déjà dans sa connexion, qu'il n'avait pas lue pendant 1 s. La mesure simulée, qui lit sans pause, n'en reçoit aucun.
- **Navigateurs :** seul Chromium sans fenêtre a été essayé. Chrome sur le Mac (blocage du son) et Firefox (saut de volume possible) restent à voir.
- **Refus affichés trop longtemps :** les défauts 1 et 2 de la revue sont corrigés, mais aucun test permanent ne les couvre.
- **Défauts introduits :** mes tests ont été éprouvés le 2026-12-30 sur un faux produit (36 défauts, tous détectés), pas sur le vrai code.
- **Indépendance :** cette conversation n'a pas écrit le code produit. L'auteur du code et la testeuse sont des modèles d'IA qui peuvent partager des angles morts.

## Suite proposée

| Qui | Quoi |
|---|---|
| Sponsor | Pendant une écoute, débrancher puis rebrancher la clé : la cause s'affiche, puis la station revient seule. Voir le premier chiffre éteint à 98,5 MHz |
| Murat | Décider d'un test permanent : un refus de la radio ou d'une fréquence disparaît après un réglage accepté, au retour de la clé et au changement d'onglet. Risque : un message périmé trompe le sponsor |
| Otto | Le job `acceptance` a duré 13 min 13 s pour une limite de 15 min. La story 8.3 ajoutera des tests |
