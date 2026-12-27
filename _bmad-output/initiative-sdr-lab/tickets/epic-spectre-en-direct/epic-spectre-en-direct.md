---
type: epic
title: "Spectre en direct"
parent: "initiative-sdr-lab"
covers: ["CAP-1", "CAP-2"]
okrs: ["OKR-1", "OKR-2", "OKR-3", "OKR-4"]
invariants: ["INV-3", "INV-4", "INV-5", "INV-7"]
sources: ["_bmad-output/prd-sdr-lab/prd-sdr-lab.md"]
companions: ["_bmad-output/ux-spectre/EXPERIENCE.md", "_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md"]
after: []
refined: false
risk: high
---

# Spectre en direct

## Description

Sur le Pi 3, le sponsor observe la bande reçue par la SDR, change de bande et de gain, et voit l'état de la SDR. Epic E02 du PRD ; il attend E01 : le port de source IQ, l'écran Spectre et le verdict de l'essai sur le Pi 3.

## Outcome

Sur le Pi 3, le sponsor observe la bande reçue par la SDR, change de bande et de gain, et voit l'état de la SDR.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
|---|---|---|---|---|---|---|---|
| OKR-1 | Effet du gain | Aucune | Décrire l'effet d'un gain trop bas, correct et trop haut sur une station FM | Prédire l'effet avant de changer le gain, sur 3 bandes | Choisir du premier coup un gain adapté à une bande inconnue | Carnet d'observation du sponsor | À définir |
| OKR-2 | Signaux identifiés | Aucune | 3 | 8, sur 3 bandes | 15, sur 5 bandes | Carnet : fréquence, type, gain utilisé | À définir |
| OKR-3 | Affichage sans interruption | Aucune | 1 h (brief) | 4 h | 24 h | Journal de l'application sur le Pi 3 | À définir |
| OKR-4 | Échantillons perdus sur 1 h | Aucune | 1 % | 0,1 % | 0 | Compteur de l'application | À définir |

## Invariants

- **INV-3 — Réception seule :** SDR Lab shall recevoir des signaux sans jamais en émettre.
- **INV-4 — Indépendance du matériel :** SDR Lab shall fonctionner avec une source simulée ou un fichier IQ pour toute fonction qui n'exige pas de SDR.
- **INV-5 — Erreurs visibles :** IF la SDR est absente, en erreur ou débranchée en cours de session, THEN SDR Lab shall afficher la cause réelle dans l'interface.
- **INV-7 — Réseau local uniquement :** SDR Lab shall servir l'interface uniquement sur le réseau local, sans mot de passe.

## Done when

- Une station FM connue apparaît à la bonne fréquence sur le Pi 3.
- Une heure d'affichage sans interruption (OKR-3), avec 1 % d'échantillons perdus au plus (OKR-4).
- Débrancher la SDR affiche la cause réelle ; la rebrancher relance l'affichage (INV-5).
- Le sponsor décrit dans son carnet l'effet d'un gain trop bas, correct et trop haut (OKR-1).

## Boundaries

- Périmètre : bande par défaut dès l'ouverture, changement dans les limites de la SDR, état et erreurs de la SDR, alerte de saturation sur son signal, échantillons perdus affichés.
- Non-goal: enregistrement (E03).
- Non-goal: SoapySDR et HackRF Pro (AD-9).

## References

- parent — _bmad-output/initiative-sdr-lab/initiative-sdr-lab.md, section Capabilities
- prd — _bmad-output/prd-sdr-lab/prd-sdr-lab.md, section Epic map, E02
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md
- design — _bmad-output/ux-spectre/EXPERIENCE.md

## Notes

- Open question: limites de fréquence et valeurs de gain, quand le modèle de clé est relevé (OQ-3).
- Decision: 2026-12-27 — l'essai de E01 n'a prouvé que la réception et la FFT pendant une heure, sans navigateur. E02 reprend l'heure d'affichage avec un navigateur, la clé débranchée, et le relevé du processeur et de la mémoire. À vérifier tôt : c'est le critère d'arrêt technique du projet.
