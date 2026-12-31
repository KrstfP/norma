---
title: "Écouter une station FM"
ticket: 2
status: done
interactive: true
review: "medium"
baseline_revision: "245542bc8803c03a6977e37857800f47b5adff24"
---

# Écouter une station FM : compte rendu

L'onglet Radio joue une station FM en stéréo. Le backend démodule le signal et envoie le son au navigateur par `/ws/audio`.

Le sponsor a accepté et clos la story le 2026-12-31. [Tess a validé](../../../../test-artifacts/test-report-e8-s2-b5d43cd/test-report-e8-s2-b5d43cd.md) le commit `b5d43cd` sans anomalie, et confirmé l'activation de ses tests.

## Verification & AC Proof

Les tests `API` sont dans `backend/tests/acceptance/test_radio_*.py`, les tests `E2E` dans `frontend/tests/acceptance/radio.e2e.ts`. « Réussi » désigne l'exécution du 2026-12-30 sur le Pi 5, après la dernière modification.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
|---|---|---|---|
| E08-REQ-05 | `core/usecases/tune_receiver.py:86` | 8.2-API-001, 002 ; 8.2-E2E-001 | Réussi |
| E08-REQ-06 | `core/domain/fm.py` (`_StereoDecoder`) | 8.2-API-020, 021, 022 | Réussi : au moins 20 dB de séparation |
| E08-REQ-07 | `adapters/inbound/web/displays.py:80` | 8.2-API-003, 004 ; 8.2-E2E-002 | Réussi |
| E08-REQ-08 | `core/usecases/tune_receiver.py:86` | 8.2-API-016, 025, 031 ; 8.2-E2E-001 | Réussi |
| E08-REQ-09 | `core/usecases/tune_receiver.py:86` | 8.2-API-025 | Réussi |
| E08-REQ-10 | `adapters/inbound/web/receiver.py`, `frontend/src/App.tsx` (`openTab`) | 8.2-API-005, 006, 007, 014 ; 8.2-E2E-003 | Réussi pour les trois refus |
| E08-REQ-11 | `frontend/src/signal/commands.ts` (`roundStation`) | 8.2-E2E-004 | Réussi |
| E08-REQ-12 | `core/usecases/tune_receiver.py:98` | 8.2-API-008, 014, 032 ; 8.2-E2E-005 | Réussi |
| E08-REQ-13 | `core/domain/fm.py:36` | 8.2-API-009, 010, 022, 032 | Réussi |
| E08-REQ-14 | `frontend/src/components/StationDisplay.tsx` | 8.2-E2E-001 | Réussi |
| E08-REQ-15 | `core/domain/fm.py:153` | 8.2-API-023, 024 ; 8.2-E2E-006 | Réussi |
| E08-REQ-16 | `frontend/src/radio/sound.ts:121` | 8.2-E2E-007 | Réussi |
| E08-REQ-17 | `frontend/src/radio/sound.ts:121` | 8.2-E2E-008 | Réussi |
| E08-REQ-18 | `frontend/src/components/RadioView.tsx` | 8.2-E2E-008 | Réussi |
| E08-REQ-19 | `frontend/src/radio/sound.ts:94` | 8.2-E2E-009 | Réussi ; le test imite le blocage. Chrome sur Mac : NOT VERIFIED |
| E08-REQ-20 | `frontend/src/components/Reception.tsx` (`GainControl`) | 8.2-API-013 ; 8.2-E2E-010 | Réussi |
| E08-REQ-21 | `frontend/src/components/Reception.tsx` (`ReceptionStatus`) | 8.2-E2E-011 | Réussi |
| E08-REQ-22 | `core/usecases/play_radio.py:44` | 8.2-API-030 ; 8.2-E2E-012 | Réussi avec le pilote simulé. Vraie clé : déclaré validé par le sponsor, sans trace sur le Pi |
| E08-REQ-23 | `frontend/src/App.tsx`, `frontend/src/radio/useRadioSound.ts` | 8.2-E2E-013, 014 | Réussi |
| E08-REQ-24 | `frontend/src/components/RadioView.tsx` | 8.2-API-031 ; 8.2-E2E-012, 013, 014 | Réussi |
| E08-REQ-25 | `frontend/src/components/RadioView.tsx` | 8.2-API-028 ; 8.2-E2E-012, 013, 014 | Réussi |
| E08-REQ-26 | `core/usecases/play_radio.py:44` | 8.2-API-028, 030 ; 8.2-E2E-012, 013 | Réussi avec le pilote simulé. Vraie clé : déclaré validé par le sponsor, sans trace sur le Pi |
| E08-REQ-27 | `core/domain/fm.py:183` | 8.2-API-026 | Réussi |
| E08-REQ-28 | `adapters/inbound/web/sound.py` (`_Listener`) | 8.2-API-027 | Réussi |
| INV-2 | `core/usecases/tune_receiver.py:53` | 8.2-API-011, 012 | Réussi |
| INV-3 | Adaptateur RTL-SDR non modifié | Lecture du diff | Aucune fonction d'émission ajoutée |
| INV-4 | Source simulée et pilote simulé | Toutes les suites, sans la clé | Réussi sur le Pi et en CI |
| INV-5 | `frontend/src/components/Reception.tsx` (`SourceProblem`) | 8.2-E2E-003, 012, 013 | Réussi |
| INV-7 | `adapters/inbound/web/origin.py` (non modifié) | 8.2-API-015 | Réussi |

