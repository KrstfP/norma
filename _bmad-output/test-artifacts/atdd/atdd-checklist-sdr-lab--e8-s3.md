---
runScope: 'story'
runKey: 'story-sdr-lab--e8-s3'
testMode: 'red'
testEntry: 'bmad-tea-automate'
workflowType: 'testarch-atdd'
workflowStatus: 'completed'
stepsCompleted: ['step-01-preflight-and-context', 'step-02-generation-mode', 'step-03-test-strategy', 'step-04-generate-tests', 'step-04c-aggregate', 'step-05-validate-and-complete']
lastStep: 'step-05-validate-and-complete'
lastSaved: '2026-12-31'
storyId: '8.3'
storyKey: 'sdr-lab--e8-s3'
storyFile: '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/tickets/story-reconnaitre-une-station-a-son-nom.md'
ticketRef: '8.3 @ _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm'
atddChecklistPath: '_bmad-output/test-artifacts/atdd/atdd-checklist-sdr-lab--e8-s3.md'
generatedTestFiles:
  - 'backend/tests/acceptance/rds_signal.py'
  - 'backend/tests/acceptance/serve_with_test_station.py'
  - 'backend/tests/acceptance/harness.py'
  - 'backend/tests/acceptance/test_radio_rds.py'
  - 'frontend/tests/acceptance/radio-rds.e2e.ts'
inputDocuments:
  - '_bmad-output/arch-sdr-lab/contrat-interface.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/tickets/story-reconnaitre-une-station-a-son-nom-result.md'
  - '_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md'
unusable_criteria: 'halt'
unusableCriteria: []
test_mode: 'red'
test_operation: 'create'
auto_validate: true
auto_heal_failures: true
max_healing_iterations: 3
healing_rounds_used: 1
---

# Tests d'acceptation de la story 8.3, avant le code

**Auteur :** Tess, 2026-12-31. **État :** 30 cas écrits (22 pour le backend, 8 dans un navigateur), tous désactivés en attendant le code. Le RDS n'est pas encore codé.

## Couverture de la story

Les identifiants sont précédés de `8.3-`.

| Ligne de la table Verification | Tests |
|---|---|
| E08-REQ-29, « SDR LAB » dans l'afficheur | `API-001`, `E2E-001` |
| E08-REQ-29, 30, blocs avec des erreurs | `API-007`, `API-008`, `API-015` |
| E08-REQ-30, texte de 64 caractères, puis un nouveau | `API-002`, `E2E-002` |
| E08-REQ-31, station sans RDS | `API-010`, `E2E-003` |
| E08-REQ-32, 30 s sans RDS, son sans coupure | `E2E-004` |
| INV-4, suites sans SDR | CI |
| E08-REQ-29, 30, station connue du sponsor | Sponsor sur le Pi 5 |
| E08-REQ-33, carnet | Relecture du carnet |
| E08-REQ-34, une heure de radio | Sponsor sur le Pi 5, rapport de Tess |

| Règle du contrat ou décision du sponsor | Tests |
|---|---|
| Fin du texte, accents, code inconnu, espaces, contenu vide | `API-003`, `API-004` |
| Groupes 0B et 2B | `API-005` |
| Nom qui défile | `API-006` |
| Mauvaise réception, pertes, arrêt du RDS : rien ne s'efface | `API-009` |
| Bruit seul : ni nom ni texte | `API-011` |
| Même station redemandée, gain changé : rien ne s'efface | `API-012` |
| Retour à Spectre, clé absente ou en erreur | `API-013`, `API-014`, `E2E-006` |
| Refus de station, liaison perdue | `E2E-005`, `E2E-007` |

## Les tests ont-ils été essayés ?

| Essai | Résultat |
|---|---|
| Produit actuel, sans RDS | Backend : 22 échecs sur 22, nom et texte restent `null`. Navigateur : 8 échecs sur 8, éléments « Nom de la station » absents |
| Faux produit conforme, jetable, hors du dépôt | 22 sur 22 et 8 sur 8 |
| Faux produit avec un défaut, 18 dans le backend et 9 vus du navigateur | Tous refusés |
| Tests de la 8.2 avec la station de test modifiée | Backend : 41 réussis sur 41. Navigateur : 17 réussis sur 17 |

Deux corrections sont venues de ces essais : `API-015` a été ajouté, car un mélange de l'ancien et du nouveau nom passait ; `E2E-003` observe maintenant dès le changement de station.

**Signal RDS :** il est écrit d'après la norme. Un décodeur jetable, fait avec la matrice de contrôle et les syndromes publiés dans redsea, a lu 102 groupes sans autre erreur que celles demandées. Le programme redsea lui-même n'a pas été exécuté.

## À savoir pour Amelia

- **Station de test :** `rds JSON` envoie les champs de `rds_signal.Broadcast` (`name`, `text`, `version_b`, `text_flag`, `errors`, `forged`), `rds null` arrête le RDS, `plain HZ` ajoute une station sans RDS. Sans ces commandes, le signal de la 8.2 ne change pas.
- **Piège voulu :** la station envoie aussi des groupes 14A avec le nom d'un autre réseau, « AUTRE FM ». Il ne doit jamais s'afficher.
- **Texte changé sans prévenir :** `API-002` vérifie aussi une station qui n'inverse pas l'indicateur de nouveau texte.
- Les délais des tests ne sont pas des exigences : ils arrêtent seulement un test bloqué.

## Limites

- Aucun essai avec la vraie clé ni une vraie station.
- Lancer les tests un par un. À trois en parallèle, le Pi perd des échantillons et les textes longs n'arrivent plus à temps.
- **Pour Otto :** ces tests ajoutent environ 7 minutes au job `acceptance`, limité à 15. Durée actuelle du job non vérifiée.

## Lancer les tests

```bash
cd backend && uv run pytest tests/acceptance/test_radio_rds.py    # about 5 min on the Pi
cd frontend && npm run build && npx playwright test radio-rds     # about 2 min, in sdrlab-browser-tests on the Pi
```

Quand le code existe, Tess retire uniquement les marqueurs `skip`, puis valide.
