---
title: "UX de l'epic Radio FM"
template: ux-epic
label: "Epic UX Design"
version: 1.1.0
status: final
created: "2026-12-29"
updated: "2026-12-29"
companions: [EXPERIENCE.md, DESIGN.md]
sources:
  - ../epic-radio-fm.md
  - ../arch-epic-radio-fm/arch-epic-radio-fm.md
  - ../../../../ux-spectre/EXPERIENCE.md
---

# UX de l'epic Radio FM

## Context and inherited system

L'[epic Radio FM](../epic-radio-fm.md) ajoute un onglet pour écouter une station et lire son nom et son texte RDS (CAP-7). Il hérite de l'[onglet Spectre](../../../../ux-spectre/EXPERIENCE.md) et de l'[architecture de l'epic](../arch-epic-radio-fm/arch-epic-radio-fm.md). SDR Lab n'a pas de `DESIGN.md` général : [DESIGN.md](DESIGN.md) ne décrit que les ajouts.

## Screens and IA

| Écran | Accès | But | Couvre |
|---|---|---|---|
| Onglet Radio | Onglets, ou mode actif du backend | Choisir une station, l'écouter, la reconnaître | CAP-7, INV-2, INV-5 |

Aucun autre écran ni dialogue. Zones : [Écran](EXPERIENCE.md#écran). L'indépendance du matériel (INV-4) se vérifie par les tests, sans effet sur l'écran.

## Flows and journeys

Écouter une station et la reconnaître : [Parcours](EXPERIENCE.md#parcours).

## States and edge cases

Textes et effets exacts, dont le son bloqué par le navigateur : [États](EXPERIENCE.md#états).

## Component and visual deltas

| Élément | Comportement | Aspect |
|---|---|---|
| Échelle FM | [Choix de la station](EXPERIENCE.md#choix-de-la-station) | [DESIGN.md](DESIGN.md#components) |
| Analyseur du son | [Analyseur](EXPERIENCE.md#analyseur-du-son) | [DESIGN.md](DESIGN.md#components) |
| Témoins | [Témoins](EXPERIENCE.md#témoins) | [DESIGN.md](DESIGN.md#components) |
| Réglages du son | [Réglages](EXPERIENCE.md#réglages-du-son) | shadcn/ui |

## Microcopy and accessibility

L'interface tutoie et dit quoi faire : « Vérifie que la clé est branchée au Raspberry Pi. » Elle montre le message réel de la SDR, sans le reformuler.

L'échelle FM et le spectrogramme se règlent à la souris ; le champ Station donne le même résultat au clavier.

## Mockups and visual references

| Fichier | Rôle |
|---|---|
| [key-radio.html](mockups/key-radio.html) | Maquette retenue, avec ses états |
| [directions-radio.html](.working/directions-radio.html) | Historique : tuner hi-fi, autoradio, poste de table |
| [key-radio.html, croquis](.working/key-radio.html) | Historique : analyseur en barres ou en courbe |

Le sponsor a validé la maquette le 2026-12-29 : autoradio, analyseur en barres, échelle FM cliquable.

## System impact and deferred

| Sujet | Suite |
|---|---|
| Analyseur du son | Ajouter à AD-19 un `AnalyserNode` après les filtres et avant le volume (Winston) |
| Échelle FM cliquable | Ajouter ce geste à l'epic, qui ne cite que le clic sur le spectrogramme et la saisie (Sofia) |
| Contrat de l'onglet Spectre | Il nomme un onglet « Écoute » pour l'écoute aéronautique (E04) ; « Radio » s'y ajoute |

## Assumptions

Le sponsor a accepté les réglages proposés, en précisant qu'il connaît peu le sujet. Ces valeurs se revoient à l'oreille sur le Pi, sans changer le reste.

| Sujet | Hypothèse |
|---|---|
| Graves et aigus | -10 à +10 dB, au-dessous de 200 Hz et au-dessus de 3 kHz environ |
| Calage d'un clic | 0,1 MHz |
| Volume de départ | 60 sur 100 |
| Analyseur | 28 barres, de 40 Hz à 15 kHz, sur 60 dB ; à ajuster avec de vraies stations |
