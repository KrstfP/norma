---
runScope: 'story'
runKey: 'story-sdr-lab--e1-s4'
testMode: 'expand'
testEntry: 'bmad-tea-automate'
workflowStatus: 'completed'
stepsCompleted: ['step-01-preflight-and-context', 'step-02-identify-targets', 'step-03-generate-tests', 'step-03c-aggregate', 'step-04-validate-and-summarize']
lastStep: 'step-04-validate-and-summarize'
lastSaved: '2026-12-27'
storyId: '1.4'
storyKey: 'sdr-lab--e1-s4'
storyFile: '_bmad-output/initiative-sdr-lab/tickets/epic-spectre-sans-materiel/tickets/story-lire-un-signal-et-choisir-sa-palette.md'
ticketRef: '1.4 @ _bmad-output/initiative-sdr-lab/tickets/epic-spectre-sans-materiel'
test_mode: 'expand'
test_operation: 'create'
auto_validate: true
auto_heal_failures: true
max_healing_iterations: 3
use_mcp_healing: true
healing_rounds_used: 1
generatedTestFiles:
  - 'frontend/tests/acceptance/reading.e2e.ts'
  - 'frontend/tests/acceptance/palette.e2e.ts'
  - 'frontend/tests/acceptance/harness.ts'
inputDocuments:
  - '_bmad-output/arch-sdr-lab/contrat-interface.md'
  - '_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md'
  - '_bmad-output/ux-spectre/EXPERIENCE.md'
  - '_bmad-output/ux-spectre/mockups/key-spectre.html'
  - '_bmad-output/test-artifacts/test-design/test-design-epic-1.md'
---

# Tests d'acceptation de la story 1.4

**Statut d'exécution : passed**, sur le code du commit `9cff471`, avec ces tests non commités. Ce résumé n'est pas le rapport de validation de la story.

## Couverture

Tous les tests sont en P1, dans le navigateur. `E2E` : vrai backend et source simulée. `COMP` : backend simulé, qui envoie des lignes choisies.

| Ligne du tableau « Verification » | Tests |
|---|---|
| Porteuses, sur la courbe et le spectrogramme | `1.4-E2E-001` (deux tests) |
| Souris immobile, gain de 28 à 40 dB au clavier | `1.4-E2E-002` |
| Souris sur une ancienne ligne | `1.4-COMP-001` |
| Premier et dernier pixel | `1.4-COMP-003` |
| Glissement, puis bord noir | `1.4-COMP-004` |
| Souris hors du graphique, liaison coupée | `1.4-COMP-005`, `1.4-COMP-006` |
| Palette par défaut, valeur inconnue | `1.4-COMP-008` (deux tests) |
| Quatre palettes, historique sur deux bandes | `1.4-COMP-009` |
| Changement de palette pendant un survol | `1.4-E2E-003` |
| Viridis après rechargement | `1.4-COMP-010` |
| Palette désactivée | `1.4-COMP-011`, `1.4-COMP-012` |
| Journal : dix palettes, 10 s de survol | `1.4-E2E-004` |

Deux tests couvrent des exigences absentes du tableau : `1.4-COMP-002` (niveau le plus haut des points d'un pixel) et `1.4-COMP-007` (rien à lire avant la première connexion). `1.4-COMP-009` mesure aussi la recoloration de l'historique plein (600 lignes), en moins d'une seconde.

Le « test unitaire des couleurs » du tableau existe déjà, écrit par Amelia : `frontend/src/signal/palettes.test.ts`.

## Résultats

| Commande, dans `frontend/` | Résultat |
|---|---|
| `npx playwright test` | 43 réussis sur 43, dont 18 nouveaux |
| `npx playwright test reading palette --repeat-each=5` | 90 réussis sur 90 |
| `npm run lint`, `npx tsc -b` | Aucune erreur |

**Correction d'un test (1 cycle).** Au premier passage, trois tests échouaient avec 4 dB d'écart. Classe : donnée de test, `reading.e2e.ts`, fonction `pixelOf`. En nombres décimaux, 100,6 MHz tombait au pixel 959,999 au lieu de 960 : la souris visait le pixel voisin. Le calcul se fait maintenant en kHz entiers. Aucune valeur attendue ni tolérance n'a changé.

**Défauts introduits.** Douze défauts, un par un, dans une copie du produit : tous détectés par au moins un test. Ils portent sur le niveau, la fréquence, la mise à jour, le niveau inconnu, le texte coupé, la sortie de la souris, la liaison coupée, la largeur de la ligne, l'historique, la légende, la palette désactivée et le choix conservé. `1.4-E2E-004` (journal) n'a pas été soumis à cet essai.

## Choix de test

- **Couleurs attendues :** valeurs de Matplotlib (Inferno, Viridis) et du contrat (les deux autres), à six niveaux. Tolérance choisie par Tess : 2 sur 255 pour le spectrogramme, 16 pour la légende, dont un pixel couvre environ deux couleurs.
- **`harness.ts` :** ajout de la lecture du journal et de la recherche d'une ligne blanche.

## Limites

- Un pixel à côté de la porteuse, le niveau lu baisse déjà de 4 dB (-44 au lieu de -40 dBFS). Le ticket demande la valeur sur la porteuse ; ce n'est donc pas une anomalie.
- Le temps de recoloration est mesuré dans Chromium sans écran, dans le conteneur, pas sur le Mac.
- Rien ici ne prouve le comportement avec la vraie SDR ou le Raspberry Pi.
- CI et image Docker : non exécutées.
- La stratégie de test de Murat n'a pas encore de section pour la story 4.

## Playwright Utils deviations

`frontend/tests/acceptance/*.e2e.ts: @seontechnologies/playwright-utils` n'est pas installé dans le projet ; les tests suivent le style existant.

## Suite

1. Commit, puis validation : Tess relance les tests sur ce commit et écrit le rapport.
2. Contrôle visuel du sponsor sur son Mac (étape « Verify » du ticket).