Les chemins `core/` et `adapters/` partent de `backend/src/sdrlab/`.

### Suites

| Suite | Résultat |
|---|---|
| `pytest tests/unit` | 111 réussis |
| `pytest tests/acceptance` | 104 réussis |
| `vitest run` | 52 réussis |
| `playwright test` | 73 réussis, 1 échec : `1.4-COMP-001` |
| Ruff, import-linter, TypeScript, oxlint | Sans erreur |

`1.4-COMP-001` (onglet Spectre, story 1.4) dépend de la température du Pi. Relancé seul sur le code final, il réussit à 74,7 et 76,8 °C, et échoue à 79,0 °C ; le processeur était alors descendu à 1,8 GHz. L'interface d'avant la story se comporte de même : échecs à chaud, réussite après une pause.

### Vraie réception, sur le Pi 5

Mesures faites avant les corrections de la revue, qui ne touchent que l'interface.

- Le sponsor a écouté une vraie station : « le son est propre ».
- Un client de test a écouté 103,9 MHz pendant 600 s : 20 paquets par seconde, aucun manquant, 113 ms d'attente au plus, 0 échantillon perdu.
- Charge pendant ces 600 s : 42 % d'un cœur en moyenne, 71,4 °C au plus.
- Le sponsor a déclaré validés, le 2026-12-31, les dix minutes d'écoute dans le navigateur et le débranchement de la clé pendant l'écoute. Les journaux du Pi ne gardent aucune trace du débranchement : seul le pilote simulé prouve la reprise.

## Review

Niveau `medium`, par un relecteur indépendant en lecture seule. Backend : aucun défaut. Interface : trois défauts confirmés et corrigés.

1. Le refus d'ouvrir la radio restait affiché après un réglage accepté ou le retour de la clé.
2. Le refus d'une fréquence dans Spectre restait affiché dans Radio.
3. Le curseur Volume n'avait pas la couleur `display-lit`.

Des tests temporaires ont reproduit les défauts 1 et 2 avant la correction ; ils réussissent après. Aucun test permanent ne les couvre : à proposer à Tess.

Le relecteur a aussi signalé un saut de volume possible dans Firefox. Le réglage ne lit plus `gain.value`. Firefox : NOT VERIFIED.

Aucune remarque rejetée.

## Rulings

- Ruling: un navigateur trop en avance ignore des paquets entiers - deux sons ne se superposent jamais - un court trou au recalage.
- Ruling: le volume suit une loi au carré - l'oreille entend des rapports - une ligne à changer.
- Ruling: redemander la station en cours ne coupe pas le son - rien ne change à l'antenne - aucun.
- Ruling: changer le gain coupe brièvement le son - des échantillons manquent au réglage de la SDR - une transition à ajouter.
- Ruling: `/ws/audio` se ferme quand la liaison `/ws` est perdue - une seule règle pour l'état et le son - le son dépend de `/ws`.
- Ruling: Échap dans le champ Station rend la station active - même geste que quitter le champ - aucun.
