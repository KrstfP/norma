---
type: epic
title: "Écoute aéronautique"
parent: "initiative-sdr-lab"
covers: ["CAP-4"]
okrs: ["OKR-2"]
invariants: ["INV-2", "INV-3", "INV-7"]
sources: ["_bmad-output/prd-sdr-lab/prd-sdr-lab.md"]
companions: ["_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md"]
after: []
refined: false
risk: medium
---

# Écoute aéronautique

## Description

Le sponsor écoute avions et tour de contrôle à partir de fréquences mémorisées. Epic E04 du PRD ; il attend E02 : la réception depuis la SDR.

## Outcome

Le sponsor écoute avions et tour de contrôle à partir de fréquences mémorisées.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
|---|---|---|---|---|---|---|---|
| OKR-2 | Signaux identifiés | Aucune | 3 | 8, sur 3 bandes | 15, sur 5 bandes | Carnet : fréquence, type, gain utilisé | À définir |

## Invariants

- **INV-2 — Un seul mode actif :** SDR Lab shall exécuter un seul mode à la fois.
- **INV-3 — Réception seule :** SDR Lab shall recevoir des signaux sans jamais en émettre.
- **INV-7 — Réseau local uniquement :** SDR Lab shall servir l'interface uniquement sur le réseau local, sans mot de passe.

## Done when

- Une communication aéronautique est audible dans le navigateur.
- Les signaux identifiés à l'écoute sont notés dans le carnet (OKR-2).

## Boundaries

- Non-goal: émission (INV-3).

## References

- parent — _bmad-output/initiative-sdr-lab/initiative-sdr-lab.md, section Capabilities
- prd — _bmad-output/prd-sdr-lab/prd-sdr-lab.md, section Epic map, E04
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md

## Notes

- Open question: OQ-2, cadre légal de l'écoute aéronautique ; le sponsor, avant de lancer l'epic.
