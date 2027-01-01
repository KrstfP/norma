# Rapport de test : story 8.5, commit 40ee8cc

**Auteur :** Tess, 2027-01-01. **Statut :** `Proposed`. L'avis qualité revient à Murat, l'acceptation au sponsor.

## Conclusion

- **Échec :** `8.3-E2E-002` (texte RDS) échoue sur le Pi. C'est l'anomalie `e8-s4-94e05ff-A1`, déjà classée par le sponsor. Elle existe avant la story 8.5.
- **Ce qui a changé :** ce test échoue maintenant même lancé seul. À la story 8.4, il réussissait seul.
- **Réussi :** les 22 tests de la story, soit E08-REQ-44 à 55, avec des sons simulés. Aucune régression trouvée dans les autres suites.
- **Non vérifié par Tess :** la CI, la vraie clé, l'écoute et l'aspect.
- **Essai du sponsor, 2027-01-01 :** application du Pi mise à jour, puis essayée par lui. Son avis : « tout est bon ». Il n'a pas détaillé les points contrôlés.

## Exécution

| Élément | Valeur |
|---|---|
| Commit | `40ee8cc`, plus un changement de test non commité : marqueurs `skip` et leurs commentaires retirés de `radio-sound.e2e.ts`, rien d'autre |
| Date | 2027-01-01, de 18:15 à 18:46 UTC |
| Machine | Raspberry Pi 5, Linux 6.18.65 ARM64. 64,2 °C au plus aux relevés, sans ralentissement thermique ([relevés](raw/machine.txt)) |
| Navigateur | Chromium sans fenêtre de Playwright, image Docker `sdrlab-browser-tests`, sur le Pi lui-même |
| Sources | Sons du faux backend, station de test, pilote simulé et simulateur |
| Charge parallèle | L'application en service (`sdrlab`), environ 29 % d'un cœur pendant la comparaison |
| CI | Non exécutée : la branche n'est pas poussée |

`deploy/compose.pi.yml` a été modifié pendant la campagne, à 18:17 UTC, hors de ce travail : une adresse autorisée en plus. Les tests ne lisent pas ce fichier.

Les commandes exactes sont en tête de chaque sortie brute et dans [campaign.sh](raw/campaign.sh). Les codes de sortie sont dans [exit-codes.txt](raw/exit-codes.txt).

## Résultats

Les tests sont précédés de `8.5-`, sauf mention contraire. « Test réussi » signifie que le test ne publie pas de valeur.

| Critère | Tests | Attendu | Mesuré | Statut |
|---|---|---|---|---|
| E08-REQ-44 | COMP-001, E2E-001 | Deux sons au même niveau de chaque côté, à 1 dB | Test réussi | réussi |
| E08-REQ-45 | COMP-002, E2E-001 | MONO seul, puis STEREO seul | Test réussi | réussi |
| E08-REQ-46 | COMP-003 | 60 Hz : plus de 3 dB d'écart ; 1 kHz : 1 dB au plus | Test réussi | réussi |
| E08-REQ-47 | COMP-004 | 12 kHz : plus de 3 dB d'écart ; 1 kHz : 1 dB au plus | Test réussi | réussi |
| E08-REQ-48 | COMP-005 | 0 dB | Test réussi | réussi |
| E08-REQ-49, page rechargée | COMP-006 | Cinq mêmes valeurs | Test réussi | réussi |
| E08-REQ-49, valeurs illisibles | COMP-007 (cinq cas) | Valeurs de départ, la page s'ouvre | Test réussi | réussi |
| Limite : page déjà ouverte | COMP-008 | Réglages inchangés | Test réussi | réussi |
| E08-REQ-50 | COMP-009, E2E-001 | Barre haute à la place du son | Test réussi | réussi |
| E08-REQ-51 | COMP-010 | La crête reste, puis descend de 18 à 40 dB par seconde | Test réussi | réussi |
| E08-REQ-52 | COMP-011 | Muet et Volume : barres à 1 segment près ; Graves à +10 : 2 segments de plus au moins | Test réussi | réussi |
| E08-REQ-53 | COMP-012, COMP-013, E2E-001 | Barres vides | Test réussi | réussi |
| E08-REQ-54 | COMP-014 | Trait plat, puis plié du bon côté | Test réussi | réussi |
| E08-REQ-55 | COMP-015 | Tout visible à 1280 × 720, sans défilement | Test réussi | réussi |
| Contrat : sans liaison ou sans SDR | COMP-016 (deux cas) | Réglages actifs, témoins éteints | Test réussi | réussi |
| **E08-REQ-30 (story 8.3)** | **8.3-E2E-002** | **Texte de 64 caractères affiché en moins de 20 s** | **Aucun texte après 20 s** | **échoué (`e8-s4-94e05ff-A1`)** |
| INV-4 | Toutes les suites, sans SDR ni pilote | Réussies en CI | Un échec sur le Pi | non exécuté (branche non poussée) |
| Verify | Vraie clé, vraies stations | Le trait, les barres et le son suivent les réglages | Avis du sponsor : « tout est bon », sans relevé | non exécuté par Tess (essai du sponsor fait) |

