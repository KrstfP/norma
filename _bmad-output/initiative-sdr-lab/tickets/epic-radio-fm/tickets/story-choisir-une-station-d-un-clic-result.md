---
title: "Choisir une station d'un clic"
ticket: 4
status: done
interactive: true
review: "medium"
baseline_revision: "005461fbcb5a17c75d81f74e2308115f49bb5795"
---

# Choisir une station d'un clic : compte rendu

L'onglet Radio montre le spectrogramme de la bande reçue et l'échelle FM. Un clic sur l'un ou l'autre demande la station sous le curseur. Le backend ne change pas.

Le sponsor a accepté et clos la story le 2027-01-01, après son essai depuis son Mac. [Rapport de Tess](../../../../test-artifacts/test-report-e8-s4-94e05ff/test-report-e8-s4-94e05ff.md) sur le commit `94e05ff` : toutes les exigences de la story réussissent. L'anomalie `e8-s4-94e05ff-A1`, vue seulement quand le navigateur tourne sur le Pi, est classée sans correction.

## Verification & AC Proof

Exécutions du 2026-12-31 sur le Pi 5, sur le code final. Les tests cités sont ceux de Tess, dans `frontend/tests/acceptance/radio-click.e2e.ts`. Leurs marqueurs `skip` ont été levés dans une copie temporaire, hors du dépôt. Les chemins partent de `frontend/src/`.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
|---|---|---|---|
| E08-REQ-35 | `components/RadioSpectrogram.tsx:24`, `signal/plot.ts:35` | 8.4-COMP-001 | Réussi |
| E08-REQ-36 | `components/RadioSpectrogram.tsx:41` | 8.4-COMP-002, 8.4-E2E-001 | Réussi |
| E08-REQ-37 | `components/StationPicker.tsx:52`, `radio/band.ts:14` | 8.4-COMP-003, 8.4-COMP-009, 8.4-E2E-001, 8.4-E2E-002 | Réussi |
| E08-REQ-38 | `components/FmScale.tsx:23` | 8.4-COMP-004, 8.4-COMP-009 | Réussi |
| E08-REQ-39 | `components/FmScale.tsx:61` | 8.4-COMP-005, 8.4-E2E-001 | Réussi |
| E08-REQ-40 | `components/FmScale.tsx:48` | 8.4-COMP-005, 8.4-E2E-001 | Réussi |
| E08-REQ-41 | `components/StationPicker.tsx:77` | 8.4-COMP-006 | Réussi |
| E08-REQ-42 | `signal/plot.ts:86`, `signal/drawing.ts:46` | 8.4-COMP-007 | Réussi |
| E08-REQ-43 | `components/StationPicker.tsx:45` | 8.4-COMP-008, 8.4-COMP-009 | Réussi |
| INV-4 | Frontend seul | Toutes les suites, sans SDR ni pilote | Réussi sur le Pi, après relance de 5 tests. [CI](https://github.com/KrstfP/norma/actions/runs/53105734815) réussie sur `47c91eb`, 8.3-E2E-002 compris |
| Verify | Chaîne complète | Vraie clé et vraies stations | Accepté par le sponsor le 2027-01-01, sans relevé détaillé |

| Suite | Résultat |
|---|---|
| Ruff, import-linter, TypeScript, oxlint | Sans erreur |
| `pytest tests/unit` | 134 réussis |
| `vitest run` | 60 réussis, dont 8 nouveaux |
| `pytest tests/acceptance` | 124 sur 126 au premier passage, les 2 autres à la relance |
| `playwright test` | 94 sur 97 au premier passage, les 3 autres à la relance |

Contrôle visuel sur la station de test à 1280 × 720 : écoute, clic sur l'échelle, refus sous 87,5 MHz, SDR absente. Aucune erreur dans la console, sauf le refus 422 attendu.

### Les cinq tests relancés

Les suites tournaient en groupes parallèles.

| Test | Cause | Relance |
|---|---|---|
| 8.3-E2E-002, 8.3-E2E-004 | Pi surchargé par deux groupes de tests : 488 paquets de son sur 590. Cause déduite des relances | Seuls : 3 réussites sur 3 chacun |
| 1.4-COMP-001 | Déjà connu comme instable sous charge | Seul : 6 sur 6 |
| 1.1-API-017 | Le test compare une heure tronquée à la milliseconde avec une heure exacte : écart de -0,2 ms | 3 sur 3 |
| 2.2-API-001, cas `fail` | Le faux pilote et le serveur écrivent sur la même ligne de `stderr` | 3 sur 3 |

## Review

Niveau `medium`, par un relecteur indépendant en lecture seule. Aucun défaut trouvé, aucune remarque rejetée. Tous les fichiers confiés ont été relus.

## Rulings

- Ruling: les deux onglets partagent le même historique - le spectrogramme de la radio s'ouvre déjà rempli - aucun.
- Ruling: la lecture s'affiche à côté du curseur, au-dessus des graduations de l'échelle - elle ne cache ni le signal visé ni l'échelle - un réglage de style.
- Ruling: une fenêtre trop basse fait défiler l'onglet - le spectrogramme garde ses 170 px - aucun à 1280 × 720.

## Reste à faire

Rien.
