---
runScope: 'story'
runKey: 'story-sdr-lab--e8-s4'
testMode: 'red'
testEntry: 'bmad-tea-automate'
workflowType: 'testarch-atdd'
workflowStatus: 'completed'
stepsCompleted: ['step-01-preflight-and-context', 'step-02-generation-mode', 'step-03-test-strategy', 'step-04-generate-tests', 'step-04c-aggregate', 'step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-12-31'
storyId: '8.4'
storyKey: 'sdr-lab--e8-s4'
storyFile: '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/tickets/story-choisir-une-station-d-un-clic.md'
ticketRef: '8.4 @ _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm'
atddChecklistPath: '_bmad-output/test-artifacts/atdd/atdd-checklist-sdr-lab--e8-s4.md'
generatedTestFiles:
  - 'frontend/tests/acceptance/radio-click.e2e.ts'
  - 'frontend/tests/acceptance/harness.ts'
inputDocuments:
  - '_bmad-output/arch-sdr-lab/contrat-interface.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md'
unusable_criteria: 'halt'
unusableCriteria: []
---

# Tests d'acceptation de la story 8.4, avant le code

**Auteur :** Tess, 2026-12-31. **État :** 14 cas désactivés en attendant le code, plus un test de non-régression déjà actif. Tout se passe dans le navigateur : le backend ne change pas.

## Couverture de la story

Les identifiants sont précédés de `8.4-`.

| Ligne de la table Verification | Tests |
|---|---|
| E08-REQ-35, palette Viridis | `COMP-001` |
| E08-REQ-36, repère | `COMP-002`, `E2E-001` |
| E08-REQ-37, clic à 100,57 MHz | `COMP-003`, `E2E-001` |
| E08-REQ-37, clic sous 87,5 MHz | `E2E-002` |
| E08-REQ-38, deux bouts de l'échelle | `COMP-004` |
| E08-REQ-39, 40, aiguille et zone claire | `COMP-005`, `E2E-001` |
| E08-REQ-41, survol | `COMP-006` |
| E08-REQ-42, historique | `COMP-007` |
| E08-REQ-43, glissement | `COMP-008`, `COMP-009` |
| INV-4, suites sans SDR | CI |

| Règle du contrat ou de l'UX | Tests |
|---|---|
| Clic tremblant de 3 pixels au plus, bouton principal seulement | `COMP-009` |
| Ni clic ni lecture sans liaison ou sans SDR (deux cas) | `COMP-010` |
| Écran de 1280 × 720 sans défilement, 170 px de spectrogramme, axe en MHz | `COMP-011` |
| Onglet Spectre : un simple clic n'a aucun effet | `COMP-012`, déjà actif |

## Les tests ont-ils été essayés ?

| Essai | Résultat |
|---|---|
| Produit actuel | 14 échecs sur 14, éléments absents ; `COMP-012` réussi |
| Faux produit conforme, jetable, supprimé depuis | 15 sur 15, deux fois de suite |
| Faux produit avec un défaut, 17 variantes | 16 refusées. La dernière, sans arrondi dans l'échelle, est équivalente : l'application arrondit aussi avant l'envoi |
| Tests existants qui partagent le harnais (`screen`, `receiver`, `reading`, `palette`) | 39 sur 40. `1.4-COMP-001`, déjà connu comme instable, a échoué sous charge, puis réussi 5 fois sur 5 seul |

`COMP-009` a été corrigé pendant ces essais : il laissait passer un clic compté au relâchement au lieu de l'appui.

## À savoir pour Amelia

- Les noms accessibles et les règles du clic sont dans le contrat, section « Choix de la station au clic ».
- La tolérance de 3 pixels vient de Tess, pas du ticket. Le sponsor peut la changer dans le contrat.
- `MockBackend` sait maintenant jouer le mode radio (`stationHz`), une panne (`error`) et noter les stations demandées (`stations`).

## Limites

- Aucun essai avec la vraie clé ni une vraie station.
- L'aspect (couleurs, graduations de l'échelle, consigne) n'est pas testé : contrôle visuel du sponsor.
- Tess a écrit le faux produit dans la même conversation que les tests. Amelia code dans une autre session.

## Lancer les tests

```bash
cd frontend && npm run build && npx playwright test radio-click    # about 25 s, in sdrlab-browser-tests on the Pi
```

Quand le code existe, Tess retire uniquement les marqueurs `skip`, puis valide.
