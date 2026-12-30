---
id: 3
type: story
title: "Reconnaître une station à son nom"
parent: epic-radio-fm
covers: [E08-REQ-29, E08-REQ-30, E08-REQ-31, E08-REQ-32, E08-REQ-33, E08-REQ-34]
okrs: [OKR-2]
invariants: [INV-4]
context: [_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md, _bmad-output/arch-sdr-lab/contrat-interface.md]
after: [1, 2]
refined: true
hitl: true
risk: medium
---

# Reconnaître une station à son nom

## Description

Le sponsor lit le nom de la station qu'il écoute et le texte qu'elle diffuse. SDR Lab est une application web personnelle : un Raspberry Pi 5 reçoit la radio avec une clé, la SDR, et le sponsor l'utilise depuis son navigateur. L'onglet Radio joue déjà une station, sans dire laquelle.

- **RDS :** beaucoup de stations FM diffusent leur nom et un court texte avec le son. L'afficheur les montre.
- **Sans RDS :** le son continue et l'afficheur indique qu'il attend le nom.
- **Preuve :** une heure de radio sur le Pi 5 mesure la charge de la chaîne complète.

Le sponsor note une station dans son carnet et lance l'heure d'essai.

## Requirements

- **E08-REQ-29 — Nom :** WHEN la station diffuse son nom RDS, SDR Lab shall l'afficher dans l'afficheur.
- **E08-REQ-30 — Texte :** WHEN la station diffuse un texte RDS, SDR Lab shall l'afficher sous le nom.
- **E08-REQ-31 — Changement de station :** WHEN la station change, SDR Lab shall effacer le nom et le texte de la précédente.
- **E08-REQ-32 — RDS absent :** WHILE aucun nom RDS n'est reçu, SDR Lab shall afficher « En attente du nom de la station… » sans arrêter le son.
- **E08-REQ-33 (OKR-2) — Station identifiée :** WHEN la story S3 se termine, le carnet du sponsor shall contenir au moins une station identifiée par son nom RDS, avec sa fréquence, son type et le gain utilisé.
- **E08-REQ-34 — Charge réelle :** WHEN une heure de radio avec RDS, SDR et navigateur se termine sur le Pi 5, le rapport d'essai shall donner le processeur, la mémoire, les échantillons perdus et les coupures.

## Invariants & Boundaries

- Binding invariants: `INV-4` (indépendance du matériel)
- Must not change: l'écoute, les réglages et la reprise de la story 2.
- Hors de cette story : les autres données RDS, comme l'heure ou les fréquences voisines.

## Verification

« Station de test » : celle de la story 2, avec un nom et un texte RDS choisis.

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
|---|---|---|---|
| E08-REQ-29 | Station de test nommée « SDR LAB » | « SDR LAB » dans l'afficheur | Test dans un navigateur |
| E08-REQ-29, 30 | Blocs RDS avec des erreurs | Aucun caractère faux affiché | Test du décodeur |
| E08-REQ-30 | Texte de 64 caractères, puis un nouveau texte | Premier texte entier, puis le second seul | Test dans un navigateur |
| E08-REQ-31 | Passage à une station sans RDS | Nom et texte effacés ; rien de l'ancienne station ne revient | Test dans un navigateur |
| E08-REQ-32 | Station sans RDS pendant 30 s | « En attente du nom de la station… » ; son sans coupure | Test dans un navigateur |
| E08-REQ-29, 30 | Station connue du sponsor | Son nom et son texte | Sponsor sur le Pi 5 |
| E08-REQ-33 | Carnet du sponsor | Une station avec nom RDS, fréquence, type et gain | Relecture du carnet |
| E08-REQ-34 | Une heure de radio, SDR et navigateur actifs, avec la valeur de `SDRLAB_FFTS_PER_LINE` choisie par l'essai | Processeur, mémoire, pertes et coupures relevés ; 1 % de pertes au plus | Sponsor sur le Pi 5, rapport de Tess |
| INV-4 | Toutes les suites, sans SDR ni pilote | Réussies | CI |

Verify: sur le Pi 5, écouter une station connue : son nom, puis son texte s'affichent. Changer de station : ils s'effacent. Laisser la radio une heure avec le navigateur au premier plan, puis lire le journal et les pertes.

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/epic-radio-fm.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#écran
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#états
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#parcours
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html
- architecture — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md (AD-15, AD-20)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md

## Notes

- Attend l'essai du Pi 5 (ticket 1) pour la valeur de `SDRLAB_FFTS_PER_LINE`.
- Si l'heure d'essai dépasse 1 % de pertes, la refaire avec 8 FFT par ligne, puis demander l'avis de Winston.
- Assumption: le RDS peut manquer alors que le son est audible, sur une station faible.
