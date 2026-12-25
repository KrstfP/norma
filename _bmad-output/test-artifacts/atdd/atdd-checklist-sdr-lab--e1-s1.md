---
runScope: 'story'
runKey: 'story-sdr-lab--e1-s1'
testMode: 'red'
testEntry: 'bmad-tea-automate'
workflowType: 'testarch-atdd'
workflowStatus: 'completed'
stepsCompleted: ['step-01-preflight-and-context', 'step-02-generation-mode', 'step-03-test-strategy', 'step-04-generate-tests', 'step-04c-aggregate', 'step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-12-25'
storyId: '1.1'
storyKey: 'sdr-lab--e1-s1'
storyFile: '_bmad-output/initiative-sdr-lab/tickets/epic-spectre-sans-materiel/tickets/story-un-signal-simule-s-affiche-a-la-bonne-frequence.md'
ticketRef: '1.1 @ _bmad-output/initiative-sdr-lab/tickets/epic-spectre-sans-materiel'
atddChecklistPath: '_bmad-output/test-artifacts/atdd/atdd-checklist-sdr-lab--e1-s1.md'
generatedTestFiles:
  - 'backend/tests/acceptance/harness.py'
  - 'backend/tests/acceptance/serve_with_test_source.py'
  - 'backend/tests/acceptance/test_spectrum.py'
  - 'backend/tests/acceptance/test_origin.py'
  - 'backend/tests/acceptance/test_slow_browser.py'
  - 'backend/tests/acceptance/test_journal.py'
  - 'frontend/playwright.config.ts'
  - 'frontend/tests/acceptance/harness.ts'
  - 'frontend/tests/acceptance/screen.e2e.ts'
  - 'frontend/tests/acceptance/application.e2e.ts'
inputDocuments:
  - '_bmad-output/arch-sdr-lab/contrat-interface.md'
  - '_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md'
  - '_bmad-output/ux-spectre/EXPERIENCE.md'
  - '_bmad-output/test-artifacts/test-design/test-design-epic-1.md'
unusable_criteria: 'halt'
unusableCriteria: []
test_mode: 'red'
test_operation: 'create'
auto_validate: true
auto_heal_failures: true
max_healing_iterations: 3
use_mcp_healing: true
healing_rounds_used: 0
---

# Tests d'acceptation de la story 1, avant le code

**Auteur :** Tess, 2026-12-25. **État :** 26 tests écrits, tous désactivés en attendant le code. SDR Lab n'a pas été testé : il n'existe pas encore.

## Couverture de la story

| Ligne de la table Verification | Tests |
|---|---|
| E01-REQ-01, première ouverture et défilement | `API-003`, `COMP-001`, `COMP-002`, `E2E-001` |
| E01-REQ-02, 03, signal de référence reçu | `API-001`, `API-002` |
| E01-REQ-02, 03, signal de référence à l'écran | `COMP-002`, `COMP-003`, `E2E-001`, puis le sponsor (`E2E-006`) |
| E01-REQ-04, source simulée | `E2E-001` |
| E01-REQ-05, connexion en cours | `COMP-004` |
| E01-REQ-06, liaison perdue et reprise | `E2E-002`, `E2E-003` |
| E01-REQ-07, navigateur bloqué 30 s | `API-011` à `013` |
| E01-REQ-08, cinq refus et une acceptation | `API-004` à `007`, `API-010` ; `API-009` ; contrôle positif `API-008` |
| E01-REQ-09, coupure, reprise, fermeture | `API-014` à `016` |
| E01-REQ-10, 1 000 échantillons perdus | `API-017` |
| INV-4, CI sans SDR et image ARM64 | Otto : `E2E-004`, `E2E-005` |
| AD-2, import interdit | Amelia : `INT-001` |
| Limites de la story | `COMP-005`, `COMP-006` |

Les identifiants sont ceux de la [stratégie](../test-design/test-design-epic-1.md), précédés de `1.1-`.

## Les tests ont-ils été essayés ?

Oui, dans une copie jetable, sur un faux SDR Lab écrit pour l'occasion d'après le contrat. Il reste hors du dépôt pour ne pas orienter le code.

| Essai | Résultat |
|---|---|
| Sans produit | 26 échecs sur 26 : `No module named sdrlab` ou page absente |
| Faux produit conforme | 26 réussites sur 26, trois fois de suite, sans nouvelle tentative |
| Faux produit avec un défaut, 38 versions | Chaque version est refusée par un test visé, et chaque test en a refusé au moins une |

Sans produit, les tests échouent dès le démarrage. Ce sont les versions défectueuses qui montrent que chaque vérification fonctionne. Exemples : spectre inversé, niveau faux de 3 dB, 15 lignes par seconde, confirmation ignorée, heure locale notée comme UTC, échelle de couleurs automatique, page rechargée à la reprise.

## À savoir pour Amelia

- **Dépendances de développement :** `websockets` (essayé en 17.4) dans le groupe `dev` du backend ; `@playwright/test` 1.66.1 dans le frontend.
- **Journal :** `create_app` doit suffire à l'écrire sur la sortie standard, sans passer par `python -m sdrlab`. Sinon `API-014` à `017` ne le verront pas.
- **Identifiant de page :** le Pi est servi en HTTP simple. Le navigateur n'y fournit pas `crypto.randomUUID()`, alors qu'il le fournit sur `localhost`. Les tests `COMP` chargent donc la page sous un nom en HTTP et attrapent cette erreur.
- **Vitest :** les tests navigateur se terminent par `.e2e.ts` pour qu'il ne les ramasse pas.
- **Écran :** les noms, rôles et textes attendus sont dans la section Écran du [contrat](../../arch-sdr-lab/contrat-interface.md).

## Lancer les tests

```bash
cd backend && uv run pytest tests/acceptance                 # about 80 s
cd frontend && npm run build && npx playwright test          # about 30 s
```

Quand le code existe, Tess retire uniquement les marqueurs `skip`, puis valide. Avant cela, un job `acceptance` vert ne prouve rien : les tests y sont ignorés.

## Écarts avec le modèle de Murat

- 26 tests, et non un par critère : la stratégie approuvée fixe cette liste.
- Tests API en pytest, et non en TypeScript : la stratégie le prévoit. `tea-atdd-red-check` ne gère ni pytest ni un vrai navigateur ; les outils du projet ont servi à la place.
- `playwright-utils` n'est pas installé et n'est pas utilisé.
- Le relais qui gèle la liaison est en TypeScript, dans l'outillage Playwright, et non en Python.
