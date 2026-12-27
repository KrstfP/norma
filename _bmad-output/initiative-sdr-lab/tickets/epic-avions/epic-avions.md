---
type: epic
title: "Avions"
parent: "initiative-sdr-lab"
covers: ["CAP-5"]
okrs: ["OKR-2"]
invariants: ["INV-2", "INV-3"]
sources: ["_bmad-output/prd-sdr-lab/prd-sdr-lab.md"]
companions: ["_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md"]
after: []
refined: false
risk: medium
---

# Avions

## Description

Le sponsor voit la position des avions captés par la SDR. Epic E05 du PRD ; il attend E02 : la réception depuis la SDR.

## Outcome

Le sponsor voit la position des avions captés par la SDR.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
|---|---|---|---|---|---|---|---|
| OKR-2 | Signaux identifiés | Aucune | 3 | 8, sur 3 bandes | 15, sur 5 bandes | Carnet : fréquence, type, gain utilisé | À définir |

## Invariants

- **INV-2 — Un seul mode actif :** SDR Lab shall exécuter un seul mode à la fois.
- **INV-3 — Réception seule :** SDR Lab shall recevoir des signaux sans jamais en émettre.

## Done when

- Un avion affiché correspond à un suivi public.
- Les avions captés sont notés dans le carnet (OKR-2).

## Boundaries

- Non-goal: avions non captés par la SDR.

## References

- parent — _bmad-output/initiative-sdr-lab/initiative-sdr-lab.md, section Capabilities
- prd — _bmad-output/prd-sdr-lab/prd-sdr-lab.md, section Epic map, E05
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md

## Notes

- Open question: décodeur ADS-B et son accès à la SDR ; au lancement de l'epic.
