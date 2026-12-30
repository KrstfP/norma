---
id: 5
type: story
title: "Régler le son et le voir bouger"
parent: epic-radio-fm
covers: [E08-REQ-44, E08-REQ-45, E08-REQ-46, E08-REQ-47, E08-REQ-48, E08-REQ-49, E08-REQ-50, E08-REQ-51, E08-REQ-52, E08-REQ-53, E08-REQ-54, E08-REQ-55]
okrs: []
invariants: [INV-4]
context: [_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md, _bmad-output/arch-sdr-lab/contrat-interface.md]
after: [4]
refined: true
hitl: false
risk: low
---

# Régler le son et le voir bouger

## Description

Le sponsor règle le son à son goût et voit l'effet de chaque réglage. SDR Lab est une application web personnelle : un Raspberry Pi 5 reçoit la radio avec une clé, la SDR, et le sponsor l'utilise depuis son navigateur. L'onglet Radio n'a pour l'instant que le volume et le bouton muet.

- **Réglages :** graves, aigus et mono. Mono réduit le souffle d'une station faible.
- **Analyseur :** 28 barres montrent le son, des graves à gauche aux aigus à droite. Un trait montre les réglages.
- **Mémoire :** les réglages restent d'une session à l'autre.

## Requirements

- **E08-REQ-44 — Mono :** WHILE Mono est activé, SDR Lab shall jouer le mélange des deux voies sur chaque haut-parleur.
- **E08-REQ-45 — Témoin MONO :** WHILE Mono est activé, SDR Lab shall allumer le témoin MONO à la place de STEREO.
- **E08-REQ-46 — Graves :** WHEN le sponsor déplace Graves, SDR Lab shall changer le niveau des graves, de -10 à +10 dB par pas de 1.
- **E08-REQ-47 — Aigus :** WHEN le sponsor déplace Aigus, SDR Lab shall changer le niveau des aigus, de -10 à +10 dB par pas de 1.
- **E08-REQ-48 — Retour à zéro :** WHEN le sponsor double-clique sur Graves ou Aigus, SDR Lab shall remettre ce réglage à 0 dB.
- **E08-REQ-49 — Réglages conservés :** WHEN le sponsor rouvre l'interface dans le même navigateur, SDR Lab shall reprendre Volume, Graves, Aigus, Muet et Mono.
- **E08-REQ-50 — Analyseur :** WHILE du son est reçu, SDR Lab shall afficher son niveau sur 28 barres, de 40 Hz à 15 kHz.
- **E08-REQ-51 — Crêtes :** SDR Lab shall retenir la crête de chaque barre par un segment clair, qui redescend ensuite.
- **E08-REQ-52 — Point de mesure :** SDR Lab shall mesurer l'analyseur après Mono, Graves et Aigus, et avant Volume et Muet.
- **E08-REQ-53 — Sans son :** WHILE aucun son n'est reçu, SDR Lab shall afficher des barres vides.
- **E08-REQ-54 — Trait des réglages :** SDR Lab shall montrer les réglages Graves et Aigus par un trait sur l'analyseur, plat à 0 dB.
- **E08-REQ-55 — Écran entier :** SDR Lab shall afficher tout l'onglet Radio sans défilement à 1280 × 720.

## Invariants & Boundaries

- Binding invariants: `INV-4` (indépendance du matériel)
- Must not change: le backend envoie toujours les deux voies ; tous ces réglages agissent dans le navigateur (AD-19).
- Must not change: les réglages d'une page n'agissent pas sur une autre page déjà ouverte.
- Hors de cette story : mixeur, égaliseur à plusieurs bandes et passage automatique en mono.

## Verification

« Station de test » : celle de la story 2, avec des sons choisis.

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
|---|---|---|---|
| E08-REQ-44 | 1 kHz à gauche, 3 kHz à droite, Mono activé | Les deux sons au même niveau de chaque côté | Test dans un navigateur |
| E08-REQ-45 | Mono activé, puis désactivé, sur une station stéréo | MONO seul, puis STEREO seul | Test dans un navigateur |
| E08-REQ-46 | Son de 60 Hz, Graves à +10, puis à -10 dB | Niveau plus haut, puis plus bas ; un son de 1 kHz change de 1 dB au plus | Test dans un navigateur |
| E08-REQ-47 | Son de 12 kHz, Aigus à +10, puis à -10 dB | Niveau plus haut, puis plus bas ; un son de 1 kHz change de 1 dB au plus | Test dans un navigateur |
| E08-REQ-48 | Double-clic sur chaque réglage | 0 dB | Test dans un navigateur |
| E08-REQ-49 | Cinq réglages modifiés, puis page rechargée | Mêmes valeurs | Test dans un navigateur |
| E08-REQ-49 | Valeurs enregistrées illisibles | Valeurs de départ ; la page s'ouvre | Test négatif |
| E08-REQ-50 | Son de 100 Hz, puis de 10 kHz | Une barre haute à gauche, puis à droite | Test dans un navigateur |
| E08-REQ-51 | Son fort, puis faible | Le segment clair reste en haut, puis redescend | Test dans un navigateur |
| E08-REQ-52 | Muet, puis Volume à 0, puis Graves à +10 | Barres inchangées, inchangées, puis plus hautes à gauche | Test dans un navigateur |
| E08-REQ-53 | Clé débranchée, puis son bloqué par le navigateur | Barres vides | Test avec pilote simulé |
| E08-REQ-54 | Réglages à 0, puis Graves à +10 | Trait plat, puis relevé à gauche | Test dans un navigateur |
| E08-REQ-55 | Fenêtre de 1280 × 720 | Aucun défilement ; tout est visible | Test dans un navigateur |
| INV-4 | Toutes les suites, sans SDR ni pilote | Réussies | CI |

Verify: écouter une station et monter les graves : le trait se plie et les barres de gauche montent. Activer Muet : le son s'arrête, les barres bougent encore. Recharger la page : les réglages sont gardés.

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/epic-radio-fm.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#écran
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#réglages-du-son
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#témoins
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#analyseur-du-son
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html
- architecture — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md (AD-19)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md

## Notes

- Decision: 2026-12-30 (sponsor) — les graves agissent sous 200 Hz environ et les aigus au-dessus de 3 kHz environ. Le sponsor les ajuste à l'oreille sur le Pi.
