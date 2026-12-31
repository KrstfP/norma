# Rapport de test : story 8.3, commit 237dd24

**Auteur :** Tess, 2026-12-31. **Statut :** `Proposed`. L'avis qualité revient à Murat, l'acceptation au sponsor.

## Conclusion

- **Prouvé, sur station simulée :** E08-REQ-29 à 32 ont tous des tests, et tous réussissent sur le Pi.
- **Vu sur de vraies stations :** nom et texte de Caroline et d'Alouette.
- **Une anomalie, `e8-s3-237dd24-A1` :** la lecture de la vraie clé a échoué deux fois en 20 minutes. La réception est revenue seule en 2 s environ. Cause inconnue.
- **Non exécuté :** l'heure de radio (E08-REQ-34), abandonnée par décision du sponsor. Seule une minute a été mesurée.
- **Décision :** le sponsor a accepté et clos la story sans cette heure, le 2026-12-31.

## Exécution

| Élément | Valeur |
|---|---|
| Commit | `237dd24`, plus le retrait des marqueurs `skip`, commité ensuite dans `f5692c7`. Fusionné dans `main` par `6164b75` (PR #15) |
| Date | 2026-12-31, de 17:12 à 17:34 UTC |
| Machine | Raspberry Pi 5, Linux 6.18.65 ARM64, ventilateur actif. 60,9 °C au plus aux relevés, sans ralentissement thermique ([relevés](raw/machine.txt)) |
| Navigateur | Chromium sans fenêtre de Playwright, image Docker `sdrlab-browser-tests` |
| Sources | Station de test, pilote simulé et simulateur ; clé Nooelec NESDR SMArt v5 avec l'application en service (image `sdrlab:pi`) |
| Charge parallèle | L'application en service recevait la vraie clé pendant toutes les suites |
| CI | Résultat non relu : `gh` n'est pas installé sur le Pi |

**Activation des tests.** Depuis le commit des tests rouges (`2249e9b`), seuls les marqueurs `skip` et leurs commentaires ont été retirés. Aucune valeur attendue ni tolérance n'a changé.

Depuis la racine du dépôt, avec `R` le chemin absolu du dossier `raw` :

```bash
(cd backend && uv run ruff check && uv run ruff format --check && uv run lint-imports)
(cd backend && uv run pytest --ignore=tests/acceptance -q --cov=sdrlab.core --cov-fail-under=80)
(cd frontend && npm run lint && npm run build && npm test)
# In backend/tests/acceptance: three groups at the same time, then test_radio_rds, then test_radio_sound
#   test_radio_commands test_radio_failures | test_journal test_origin test_receiver test_spectrum
#   test_sdr test_sdr_recovery test_slow_browser
(cd backend && uv run --no-sync pytest -v --durations=5 tests/acceptance/<files>)
docker run --rm --init --ipc=host -u 1000:1000 -e HOME=/tmp -v $PWD:$PWD \
  -v $HOME/.local/share/uv:$HOME/.local/share/uv:ro -w $PWD/frontend \
  sdrlab-browser-tests npx playwright test --reporter=list --output=/tmp/out
backend/.venv/bin/python $R/hour.py 1    # minutes; changes no setting of the running application
```

Sorties brutes : API [RDS](raw/api-rds.txt), [radio](raw/api-radio.txt), [son](raw/api-sound.txt), [spectre](raw/api-spectrum.txt), [SDR](raw/api-sdr.txt) ; [navigateur](raw/browser.txt) ; contrôles [backend](raw/checks-backend.txt) et [frontend](raw/checks-frontend.txt) ; [mesure d'une minute](raw/minute.txt) ; [journal de l'application](raw/journal-sdrlab.txt).

## Résultats

« Test réussi » signifie que le test ne publie pas de valeur. Les tests sont précédés de `8.3-`.

| Critère | Tests | Attendu | Mesuré | Statut |
|---|---|---|---|---|
| E08-REQ-29 | API-001, 004 à 009, 011, 014, 015 ; E2E-001, 005, 006, 007 | Le nom diffusé, sans caractère faux | Test réussi | réussi |
| E08-REQ-30 | API-002 à 005, 007 à 009, 011, 015 ; E2E-001, 002, 005 | Texte de 64 caractères entier, puis le second seul | Test réussi | réussi |
| E08-REQ-31 | API-010, 012, 013 ; E2E-003 | Nom et texte effacés, rien ne revient | Test réussi | réussi |
| E08-REQ-32 | API-010, 011 ; E2E-004 | Message d'attente, 30 s de son sans coupure | Test réussi | réussi |
| E08-REQ-29, 30, vraies stations | Relevé dans l'état de l'application | Nom et texte de la station | 90,8 MHz : « CAROLINE », « RADIO CAROLINE - La Radio de Bretagne ! 90.8 ». 91,6 MHz : « ALOUETTE », « GREEN DAY - BOULEVARD OF BROKEN DREAMS » | réussi |
| E08-REQ-33 (OKR-2) | Relevé déclaré par le sponsor | Une station avec nom, fréquence, type et gain | Caroline, 90,8 MHz, radio FM, 7,7 dB | réussi (carnet lui-même non relu) |
| E08-REQ-34 | Mesure d'une minute | Une heure ; 1 % de pertes au plus | Pas de mesure d'une heure | non exécuté (abandonné par le sponsor le 2026-12-31) |
| INV-4 | Toutes les suites sur station et pilote simulés | Réussies en CI | Réussies sur le Pi ; CI non relue | non exécuté (CI à lire sur GitHub) |

Totaux sur le Pi : API 126 sur 126, dont 22 de la story ; navigateur 82 sur 82, dont 8 ; tests unitaires 134 sur 134 (backend) et 52 sur 52 (frontend). Ruff, `lint-imports`, oxlint, types et build sans erreur.

**Gain et RDS.** Le sponsor déclare qu'à 0 dB le nom de Caroline n'apparaît pas, et que celui d'Alouette s'affiche. Mes relevés ont été faits à 7,7 dB (Caroline) et 12,5 dB (Alouette). Le ticket prévoit que le RDS manque sur une station faible.

**Mesure d'une minute**, à 90,8 MHz et 14,4 dB : 42,9 % d'un cœur, 81 Mo, 1 200 paquets de son, aucun manquant, 111 ms d'attente au plus, aucun échantillon perdu. Elle ne remplace pas l'heure demandée.

## Anomalies

### e8-s3-237dd24-A1 : la lecture de la vraie clé échoue par moments

- **Critère :** écoute continue de la story 8.2, et charge réelle (E08-REQ-34).
- **Attendu :** la lecture continue tant que la clé reste branchée.
- **Observé :** `source_failed`, `LIBUSB_ERROR_NOT_FOUND (-5)`, « Could not read 131072 bytes », à 17:08:15 et à 17:26:54 UTC. La source revient après 1,8 s chaque fois.
- **Indices :** le noyau n'a noté aucun débranchement ; le seul branchement date de 17:07:07. Six pertes, 111 466 échantillons en tout, précèdent la première panne ; aucune ne précède la seconde.
- **Versions précédentes :** cette erreur est absente des journaux des quatre conteneurs précédents, dont un resté en service près de 9 h avec la story 8.2. L'image `sdrlab:rds`, en service 10 minutes, ne la montre pas non plus. Cela ne prouve pas que la story 8.3 en est la cause : la clé a aussi été rebranchée et le Pi redémarré.
- **Reproduire :** pas de méthode sûre. Laisser l'application en service avec la vraie clé et surveiller `source_failed`. Le sponsor déclare qu'il manipulait l'interface vers 17:26 UTC, sans préciser le geste. Piste à vérifier, non prouvée : un changement de fréquence ou de gain pendant la lecture. Essayer des changements rapprochés de station, de gain et d'onglet.
- **Gravité proposée :** moyenne. Le son se coupe environ 2 s, puis revient sans geste.

## Limites

- **Durée :** le sponsor estime que la radio a déjà tourné plus d'une heure. Les journaux le permettent pour la story 8.2. Avec le RDS, ils ne montrent aucune heure continue : 10 minutes, puis 7, puis moins de 30 depuis le rebranchement, avec deux pannes.
- **Station simulée :** elle ne prouve pas le décodage de toutes les vraies stations.
- **Indépendance :** cette conversation n'a pas écrit le code produit. L'auteur du code et la testeuse sont des modèles d'IA qui peuvent partager des angles morts.

## Suite proposée

| Qui | Quoi |
|---|---|
| Amelia | Chercher la cause de `A1` |
| Sofia | Noter dans le ticket l'abandon de E08-REQ-34, décidé par le sponsor |
