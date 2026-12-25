---
type: epic
title: "Enregistrement SigMF"
parent: "initiative-sdr-lab"
covers: ["CAP-3"]
okrs: ["OKR-4"]
invariants: ["INV-1", "INV-6"]
sources: ["_bmad-output/prd-sdr-lab/prd-sdr-lab.md"]
companions: ["_bmad-output/ux-spectre/EXPERIENCE.md", "_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md"]
after: []
refined: false
risk: medium
---

# Enregistrement SigMF

## Description

Le sponsor démarre et arrête un enregistrement IQ avec REC, et l'application sait le relire. Epic E03 du PRD ; il attend E02 : la réception depuis la SDR.

## Outcome

Le sponsor démarre et arrête un enregistrement IQ avec REC, et l'application sait le relire.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
|---|---|---|---|---|---|---|---|
| OKR-4 | Échantillons perdus sur 1 h | Aucune | 1 % | 0,1 % | 0 | Compteur de l'application | À définir |

## Invariants

- **INV-1 — Disque jamais saturé :** IF l'espace libre du disque d'enregistrement est inférieur ou égal à la réserve configurée (20 Go par défaut), THEN SDR Lab shall arrêter l'enregistrement en conservant un fichier SigMF lisible.
- **INV-6 — Une bande par enregistrement :** IF le sponsor demande un changement de mode ou de bande pendant un enregistrement, THEN SDR Lab shall refuser ce changement.

## Done when

- L'application relit au lancement un fichier enregistré avec REC.
- L'enregistrement s'arrête à la réserve de disque et le fichier reste lisible (INV-1).
- Un changement de bande pendant l'enregistrement est refusé (INV-6).
- Les pertes restent à 1 % au plus sur une heure d'enregistrement (OKR-4).

## Boundaries

- Périmètre : gain noté dans l'enregistrement, répertoire fixé par la configuration, taille du fichier en temps réel si possible.
- Non-goal: écran de relecture.
- Touch point: lecture SigMF — réutilise la source fichier ; owner: E01.

## References

- parent — _bmad-output/initiative-sdr-lab/initiative-sdr-lab.md, section Capabilities
- prd — _bmad-output/prd-sdr-lab/prd-sdr-lab.md, section Epic map, E03
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md
- design — _bmad-output/ux-spectre/EXPERIENCE.md

## Notes

- Open question: le Pi 3 alimente-t-il à la fois la clé et le disque externe ? Essai avec le disque branché.
