---
title: "Régler le son et le voir bouger"
ticket: 5
status: done
interactive: true
review: "medium"
baseline_revision: "270556738e6bc1c79edfbd52405debf664fdbf3e"
---

# Régler le son et le voir bouger : compte rendu

L'onglet Radio a les réglages Graves, Aigus et Mono, et l'analyseur du son. Le navigateur garde les cinq réglages. Le backend ne change pas.

Le sponsor a accepté la story après son essai du 2027-01-01 (« tout est bon », sans relevé détaillé), et l'a close le 2027-01-02. [Rapport de Tess](../../../../test-artifacts/test-report-e8-s5-40ee8cc/test-report-e8-s5-40ee8cc.md) sur le commit `40ee8cc` : toutes les exigences de la story réussissent. `8.3-E2E-002` échoue quand le navigateur tourne sur le Pi : c'est l'anomalie `e8-s4-94e05ff-A1`, déjà classée sans correction.

## Verification & AC Proof

Exécutions du 2027-01-01 sur le Pi 5, sur le code final. Les tests cités sont ceux de Tess, dans `frontend/tests/acceptance/radio-sound.e2e.ts`. Leurs marqueurs `skip` ont été levés dans une copie temporaire, hors du dépôt. Les chemins partent de `frontend/src/`.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
|---|---|---|---|
| E08-REQ-44 | `radio/sound.ts:181` | 8.5-COMP-001, 8.5-E2E-001 | Réussi |
| E08-REQ-45 | `components/RadioView.tsx:66`, `components/RadioView.tsx:65` | 8.5-COMP-002, 8.5-E2E-001 | Réussi |
| E08-REQ-46 | `radio/sound.ts:182` | 8.5-COMP-003 | Réussi |
| E08-REQ-47 | `radio/sound.ts:183` | 8.5-COMP-004 | Réussi |
| E08-REQ-48 | `components/SoundSliders.tsx:46` | 8.5-COMP-005 | Réussi |
| E08-REQ-49 | `radio/settings.ts:20`, `radio/useRadioSound.ts:12` | 8.5-COMP-006, 8.5-COMP-007 (cinq cas), 8.5-COMP-008 | Réussi |
| E08-REQ-50 | `radio/analyser.ts:27` | 8.5-COMP-009, 8.5-E2E-001 | Réussi |
| E08-REQ-51 | `radio/analyser.ts:39` | 8.5-COMP-010 | Réussi |
| E08-REQ-52 | `radio/sound.ts:104` | 8.5-COMP-011 | Réussi |
| E08-REQ-53 | `radio/sound.ts:189` | 8.5-COMP-012, 8.5-COMP-013, 8.5-E2E-001 | Réussi |
| E08-REQ-54 | `radio/analyser.ts:52`, `radio/analyser.ts:102` | 8.5-COMP-014 | Réussi |
| E08-REQ-55 | `components/StationDisplay.tsx:97` | 8.5-COMP-015 | Réussi |
| Contrat : sans liaison ou sans SDR | `components/RadioView.tsx:66` | 8.5-COMP-016 (deux cas) | Réussi |
| INV-4 | Frontend seul | Toutes les suites, sans SDR ni pilote | 8.3-E2E-002 échoue sur le Pi, voir plus bas. CI réussie sur `main`, déclarée par le sponsor le 2027-01-02 |
| Verify | Chaîne complète | Vraie clé et vraies stations, à l'oreille | Accepté par le sponsor le 2027-01-01, sans relevé détaillé |

| Suite | Résultat |
|---|---|
| Ruff, import-linter, TypeScript, oxlint | Sans erreur |
| `pytest --ignore=tests/acceptance` | 134 réussis |
| `vitest run` | 86 réussis, dont 26 nouveaux |
| `playwright test` | 118 sur 119, dont les 22 tests de la story |
| `pytest tests/acceptance` | 126 réussis |

Contrôle visuel à 1280 × 720 avec des sons simulés : bandes, crêtes, trait, repères et témoins corrects. Aucune erreur dans la console.

### 8.3-E2E-002 échoue sur le Pi

Le texte RDS de 64 caractères ne s'affiche pas en 20 s. Le test échoue dans la campagne complète, puis seul, 3 fois sur 3. Il échoue aussi seul, 2 fois sur 2, avec l'interface d'avant la story : ce n'est pas une régression. C'est le même symptôme que l'anomalie classée `e8-s4-94e05ff-A1`. Une différence : à la story 8.4, le test passait seul. La cause n'a pas été cherchée.

## Review

Niveau `medium`, par un relecteur indépendant en lecture seule. Aucun défaut trouvé, aucune remarque rejetée. Tous les fichiers confiés ont été relus. Une observation : avec Graves ou Aigus à +10 et un volume fort, le son peut saturer, dès un volume de 57 environ sur un son grave au maximum. Un limiteur est possible si cela gêne.

## Rulings

- Ruling: une barre pleine vaut -20 dB dans la mesure du navigateur, où un son pur au maximum vaut -13,6 dB - les notes d'une station sont plus faibles qu'un son pur - des barres trop hautes ou trop basses ; une constante à changer, `TOP_DB`.
- Ruling: le trait a la même échelle que les barres, 60 dB sur la hauteur - il bouge autant qu'elles - un réglage de style.
- Ruling: le trait vient d'une formule à moins de 0,25 dB des filtres aux fréquences testées - il s'affiche même avant le premier son - un écart invisible.
- Ruling: « ▶ Écouter » désactive aussi Muet, comme avant, même si Muet vient de la mémoire - le clic demande du son - Muet à réactiver.

## Reste à faire

Rien.
