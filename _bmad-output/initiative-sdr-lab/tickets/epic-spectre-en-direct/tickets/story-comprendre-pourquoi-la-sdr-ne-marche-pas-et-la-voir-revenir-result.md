---
title: "Comprendre pourquoi la SDR ne marche pas, et la voir revenir"
ticket: 2
status: done
interactive: true
review: "medium"
baseline_revision: "de0254d0b8d040fbca8078cfeee053a3e68e37ad"
---

# Résultat de la story 2.2

Le code produit est prêt : la cause s'affiche à la place du graphique, l'application reste ouverte et le signal revient seul avec les derniers réglages. Tout est vérifié avec un pilote simulé. Le sponsor a accepté la story le 2026-12-29.

## Choix faits pendant le code

- **Contrat complété :** `source.error` avec `code` et `message`, `reception`, état sans limites connues, refus 503 `source_unavailable`, événements `source_absent`, `source_failed` et `source_available` ([contrat](../../../../arch-sdr-lab/contrat-interface.md)).
- **pyrtlsdr :** il ferme la clé de lui-même quand un appel échoue, et l'oublie sans la fermer quand son ouverture échoue en cours de route. L'adaptateur est maintenant seul à la fermer.
- **README :** le conteneur reçoit le dossier USB du Pi (`-v`) et le droit d'ouvrir tout périphérique USB (`--device-cgroup-rule`). La documentation Docker confirme que `--device` fige la liste à la création du conteneur. Commande pas encore essayée sur le Pi.
- **Ruling :** une clé muette est en erreur après 3 s - l'affichage doit suivre en moins de 5 s - si ce choix est mauvais, un arrêt bref du flux affiche une erreur, puis le signal revient.
- **Ruling :** un nouvel essai toutes les secondes - la reprise doit tenir en 10 s - si ce choix est mauvais, une constante à changer.
- **Ruling :** la clé est « revenue » à ses premiers échantillons, pas à son ouverture - une clé peut s'ouvrir et rester muette - si ce choix est mauvais, l'événement arrive un peu tard.
- **Ruling :** une autre clé, aux limites différentes, prend les réglages les plus proches - si ce choix est mauvais, la bande change sans explication.
- **Ruling :** une exception qui ne vient pas de la SDR arrête toujours l'application - c'est un défaut du programme - si ce choix est mauvais, le conteneur redémarre au lieu d'afficher l'erreur.

## Défaut plus ancien corrigé

Les échantillons pris juste après l'ouverture de la clé n'étaient pas écartés : la première ligne pouvait être fausse. `test_2_1_api_009` échouait ainsi par moments, 4 fois sur 9 sur le code de départ. Après la correction, il réussit 15 fois sur 15.

## Verification & AC Proof

