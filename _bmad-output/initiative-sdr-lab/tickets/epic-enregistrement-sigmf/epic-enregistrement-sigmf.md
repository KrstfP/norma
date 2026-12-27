---
type: epic
title: "Enregistrement SigMF"
parent: "initiative-sdr-lab"
covers: ["CAP-3"]
okrs: ["OKR-4"]
invariants: ["INV-1", "INV-4", "INV-6"]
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
- **INV-4 — Indépendance du matériel :** SDR Lab shall fonctionner avec une source simulée ou un fichier IQ pour toute fonction qui n'exige pas de SDR.
- **INV-6 — Une bande par enregistrement :** IF le sponsor demande un changement de mode ou de bande pendant un enregistrement, THEN SDR Lab shall refuser ce changement.

## Requirements

Seule la lecture d'un fichier est écrite, reprise de E01. Les exigences de l'enregistrement viendront au découpage de l'epic.

- **E03-REQ-01 — Lecture d'un fichier :** WHEN SDR Lab démarre avec un fichier SigMF, SDR Lab shall afficher le spectre du fichier à la fréquence décrite par ses métadonnées, avec « Fichier : `{file_name}` ».
- **E03-REQ-02 — Boucle :** WHEN la lecture atteint la fin du fichier, SDR Lab shall la reprendre au début.
- **E03-REQ-03 — Réglages du fichier :** WHILE la source est un fichier, SDR Lab shall désactiver la fréquence et le gain.
- **E03-REQ-04 — Fichier illisible :** IF le fichier configuré est absent ou illisible, THEN SDR Lab shall afficher la cause réelle dans l'interface.

## Done when

- L'application relit au lancement un fichier enregistré avec REC.
- L'enregistrement s'arrête à la réserve de disque et le fichier reste lisible (INV-1).
- Un changement de bande pendant l'enregistrement est refusé (INV-6).
- Les pertes restent à 1 % au plus sur une heure d'enregistrement (OKR-4).

## Boundaries

- Périmètre : gain noté dans l'enregistrement, répertoire fixé par la configuration, taille du fichier en temps réel si possible.
- Périmètre : lecture d'un fichier SigMF choisi au lancement, en boucle, sans réglage de bande ni de gain.
- Non-goal: écran de relecture et choix du fichier depuis l'interface.

## References

- parent — _bmad-output/initiative-sdr-lab/initiative-sdr-lab.md, section Capabilities
- prd — _bmad-output/prd-sdr-lab/prd-sdr-lab.md, section Epic map, E03
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md
- design — _bmad-output/ux-spectre/EXPERIENCE.md

## Notes

- Open question: le Pi 3 alimente-t-il à la fois la clé et le disque externe ? Essai avec le disque branché.
- Decision: 2026-12-27 — E03 reprend de E01 la lecture d'un fichier IQ (story 1, encore en brouillon), à la demande du sponsor. Les stories de l'enregistrement restent à découper ; leur ordre avec la story 1 se décidera alors.
