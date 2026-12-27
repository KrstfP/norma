---
title: "Changer de bande et de gain jusqu'à la saturation"
ticket: 2
status: done
interactive: true
review: "medium"
review_model: "sonnet"
baseline_revision: "3b7f6a11455456b3f7c3acc216d4d25c880573c3"
---

# Résultat de la story 2

Le sponsor change de bande et de gain sur la source simulée, jusqu'à la saturation. **Story terminée le 2026-12-27 :** les 54 tests d'acceptation des stories 1 et 2 réussissent dans la validation de Tess, faite dans une session séparée ([rapport](../../../../test-artifacts/test-report-e1-s2-025eab0/test-report-e1-s2-025eab0.md)). Le sponsor confirme que l'image Docker marche sur son Mac, accepte la story et a fusionné la pull request n° 2. Murat n'a pas rendu d'avis qualité. Le reste de ce document décrit l'état avant cette validation.

## Choix faits pendant le code

- **Contrat :** les réglages passent par `PATCH /api/receiver` ; l'état porte les limites de la source et la saturation ([contrat](../../../../arch-sdr-lab/contrat-interface.md)).
- **Ruling :** la saturation se mesure sur la dernière seconde et repart de zéro à chaque réglage. Une pointe isolée ne fait pas clignoter l'alerte. Si ce choix est mauvais : une saturation très brève passe inaperçue.
- **Ruling :** l'interface envoie au plus un réglage du même type toutes les 200 ms, et garde le dernier. Chaque réglage interrompt la ligne en cours ; envoyés sans pause, ils figeaient l'affichage. Si ce choix est mauvais : le gain suit le curseur par petits paliers.
- **Ruling :** quitter le champ Fréquence sans appuyer sur Entrée remet la fréquence active. Une fréquence non envoyée ne doit pas sembler active.
- **Ruling :** l'historique garde les niveaux de 30 secondes de lignes. Au retour sur une bande, les anciennes lignes réapparaissent, puisqu'elles sont connues.

## Verification & AC Proof

| ID | Implementation | Executed Test / Command | Observed Result |
|---|---|---|---|
| E01-REQ-11 | `frontend/src/components/FrequencyField.tsx`, `core/usecases/tune_receiver.py` | 1.2-API-001, COMP-001, COMP-002, E2E-001 | Réussis |
| E01-REQ-12 | `frontend/src/components/SignalView.tsx`, `signal/plot.ts` | COMP-003, courbe et spectrogramme | Réussis |
| E01-REQ-13 | `frontend/src/signal/drawing.ts`, `adapters/outbound/simulated/` | API-002, COMP-004, E2E-001 | Réussis |
| E01-REQ-14 | `core/usecases/tune_receiver.py`, `frontend/src/App.tsx` | API-003, COMP-005, COMP-010, COMP-011, E2E-001 | Réussis |
| E01-REQ-15 | `core/usecases/tune_receiver.py`, `frontend/src/components/Banner.tsx` | API-004, API-005, COMP-006, E2E-001 | Réussis |
| E01-REQ-16 | `adapters/outbound/simulated/` | API-006, API-007 | Réussis |
| E01-REQ-17 | `core/domain/saturation.py` | API-006, API-007, API-008, COMP-007, E2E-001 | Réussis |
| E01-REQ-05, E01-REQ-06 | `frontend/src/components/` | COMP-008, COMP-009 | Réussis |
| E01-REQ-08 | `adapters/inbound/web/origin.py` | API-009 | Réussi |
| AD-3 | `core/domain/receiver.py` | API-011, COMP-006 avec des pas inégaux | Réussis |
| AD-6 | `frontend/src/signal/useSetting.ts` | COMP-006, E2E-002 | Réussis |
| Journal et affichage continu | `frontend/src/signal/useSetting.ts` | API-010, E2E-003 | Réussis |
| INV-4 | `adapters/outbound/simulated/` | Tous les tests, sans SDR ni pilote | Réussi ici ; CI et image ARM64 `NOT VERIFIED` |
| Pi 3 | – | Charge du processeur (story 5) | `NOT VERIFIED` |

Suite complète sur le code final, le 2026-12-27 : 54 tests d'acceptation des stories 1 et 2 (29 par le réseau, 25 dans le navigateur), 47 tests unitaires du backend, 25 du frontend. Couverture de `core` : 99 %. Ruff, oxlint, types, build et `lint-imports` sans erreur. Horloge surveillée pendant les tests par le réseau et le début de ceux du navigateur : aucun saut.

Dix versions défectueuses du backend ont été soumises aux tests d'acceptation : neuf sont refusées. La dixième, qui garde la mesure de saturation après un réglage, respecte encore le délai de 2 s de la story ; un test unitaire la refuse.

## Review

Revue indépendante en lecture seule sur `sonnet`, niveau medium, sur tout le code et les tests. Trois constats, chacun reproduit par un test, puis corrigé :

1. Un curseur de gain en mouvement continu figeait l'affichage et pouvait noter une fausse coupure au journal.
2. Le message « Hors limites » se perdait si le refus suivait de près un changement accepté.
3. Un ancien message « Hors limites » revenait avec sa bande.

Écart accepté : un nombre de 5 000 chiffres envoyé directement au backend donne une erreur 400 au lieu de 422. L'interface ne peut pas l'envoyer.

Les corrections n'ont pas eu de seconde revue. Le contrat, les tests et le code viennent de la même conversation, à la demande du sponsor.
