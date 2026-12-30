---
name: "SDR Lab : autoradio"
description: "Ajouts visuels de l'onglet Radio au thème sombre shadcn/ui de SDR Lab."
status: final
created: "2026-12-29"
updated: "2026-12-29"
colors:
  display-surface: '#030505'
  display-lit: '#5FF2D2'
  display-text: '#A3F7E4'
  display-label: '#7FB8AB'
  display-peak: '#D6FFF6'
  display-unlit: '#5FF2D212'
  display-band: '#5FF2D226'
  display-pointer: '#FFB347'
  control-surface: '#111716'
  on-lit: '#03201A'
typography:
  station-name: { fontFamily: 'ui-monospace, Menlo, monospace', fontSize: 38px, fontWeight: 600, letterSpacing: 0.12em }
  station-text: { fontFamily: 'ui-monospace, Menlo, monospace', fontSize: 17px }
  display-label: { fontFamily: 'ui-monospace, Menlo, monospace', fontSize: 12px }
rounded:
  display: 8px
  control: 5px
components:
  frequency-digits: { color: '{colors.display-lit}', unlit: '{colors.display-unlit}', height: 122px }
  sound-analyser: { bar: '{colors.display-lit}', unlit: '{colors.display-unlit}', peak: '{colors.display-peak}', tone-line: '{colors.display-pointer}' }
  fm-scale: { tick: '{colors.display-lit}', label: '{colors.display-label}', band: '{colors.display-band}', needle: '{colors.display-pointer}' }
  toggle-active: { background: '{colors.display-lit}', color: '{colors.on-lit}' }
---

# SDR Lab : autoradio

Ce fichier ne décrit que les ajouts de l'onglet Radio. Le reste vient du thème de l'application (`frontend/src/index.css`) et de shadcn/ui.

## Brand & Style

Un autoradio à afficheur fluorescent : chiffres à segments, noir profond, une seule couleur lumineuse. Direction choisie par le sponsor le 2026-12-29.

## Colors

- `{colors.display-lit}` : tout ce qui est allumé dans l'afficheur, les curseurs du son et les boutons actifs.
- `{colors.display-unlit}` : segments éteints, toujours visibles en fond.
- `{colors.display-pointer}` : position ou réglage, donc l'aiguille de l'échelle FM et le trait des graves et des aigus. Aucun autre usage.
- Les alertes gardent les couleurs de l'onglet Spectre.

## Typography

La fréquence est dessinée en SVG à sept segments, sans police à charger. Le nom et le texte RDS utilisent `{typography.station-name}` et `{typography.station-text}`. Les messages longs à la place du nom passent à 20 px.

## Layout & Spacing

L'afficheur prend la largeur disponible ; les réglages occupent 300 px à droite. L'analyseur remplit l'espace à droite des témoins. Le spectrogramme prend la hauteur restante, avec 170 px au moins.

## Components

- **Chiffres** (`frequency-digits`) : une décimale, premier chiffre éteint sous 100 MHz, halo léger.
- **Analyseur** (`sound-analyser`) : 28 barres de 16 segments, trait orange cerné de noir.
- **Échelle FM** (`fm-scale`) : une graduation tous les 0,5 MHz, un nombre tous les 2 MHz.
- **Boutons actifs** (`toggle-active`) : Muet et Mono activés, et « ▶ Écouter ».

## Do's and Don'ts

- Réserver cette couleur à l'onglet Radio ; l'onglet Spectre reste neutre.
- Ne pas colorer les barres selon le niveau : la couleur du niveau appartient au spectrogramme.
