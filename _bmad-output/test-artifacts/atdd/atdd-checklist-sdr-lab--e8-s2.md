---
runScope: 'story'
runKey: 'story-sdr-lab--e8-s2'
testMode: 'red'
testEntry: 'bmad-tea-automate'
workflowType: 'testarch-atdd'
workflowStatus: 'completed'
stepsCompleted: ['step-01-preflight-and-context', 'step-02-generation-mode', 'step-03-test-strategy', 'step-04-generate-tests', 'step-04c-aggregate', 'step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-12-30'
storyId: '8.2'
storyKey: 'sdr-lab--e8-s2'
storyFile: '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/tickets/story-ecouter-une-station-fm.md'
ticketRef: '8.2 @ _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm'
atddChecklistPath: '_bmad-output/test-artifacts/atdd/atdd-checklist-sdr-lab--e8-s2.md'
generatedTestFiles:
  - 'backend/tests/acceptance/serve_with_test_station.py'
  - 'backend/tests/acceptance/harness.py'
  - 'backend/tests/acceptance/test_radio_commands.py'
  - 'backend/tests/acceptance/test_radio_sound.py'
  - 'backend/tests/acceptance/test_radio_failures.py'
  - 'frontend/tests/acceptance/harness.ts'
  - 'frontend/tests/acceptance/radio.e2e.ts'
  - 'frontend/tests/acceptance/screen.e2e.ts'
inputDocuments:
  - '_bmad-output/arch-sdr-lab/contrat-interface.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md'
unusable_criteria: 'halt'
unusableCriteria: []
test_mode: 'red'
test_operation: 'create'
auto_validate: true
auto_heal_failures: true
max_healing_iterations: 3
---

# Tests d'acceptation de la story 8.2, avant le code

**Auteur :** Tess, 2026-12-30. **État :** 59 cas écrits (41 pour le backend, 18 dans un navigateur), tous désactivés en attendant le code. La radio n'a pas été testée : elle n'existe pas encore.

## Couverture de la story

Les identifiants sont précédés de `8.2-`.

| Ligne de la table Verification | Tests |
|---|---|
| E08-REQ-05, dernière station | `API-001`, `API-002`, `E2E-001` |
| E08-REQ-06, gauche et droite séparées de 20 dB | `API-020` à `API-023` |
| E08-REQ-07, deux pages | `API-003`, `E2E-002` |
| E08-REQ-08, 09, retour au spectre | `API-016`, `API-025`, `E2E-001` |
| E08-REQ-10, trois refus de la radio | `API-005` à `API-007`, `E2E-003` |
| E08-REQ-11, 12, saisie de la station | `API-008`, `E2E-004`, `E2E-005` |
| E08-REQ-13, bande gardée ou déplacée | `API-009`, `API-010` |
| E08-REQ-14, fréquence affichée | `E2E-001`, `E2E-004` ; premier chiffre éteint : sponsor |
| E08-REQ-15, témoin STEREO | `API-023`, `API-024`, `E2E-006` |
| E08-REQ-16 à 18, volume et muet | `E2E-007`, `E2E-008` |
| E08-REQ-19, son bloqué par le navigateur | `E2E-009` |
| E08-REQ-20, gain | `API-013`, `E2E-010` |
| E08-REQ-21, source, pertes, saturation | `E2E-011` |
| E08-REQ-22, 24, 25, clé absente ou en erreur | `API-028`, `API-030`, `API-031`, `E2E-012` |
| E08-REQ-23, 24, 25, backend arrêté ou liaison gelée | `E2E-013`, `E2E-014` |
| E08-REQ-26, reprise sans clic | `API-028`, `API-030`, `E2E-012`, `E2E-013` |
| E08-REQ-27, échantillons perdus | `API-026` |
| E08-REQ-28, page lente | `API-027` |
| INV-2, bande choisie par la radio seule | `API-011`, `API-012` |
| INV-3, aucune fonction d'émission | Revue de code |
| INV-4, suites sans SDR | CI |
| INV-7, origine du WebSocket du son | `API-015` |
| Contrat | `API-004`, `API-014`, `API-021`, `API-032`, `COMP-001` |

`COMP-001` attend les onglets Spectre et Radio. Il remplace `1.1-COMP-005`, qui exigeait « Spectre » seul.

## Les tests ont-ils été essayés ?

Oui, sur un faux produit jetable écrit d'après le contrat. Il reste hors du dépôt pour ne pas orienter le code.

| Essai | Résultat |
|---|---|
| Produit actuel, sans radio | 59 échecs sur 59 : `PUT /api/mode` et `/ws/audio` absents, pas d'onglet Radio |
| Faux produit conforme | 41 sur 41 pour le backend ; 17 sur 17 dans le navigateur, deux fois de suite |
| Faux backend avec un défaut, 20 versions | Toutes refusées par le test visé |
| Fausse page avec un défaut, 16 versions | Toutes refusées par le test visé |

Le faux produit n'a pas servi à essayer `COMP-001`, qui utilise la page seule.

Défauts essayés, par exemple : canaux inversés, séparation de 16 dB, trou de 10 ms, pilote gardé après une panne, bande déplacée à 1 Hz près, paquets récents jetés à la place des anciens, muet qui remet le volume à 0, `/ws/audio` laissé ouvert dans l'onglet Spectre.

## À savoir pour Amelia

- **Station de test :** `python tests/acceptance/serve_with_test_station.py PORT`, depuis `backend`. Elle démarre à 100 MHz, en stéréo. Commandes sur l'entrée standard : `station HZ`, `mono`, `stereo`, `skip`, `clip`, `unplug`, `fail`, `plug`.
- **HTTP simple :** les tests ouvrent la page sous `http://sdrlab.test`. Le navigateur n'y fournit ni `AudioWorklet` ni `crypto.randomUUID()`, comme sur le Pi.
- **Son :** tout doit passer par le `destination` d'un seul `AudioContext`. Les tests écoutent à cet endroit.
- **Son bloqué :** le navigateur sans écran ne bloque jamais le son. `E2E-009` imite donc le blocage : `resume()` reste en attente tant que personne n'a cliqué.
- **`MockBackend` :** son état contient maintenant `mode: "spectrum"` et `radio: null`.

## Limites

- Aucun essai n'utilise la vraie clé ni une vraie station. Le blocage du son est à voir une fois dans Chrome sur le Mac.
- Sur le Pi, `API-021` mesure le rythme réel. Lancé en parallèle d'autres suites, il peut échouer parce que le Pi ralentit (84 °C). Le lancer seul avant de conclure.
- Restent au sponsor : dix minutes d'écoute sans trou, débranchement de la clé, premier chiffre éteint.

## Lancer les tests

```bash
cd backend && uv run pytest tests/acceptance/test_radio_*.py    # about 160 s on the Pi
cd frontend && npm run build && npx playwright test radio       # about 60 s on the Pi
```

Quand le code existe, Tess retire uniquement les marqueurs `skip`, puis valide. Avant cela, un job `acceptance` vert ne prouve rien pour la radio.