| Suite | Résultat |
|---|---|
| Contrôles et tests unitaires | 134 sur 134 ([backend](raw/checks-backend.txt)), 86 sur 86 ([frontend](raw/checks-frontend.txt)) ; contrôles sans erreur |
| API | [126 sur 126](raw/api.txt) |
| Navigateur, story 8.5 seule | [22 sur 22](raw/browser-story.txt) |
| Navigateur, campagne complète | [118 sur 119](raw/browser-all.txt), échec de `8.3-E2E-002` |
| `8.3-E2E-002` seul | [3 échecs sur 3](raw/rds-alone.txt) |

## Anomalies

Aucune anomalie nouvelle.

### e8-s4-94e05ff-A1, revue

- **Critère :** E08-REQ-30, le texte RDS.
- **Reproduire :** environ 25 s. Lancer la commande de [rds-alone.txt](raw/rds-alone.txt).
- **Essai :** trois versions, testées en alternance, avec la sonde de la story 8.4. Le code du backend est identique.

| Mesure, 4 essais par version | Avant la 8.4 (`005461f`) | Avant la 8.5 (`802a253`) | Story 8.5 (`40ee8cc`) |
|---|---|---|---|
| [Résultat du test, seul](raw/compare-8.3-E2E-002.txt) | 4 réussites | 4 échecs | 4 échecs |
| [Échantillons perdus](raw/a1-losses.txt) | 0 | 18 à 20 % | 17 à 18 % |
| Étape de la perte | Aucune | `queue` | `queue` |
| Paquets de son reçus en 2 s | 39 à 44 | 6 à 34 | 2 à 29 |
| Lignes de spectre reçues en 2 s | 39 à 41 | 32 à 41 | 23 à 36 |

- **Établi :** l'échec apparaît avec l'interface de la story 8.4, pas avec celle de la 8.5. Le backend perd des échantillons, le texte RDS n'arrive donc pas.
- **Story 8.5 :** les pertes sont du même ordre. La page reçoit moins de paquets et de lignes : l'analyseur ajoute sans doute un peu de charge au navigateur du Pi.
- **Non expliqué :** pourquoi le test, lancé seul, réussissait 10 fois sur 10 le matin et échoue ce soir avec l'interface de la 8.4.
- **Gravité proposée :** faible, inchangée. Le sponsor ouvre la page depuis son Mac, et il a classé `A1` pour cette raison. Son essai n'a rien signalé.

## Limites

- **Vraie clé et oreille :** rien n'est prouvé sur le son réel, le clic au changement de Mono ou la saturation à volume fort.
- **Navigateur :** seul Chromium a été essayé, pas le navigateur du Mac.
- **Aspect :** repères de fréquence, étendue de 60 dB et contour du trait restent à contrôler à l'œil.
- **Mono et analyseur :** la mesure après Mono n'est pas testée séparément.
- **Indépendance :** cette conversation n'a pas écrit le code produit. L'auteur du code et la testeuse sont des modèles d'IA qui peuvent partager des angles morts.

## Suite proposée

| Qui | Quoi |
|---|---|
| Tess | Lire le résultat de `8.3-E2E-002` en CI, une fois la branche poussée |
