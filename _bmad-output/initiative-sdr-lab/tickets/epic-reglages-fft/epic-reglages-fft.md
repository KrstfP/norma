---
type: epic
title: "Réglages de la FFT"
parent: "initiative-sdr-lab"
covers: ["CAP-1"]
okrs: ["OKR-2"]
invariants: ["INV-4"]
sources: ["_bmad-output/prd-sdr-lab/prd-sdr-lab.md"]
companions: ["_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md"]
after: []
refined: false
risk: low
---

# Réglages de la FFT

## Description

Le sponsor règle les paramètres de FFT depuis l'interface. Epic E07 du PRD ; il attend E02 : le spectre en direct.

## Outcome

Le sponsor règle les paramètres de FFT depuis l'interface.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
|---|---|---|---|---|---|---|---|
| OKR-2 | Signaux identifiés | Aucune | 3 | 8, sur 3 bandes | 15, sur 5 bandes | Carnet : fréquence, type, gain utilisé | À définir |

## Invariants

- **INV-4 — Indépendance du matériel :** SDR Lab shall fonctionner avec une source simulée ou un fichier IQ pour toute fonction qui n'exige pas de SDR.

## Done when

- Le spectre reflète le nouveau réglage de FFT.
- Le réglage aide à identifier des signaux notés dans le carnet (OKR-2).

## Boundaries

- Non-goal: mesure du SNR.

## References

- parent — _bmad-output/initiative-sdr-lab/initiative-sdr-lab.md, section Capabilities
- prd — _bmad-output/prd-sdr-lab/prd-sdr-lab.md, section Epic map, E07
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md

## Notes

- Open question: paramètres de FFT à exposer ; au lancement de l'epic.
