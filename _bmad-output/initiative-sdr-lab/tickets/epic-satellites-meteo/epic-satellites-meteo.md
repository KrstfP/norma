---
type: epic
title: "Satellites météo"
parent: "initiative-sdr-lab"
covers: ["CAP-6"]
okrs: ["OKR-2"]
invariants: ["INV-2", "INV-3"]
sources: ["_bmad-output/prd-sdr-lab/prd-sdr-lab.md"]
companions: ["_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md"]
after: []
refined: false
risk: high
---

# Satellites météo

## Description

Le sponsor sait quand passe un satellite et sur quelle fréquence, puis récupère ses images. Epic E06 du PRD ; il attend E02 : la réception depuis la SDR.

## Outcome

Le sponsor sait quand passe un satellite et sur quelle fréquence, puis récupère ses images.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
|---|---|---|---|---|---|---|---|
| OKR-2 | Signaux identifiés | Aucune | 3 | 8, sur 3 bandes | 15, sur 5 bandes | Carnet : fréquence, type, gain utilisé | À définir |

## Invariants

- **INV-2 — Un seul mode actif :** SDR Lab shall exécuter un seul mode à la fois.
- **INV-3 — Réception seule :** SDR Lab shall recevoir des signaux sans jamais en émettre.

## Done when

- Une image d'un passage réel s'affiche.
- Les satellites reçus sont notés dans le carnet (OKR-2).

## Boundaries

- Non-goal: émission (INV-3).

## References

- parent — _bmad-output/initiative-sdr-lab/initiative-sdr-lab.md, section Capabilities
- prd — _bmad-output/prd-sdr-lab/prd-sdr-lab.md, section Epic map, E06
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md

## Notes

- Open question: OQ-4, satellites actifs en LRPT ; au lancement de l'epic.
- Open question: service de données orbitales et décodeur LRPT ; au lancement de l'epic.