« Contrôle réel » : scripts Playwright jetables, avec le vrai backend, l'interface construite, et le pilote simulé de Tess complété par le retrait, le silence, l'erreur et le retour de la clé.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
|---|---|---|---|
| E02-REQ-18 | `frontend/src/App.tsx:18` | Contrôle réel, démarrage sans clé | Les deux textes, graphique invisible ; sur le Pi `NOT VERIFIED` |
| E02-REQ-19, message | `backend/src/sdrlab/adapters/outbound/rtlsdr/dongle.py:108` | Contrôle réel, message choisi ; `test_rtlsdr.py` | Message affiché tel quel, sans « SDR not found » |
| E02-REQ-19, clé muette | `backend/src/sdrlab/adapters/outbound/rtlsdr/__init__.py:18` | Contrôle réel | « the RTL-SDR sent nothing for 3 s » ; même processus |
| E02-REQ-20 | `backend/src/sdrlab/core/usecases/observe_spectrum.py:84` | Contrôle réel | Lecture en échec : 24 ms. Silence : erreur après 3 s, puis « SDR not found » à 4,0 s. Sur le Pi `NOT VERIFIED` |
| E02-REQ-21 | `observe_spectrum.py:97` | Contrôle réel, page rechargée pendant l'absence | La cause s'affiche, même processus ; rechargement pendant l'erreur `NOT VERIFIED` |
| E02-REQ-22, écran | `App.tsx:45` | Contrôle réel, absence et erreur | Fréquence, gain et palette désactivés ; geste de glissement `NOT VERIFIED` |
| E02-REQ-22, HTTP | `backend/src/sdrlab/core/usecases/tune_receiver.py:31` | Contrôle réel ; `test_tune_receiver.py` | 503, réglages inchangés |
| E02-REQ-23 | `observe_spectrum.py:97` | Contrôle réel | 1,1 s au plus après une absence ou une erreur ; démarrage sans clé puis clé branchée : 100 MHz, gain le plus bas. Sur le Pi `NOT VERIFIED` |
| E02-REQ-24 | `rtlsdr/__init__.py:84` | Contrôle réel, deux retraits de suite ; `test_rtlsdr.py` | 101,3 MHz et 19,7 dB appliqués à la clé ; sur le Pi `NOT VERIFIED` |
| E02-REQ-25 | `observe_spectrum.py:84` | `test_observe_spectrum.py` ; contrôle réel, erreur de 30 s | Un événement par changement de cause, avec heure UTC, sans répétition ; absence de 30 s `NOT VERIFIED` |
| E02-REQ-26 | `App.tsx:53`, `backend/src/sdrlab/adapters/inbound/web/displays.py:72` | Contrôle réel ; `test_web.py` | 1 ou 2 lignes au retour, au lieu de 79 avant ; sur le Pi `NOT VERIFIED` |
| Coupure au journal | `core/usecases/follow_displays.py`, inchangé | Contrôle réel, erreur de 30 s | Un `display_interrupted`, puis un `display_resumed` |
| Pertes | `rtlsdr/__init__.py:52` | Contrôle réel, absence de 8 s ; `test_rtlsdr.py`, 30 s | Total identique avant et après |
| INV-4 | `dongle.py` | Toutes les suites, sans clé ni librtlsdr | Réussies ici ; CI `NOT VERIFIED` |
| INV-5 | `App.tsx:18` | Contrôle réel | Cause lisible dans chaque cas |

Avec la vraie librtlsdr 2.0.2 et sans clé, l'adaptateur donne « SDR not found ».

Suites sur le code final, le 2026-12-29 : 83 tests unitaires et 45 tests d'acceptation du backend, 42 tests unitaires et 50 tests navigateur du frontend, Ruff, import-linter, oxlint, types et build sans erreur.

## Review

Revue indépendante en lecture seule, niveau medium, sur tous les fichiers changés. Un défaut, reproduit puis corrigé : après un redémarrage de l'application pendant une absence, d'anciennes lignes pouvaient réapparaître (115 lignes avant la correction, 2 après). Cette correction et celle du défaut plus ancien n'ont pas été relues.

Limite acceptée : une page reconnectée seulement après la panne et le retour, dans une application redémarrée, peut garder ses anciennes lignes.

Non vérifiable sans clé :

- si librtlsdr ne rend jamais la main après un silence, la clé n'est pas rouverte avant un redémarrage de l'application ;
- juste après un retrait, librtlsdr peut encore compter la clé : une erreur s'affiche alors environ 1 s avant « SDR not found ».

## Acceptation par le sponsor, 2026-12-29

- **Contrôle sur le Pi :** le sponsor déclare « tout est ok », sans relevé, à la question portant sur la clé débranchée puis rebranchée, sur le même port USB et sur un autre. Les lignes `NOT VERIFIED` sur le Pi du tableau ci-dessus reposent sur cette déclaration.
- **Tests d'acceptation :** écrits par Tess, tous réussis sur un pilote simulé, sans anomalie ([rapport](../../../../test-artifacts/test-report-e2-s2-5b90089/test-report-e2-s2-5b90089.md)). Ils couvrent aussi les autres points `NOT VERIFIED`, sauf la CI.
