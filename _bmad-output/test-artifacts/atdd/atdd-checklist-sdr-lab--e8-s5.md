---
runScope: 'story'
runKey: 'story-sdr-lab--e8-s5'
testMode: 'red'
testEntry: 'bmad-tea-automate'
workflowType: 'testarch-atdd'
workflowStatus: 'completed'
stepsCompleted: ['step-01-preflight-and-context', 'step-02-generation-mode', 'step-03-test-strategy', 'step-04-generate-tests', 'step-04c-aggregate', 'step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2027-01-01'
storyId: '8.5'
storyKey: 'sdr-lab--e8-s5'
storyFile: '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/tickets/story-regler-le-son-et-le-voir-bouger.md'
ticketRef: '8.5 @ _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm'
atddChecklistPath: '_bmad-output/test-artifacts/atdd/atdd-checklist-sdr-lab--e8-s5.md'
generatedTestFiles:
  - 'frontend/tests/acceptance/radio-sound.e2e.ts'
  - 'frontend/tests/acceptance/sound.ts'
  - 'frontend/tests/acceptance/harness.ts'
  - 'frontend/tests/acceptance/radio.e2e.ts'
inputDocuments:
  - '_bmad-output/arch-sdr-lab/contrat-interface.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html'
unusable_criteria: 'halt'
unusableCriteria: []
---

# Tests d'acceptation de la story 8.5, avant le code

**Auteur :** Tess, 2027-01-01. **État :** 22 cas désactivés en attendant le code. Tout se passe dans le navigateur : le backend ne change pas.

## Couverture de la story

Les identifiants sont précédés de `8.5-`.

| Ligne de la table Verification | Tests |
|---|---|
| E08-REQ-44, Mono | `COMP-001`, `E2E-001` |
| E08-REQ-45, témoin MONO | `COMP-002`, `E2E-001` |
| E08-REQ-46, graves | `COMP-003` |
| E08-REQ-47, aigus | `COMP-004` |
| E08-REQ-48, double-clic | `COMP-005` |
| E08-REQ-49, page rechargée | `COMP-006` |
| E08-REQ-49, valeurs illisibles | `COMP-007` (cinq cas) |
| E08-REQ-50, barres | `COMP-009`, `E2E-001` |
| E08-REQ-51, crêtes | `COMP-010` |
| E08-REQ-52, point de mesure | `COMP-011` |
| E08-REQ-53, clé débranchée, son bloqué | `E2E-001`, `COMP-012`, `COMP-013` |
| E08-REQ-54, trait | `COMP-014` |
| E08-REQ-55, écran entier | `COMP-015` |
| INV-4, suites sans SDR | CI |

| Règle du contrat | Tests |
|---|---|
| Une page déjà ouverte garde ses réglages | `COMP-008` |
| Réglages du son actifs et témoins éteints, sans liaison ou sans SDR (deux cas) | `COMP-016` |

## Les tests ont-ils été essayés ?

| Essai | Résultat |
|---|---|
| Produit actuel | 22 échecs sur 22, éléments absents |
| Faux produit conforme, jetable, hors du dépôt | 22 sur 22, deux fois de suite |
| Faux produit avec un défaut, 22 variantes | 22 refusées |
| Tests existants des six fichiers qui partagent les outils modifiés (`radio`, `radio-click`, `palette`, `reading`, `receiver`, `screen`), un par un | 72 sur 72. Lancés en deux groupes parallèles, 7 avaient échoué par surcharge du Pi |

`COMP-010` a été corrigé pendant ces essais : le trait des réglages pouvait cacher la crête. Le son joué est maintenant plus fort.

## À savoir pour Amelia

- Les noms accessibles, la clé de mémoire et la géométrie de l'analyseur sont dans le contrat, section « Réglages et analyseur du son ».
- « Plus haut » et « plus bas » valent 3 dB au moins dans les tests. « Environ 27 dB par seconde » accepte de 18 à 40.
- La descente des crêtes doit suivre le temps écoulé, pas le nombre d'images : le navigateur des tests dessine irrégulièrement.
- Le coût du dessin compte. L'anomalie `e8-s4-94e05ff-A1` montre que `8.3-E2E-002` échoue déjà dans la campagne complète sur le Pi.
- `MockBackend` sait maintenant jouer des sons (`play`) et diffuser en stéréo (`stereo`). `sound.ts` mesure les haut-parleurs et lit l'analyseur. Deux outils y viennent de `radio.e2e.ts`, sans changement.

## Limites

- La mesure après Mono n'est pas testée séparément : un `AnalyserNode` mélange déjà les deux voies.
- L'étendue de 60 dB, les repères de fréquence et le contour noir du trait ne sont pas testés : contrôle visuel.
- Aucun essai avec la vraie clé, ni à l'oreille.
- Tess a écrit le faux produit dans la même conversation que les tests. Amelia code dans une autre session.

## Lancer les tests

```bash
cd frontend && npm run build && npx playwright test radio-sound    # about 1 min, in sdrlab-browser-tests on the Pi
```

Quand le code existe, Tess retire uniquement les marqueurs `skip`, puis valide.
