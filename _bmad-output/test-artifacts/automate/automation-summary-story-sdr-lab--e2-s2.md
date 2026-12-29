---
runScope: 'story'
runKey: 'story-sdr-lab--e2-s2'
testMode: 'expand'
testEntry: 'bmad-tea-automate'
workflowStatus: 'completed'
stepsCompleted: ['step-01-preflight-and-context', 'step-02-identify-targets', 'step-03-generate-tests', 'step-03c-aggregate', 'step-04-validate-and-summarize']
lastStep: 'step-04-validate-and-summarize'
lastSaved: '2026-12-29'
storyId: '2.2'
storyKey: 'sdr-lab--e2-s2'
storyFile: '_bmad-output/initiative-sdr-lab/tickets/epic-spectre-en-direct/tickets/story-comprendre-pourquoi-la-sdr-ne-marche-pas-et-la-voir-revenir.md'
ticketRef: '2.2 @ _bmad-output/initiative-sdr-lab/tickets/epic-spectre-en-direct'
test_mode: 'expand'
test_operation: 'create'
auto_validate: true
auto_heal_failures: true
max_healing_iterations: 3
use_mcp_healing: true
healing_rounds_used: 0
generatedTestFiles:
  - 'backend/tests/acceptance/test_sdr_recovery.py'
  - 'backend/tests/acceptance/serve_with_test_dongle.py'
  - 'backend/tests/acceptance/harness.py'
  - 'frontend/tests/acceptance/sdr-recovery.e2e.ts'
  - 'frontend/tests/acceptance/harness.ts'
inputDocuments:
  - '_bmad-output/arch-sdr-lab/contrat-interface.md'
  - '_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md'
  - '_bmad-output/ux-spectre/EXPERIENCE.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-spectre-en-direct/tickets/story-comprendre-pourquoi-la-sdr-ne-marche-pas-et-la-voir-revenir-result.md'
---

# Tests d'acceptation de la story 2.2

**Statut d'exécution : passed**, sur le code produit du commit `5b90089`, avec ces tests non commités. Résultats détaillés : [rapport de test](../test-report-e2-s2-5b90089/test-report-e2-s2-5b90089.md). Mode *expand* : le comportement était déjà construit.

| Suite | Résultat | Durée |
|---|---|---|
| API, toutes stories | 63 sur 63, dont 18 nouveaux ([sortie](../test-report-e2-s2-5b90089/raw/api.txt)) | 7 min 15 |
| Navigateur, toutes stories | 57 sur 57, dont 7 nouveaux ([sortie](../test-report-e2-s2-5b90089/raw/browser.txt)) | 2 min 35 |
| Navigateur, story 2.2 répétée 3 fois | 21 sur 21 ([sortie](../test-report-e2-s2-5b90089/raw/browser-repeat.txt)) | 1 min 42 |

## Couverture

`API` : backend entier, sur un pilote simulé. `E2E` : même chose, jusqu'à l'écran. P1, sauf `2.2-API-006` et `2.2-E2E-007` (P2).

| Ligne de Verification | Tests |
|---|---|
| E02-REQ-18, 21 : démarrage sans clé | `2.2-API-001`, `2.2-E2E-001` |
| E02-REQ-19 : message choisi | `2.2-API-001`, `2.2-E2E-002` |
| E02-REQ-19 : clé qui n'envoie plus rien | `2.2-API-002`, `2.2-E2E-005` |
| E02-REQ-20 : lecture qui échoue, puis clé qui se tait | `2.2-API-003` (les deux cas), `2.2-E2E-003` à `005` |
| E02-REQ-21 : page rechargée, même processus | `2.2-E2E-001` à `004` |
| E02-REQ-22 : fréquence, gain, palette, glissement | `2.2-E2E-001` à `005` ; glissement : `003`, `004` |
| E02-REQ-22 : commande HTTP | `2.2-API-001`, `2.2-API-004` |
| E02-REQ-23 : retour après absence, puis erreur | `2.2-API-005`, `2.2-E2E-002` à `006` |
| E02-REQ-23 : démarrage sans clé, puis clé branchée | `2.2-API-001`, `2.2-E2E-001` |
| E02-REQ-24 : 101,3 MHz et gain intermédiaire, deux fois | `2.2-API-005` (19,7 dB, quatre pannes), `2.2-E2E-006` (2,7 dB) |
| E02-REQ-25 : absence de 30 s, puis erreur | `2.2-API-007` ; changement de cause : `2.2-API-006` |
| Coupure au journal | `2.2-API-008` |
| E02-REQ-26 | `2.2-E2E-006` |
| Pertes | `2.2-API-009` |
| INV-4 | Suites complètes, sans SDR ni pilote, dans le conteneur de développement ; CI non lancée |
| INV-5 | `2.2-E2E-001` à `005` |

Ajout hors du tableau, d'après le contrat : `2.2-E2E-007`, une liaison perdue passe avant la cause de la SDR.

**Sans test automatisé :** les contrôles « sponsor sur le Pi » et la nouvelle commande `docker run` du README. Ils demandent la vraie clé.

## Pilote simulé

`serve_with_test_dongle.py` reçoit six commandes : `unplug`, `unplug silently`, `fail MESSAGE`, `mute`, `plug` et `lose COUNT`.

- Une clé rouverte a perdu ses réglages : l'application doit les appliquer de nouveau.
- Un seul programme peut tenir la clé. Une clé mal refermée donne `usb_claim_interface error -6`, comme avec le vrai pilote.
- Chaque essai d'ouverture est relevé : « un seul événement » se vérifie avec au moins 10 essais pendant les 30 s.
- `lose COUNT` déclare les pertes à la sortie de la source, car l'horloge ne peut pas en compter exactement 1 000. L'estimation des pertes reste couverte par `2.1-API-003`.

Dans `2.2-E2E-006`, la station change de place pendant l'absence : une ligne d'avant la panne se verrait à l'ancienne fréquence.

## Preuve que les tests détectent

26 défauts introduits un par un dans une copie du produit : 25 détectés ([script](../test-report-e2-s2-5b90089/raw/defects.py), [sortie](../test-report-e2-s2-5b90089/raw/defects.txt)).

- **Survivant :** `ui-drag-active`. Il retire une des trois protections contre le glissement ; les deux autres suffisent, donc rien ne change à l'écran.
- **Trou trouvé puis comblé :** au premier passage, `2.2-API-004` n'a pas détecté la suppression du refus des commandes. `2.2-API-001` vérifie maintenant ce refus au démarrage sans clé.

## Limites

- Le pilote simulé suit le contrat. Il ne prouve ni le comportement de `librtlsdr` à un vrai retrait, ni l'accès USB du conteneur après un rebranchement.
- Les tests ont été écrits après le code et réussissent depuis leur première exécution. Cette conversation n'a pas écrit le code produit.
- **CI :** les nouveaux tests ajoutent environ 4 min. Le job `acceptance` demande maintenant environ 10 min de tests, plus l'installation, pour une limite de 15 min.
- La stratégie de test de Murat ne couvre pas l'epic 2.

## Écarts avec le workflow

- Génération faite sans sous-agent, en suivant le style des tests existants. Les fragments de connaissance TEA et `checklist.md` n'ont pas été lus.

## Playwright Utils deviations

`frontend/tests/acceptance/sdr-recovery.e2e.ts:1: @seontechnologies/playwright-utils` n'est pas installé dans le projet.
