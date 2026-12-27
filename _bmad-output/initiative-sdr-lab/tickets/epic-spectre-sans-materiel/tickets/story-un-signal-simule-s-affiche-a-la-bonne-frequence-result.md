---
title: "Un signal simulé s'affiche à la bonne fréquence"
ticket: 1
status: done
interactive: true
review: "medium"
review_model: "sonnet"
baseline_revision: "f8ab1de6789aa00e1c2595752a1194c74041bcd1"
---

# Résultat de la story 1

Le signal simulé s'affiche de bout en bout dans un navigateur. **Story terminée le 2026-12-27 :** les 26 tests d'acceptation de Tess réussissent ([rapport](../../../../test-artifacts/test-report-e1-s1-28434bc/test-report-e1-s1-28434bc.md)), la CI a réussi sur la pull request, image ARM64 comprise, et le sponsor confirme que l'application marche sur son Mac. Le reste de ce document décrit l'état avant cette validation.

## Choix faits pendant le code

- **Fenêtre Blackman-Harris**, validée par le sponsor le 2026-12-25. Chaque ligne est la moyenne en puissance de 8 FFT réparties sur 50 ms.
- **Ruling :** si la source ou le calcul échoue, l'application s'arrête avec le code 1 et le conteneur redémarre. Sans échantillons, rien d'autre ne fonctionne. Si ce choix est mauvais : l'écran affiche une coupure au lieu de la cause. E02 traitera les erreurs de la vraie SDR.
- **Ruling :** la durée d'une coupure se mesure avec une horloge qui ne saute pas. Le Pi 3 se met à l'heure par le réseau après le démarrage ; ce saut aurait donné une fausse coupure.
- **Ruling :** `radix-ui` reste en 1.9.1, car la 1.10.0 dépend d'un paquet qui n'est pas publié.

## Verification & AC Proof

Les tests `1.1-…` sont ceux de Tess, activés dans une copie jetable. Ses fichiers n'ont pas changé.

| ID | Implementation | Executed Test / Command | Observed Result |
|---|---|---|---|
| E01-REQ-01 | `core/domain/spectrum.py`, `frontend/src/App.tsx` | API-003, COMP-001, COMP-002, E2E-001 | Réussis |
| E01-REQ-02 | `core/domain/spectrum.py`, `frontend/src/signal/axis.ts` | API-001, API-002, COMP-002, UNIT-003 | Réussis |
| E01-REQ-03 | `core/domain/spectrum.py`, `frontend/src/signal/drawing.ts` | API-001, API-002, COMP-003, UNIT-001, UNIT-002, UNIT-004 | Réussis |
| E01-REQ-04 | `frontend/src/components/Banner.tsx` | E2E-001 | Réussi |
| E01-REQ-05 | `frontend/src/signal/link.ts` | COMP-004 | Réussi |
| E01-REQ-06 | `frontend/src/signal/link.ts` | E2E-002, E2E-003 | Réussis |
| E01-REQ-07 | `adapters/inbound/web/displays.py`, `core/usecases/observe_spectrum.py` | API-011, API-012, API-013 | API-011 et 013 réussis ; **API-012 à refaire**, voir ci-dessous |
| E01-REQ-08 | `adapters/inbound/web/origin.py` | API-004 à API-010 | Réussis |
| E01-REQ-09 | `core/usecases/follow_displays.py` | API-014, API-015, API-016 | Réussis |
| E01-REQ-10 | `core/usecases/observe_spectrum.py` | API-017 | Réussi |
| INV-4 | `adapters/outbound/simulated/` | Tous les tests, sans SDR ni pilote | Réussi ici ; CI et image ARM64 `NOT VERIFIED` |
| INV-7 | `adapters/inbound/web/origin.py` | API-004 à API-010 | Réussis |
| AD-2 | `backend/pyproject.toml` | INT-001, `lint-imports` | Réussis |
| OKR-3, OKR-4 | Journal | Essai d'une heure sur le Pi (story 5) | `NOT VERIFIED` |

Autres contrôles sur le code final : 36 tests unitaires du backend, 9 du frontend, couverture de `core` à 98,7 %, Ruff, oxlint, types et build sans erreur.

**API-012 :** réussi quatre fois avant la dernière correction. Sur le code final, il échoue à chaque passage parce que l'horloge du conteneur saute de plusieurs minutes, sans doute quand le Mac se met en veille. Le trou mesuré égale le saut d'horloge. Dans une copie où le test mesure les trous avec une horloge stable, il réussit. À refaire sur une machine qui reste éveillée, ou en CI.

## Review

Revue indépendante en lecture seule sur `sonnet`, niveau medium. Elle a couvert tous les fichiers du backend et du frontend, sauf les tests de Tess. Aucun constat rejeté. Les quatre constats sont corrigés :

1. Le serveur de développement Vite ne pouvait pas joindre le backend.
2. `SDRLAB_FFTS_PER_LINE=59`, la valeur prévue par AD-11 pour couvrir tout le signal, arrêtait l'application.
3. Une panne donnait le code de sortie 0.
4. Les pertes comptées juste avant un arrêt n'allaient pas au journal.

La correction de l'horloge et celle de ces constats n'ont pas eu de seconde revue.
