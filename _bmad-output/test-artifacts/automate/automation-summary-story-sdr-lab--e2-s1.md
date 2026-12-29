---
runScope: 'story'
runKey: 'story-sdr-lab--e2-s1'
testMode: 'expand'
testEntry: 'bmad-tea-automate'
workflowStatus: 'completed'
stepsCompleted: ['step-01-preflight-and-context', 'step-02-identify-targets', 'step-03-generate-tests', 'step-03c-aggregate', 'step-04-validate-and-summarize']
lastStep: 'step-04-validate-and-summarize'
lastSaved: '2026-12-29'
storyId: '2.1'
storyKey: 'sdr-lab--e2-s1'
storyFile: '_bmad-output/initiative-sdr-lab/tickets/epic-spectre-en-direct/tickets/story-observer-et-regler-la-bande-fm-recue-par-la-sdr.md'
ticketRef: '2.1 @ _bmad-output/initiative-sdr-lab/tickets/epic-spectre-en-direct'
test_mode: 'expand'
test_operation: 'create'
auto_validate: true
auto_heal_failures: true
max_healing_iterations: 3
use_mcp_healing: true
healing_rounds_used: 0
generatedTestFiles:
  - 'backend/tests/acceptance/serve_with_test_dongle.py'
  - 'backend/tests/acceptance/test_sdr.py'
  - 'backend/tests/acceptance/harness.py'
  - 'frontend/tests/acceptance/sdr.e2e.ts'
  - 'frontend/tests/acceptance/harness.ts'
inputDocuments:
  - '_bmad-output/arch-sdr-lab/contrat-interface.md'
  - '_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-spectre-en-direct/tickets/story-observer-et-regler-la-bande-fm-recue-par-la-sdr-result.md'
---

# Tests d'acceptation de la story 2.1

**Statut d'exécution : passed**, sur le code produit du commit `813a3d7`, avec ces tests non commités. Résultats détaillés : [rapport de test](../test-report-e2-s1-813a3d7/test-report-e2-s1-813a3d7.md).

## Couverture

`API` : backend entier, sur un pilote simulé. `E2E` : même chose, jusqu'à l'écran. `COMP` : interface seule. P1, sauf `2.1-API-012` et `2.1-COMP-001` (P2).

| Critère | Tests |
|---|---|
| E02-REQ-01, 03, 04 | `2.1-API-001`, `2.1-E2E-001` |
| E02-REQ-02 | `2.1-API-002` (quatre fréquences) |
| E02-REQ-05 | `2.1-E2E-002`, `2.1-COMP-001` |
| E02-REQ-06, pertes puis retard | `2.1-API-003`, `2.1-API-004` |
| E02-REQ-08, débit réduit | `2.1-API-012` |
| E02-REQ-09 | `2.1-API-005`, `2.1-E2E-003` |
| E02-REQ-10 | `2.1-API-006`, `2.1-E2E-004` |
| E02-REQ-11, 12 | `2.1-API-005`, `007`, `008`, `2.1-E2E-003`, `2.1-E2E-005` |
| E02-REQ-13 | `2.1-API-009` |
| E02-REQ-14 | `2.1-API-010` (bande, gain), `2.1-E2E-006` |
| E02-REQ-15 | `2.1-API-011` ; bandeau d'alerte : `1.2-COMP-007` |

Sans test automatisé : E02-REQ-07, 16 et 17, et les contrôles sur une vraie station, qui demandent la SDR et le sponsor ; INV-3, par relecture du code.

## Pilote simulé

`serve_with_test_dongle.py` livre des échantillons `cu8` en temps réel :

- un réglage ne change que les échantillons pris ensuite, jamais ceux qui attendent leur livraison ;
- pendant un réglage et 10 ms après, il émet un signal repère : une ligne qui le contient a gardé des échantillons incertains ;
- ses limites, 22 à 1 100 MHz, diffèrent de celles du simulateur : l'interface ne peut pas les supposer.

La durée de 10 ms et les niveaux sont choisis par Tess ; le ticket ne les fixe pas.

## Preuve que les tests détectent

22 défauts introduits un par un dans une copie du produit : tous détectés ([script](../test-report-e2-s1-813a3d7/raw/defects.py), [sortie](../test-report-e2-s1-813a3d7/raw/defects.txt)). Au premier essai, deux avaient échappé aux tests, parce que le pilote simulé était trop indulgent. Il sait maintenant livrer en retard pendant une seconde entière, et un refus dérègle son tuner. Aucune valeur attendue n'a changé.

Les tests du navigateur, répétés 3 fois : 21 réussis sur 21.

## Limites

- `2.1-API-003` dure 70 s : le ticket demande 60 s de pertes. Les nouveaux tests d'API ajoutent environ 2 min 30 au job `acceptance` de la CI, limité à 15 min.
- Deux attentes fixes de 300 ms dans `2.1-E2E-006` : le pilote ne confirme pas la réception de la commande `refuse`.
- La stratégie de test de Murat ne couvre pas l'epic 2.

## Écarts avec le workflow

- Les fragments de connaissance TEA n'ont pas été lus en entier : seuls le début de `test-quality.md` et les règles d'exécution l'ont été. Les tests suivent le style existant du projet.

## Playwright Utils deviations

`frontend/tests/acceptance/sdr.e2e.ts:1: @seontechnologies/playwright-utils` n'est pas installé dans le projet.
