---
title: "Onglet Spectre"
template: ux-quick
label: "Quick UX Spec"
version: 1.0.0
status: final
created: "2026-12-25"
updated: "2026-12-25"
companions: [EXPERIENCE.md]
sources:
  - ../prd-sdr-lab/prd-sdr-lab.md
  - ../brief-sdr-lab/brief-sdr-lab.md
  - ../cadrage/cadrage-sponsor.md
  - ../cadrage/decisions-sponsor.md
---

# Onglet Spectre

## Table of Contents

- [Goal and surfaces](#goal-and-surfaces)
- [Key flow](#key-flow)
- [States and microcopy](#states-and-microcopy)
- [Visual direction and mockups](#visual-direction-and-mockups)
- [Open questions](#open-questions)

## Goal and surfaces

Un seul écran, sur Mac, pour observer une bande et comprendre l'effet du gain. Il couvre E01 et E02 du [PRD](../prd-sdr-lab/prd-sdr-lab.md) ; la place de REC (E03) est réservée. Le contrat détaillé est dans [EXPERIENCE.md](EXPERIENCE.md).

Mise en page choisie par le sponsor : réglages dans un bandeau en haut, courbe et spectrogramme sur toute la largeur.

## Key flow

Ouvrir la bande FM, reconnaître une station, monter le gain jusqu'à la saturation, puis le baisser et voir disparaître les faux signaux. Détail : [Parcours](EXPERIENCE.md#parcours).

## States and microcopy

États et textes exacts : [États](EXPERIENCE.md#états).

## Visual direction and mockups

Fond sombre et interface neutre : la couleur est réservée au spectrogramme et aux alertes.

Maquette interactive : [key-spectre.html](mockups/key-spectre.html). Elle compare les quatre palettes ; [EXPERIENCE.md](EXPERIENCE.md) prévaut en cas d'écart.

Le sponsor a validé le sélecteur de palette et shadcn/ui, sous réserve de l'avis de l'architecte.

## Open questions

| Question | Qui tranche | Quand |
|---|---|---|
| shadcn/ui convient-il à l'architecture (OQ-1) ? Le sponsor l'a validé côté UX | L'architecte | Avant la première interface construite |
| Ajouter au PRD (E01) le sélecteur de palette, et la fréquence et le gain réglables sur la source simulée | Le PM | Avant le découpage de E01 |
| Limites de fréquence et valeurs de gain de la clé (OQ-3) | Le sponsor | Avant l'essai sur le Pi |

Hypothèses restantes, dont le fond sombre et l'interface neutre : non bloquantes, à revoir sur le premier écran construit. Liste : [Hypothèses](EXPERIENCE.md#hypothèses).
