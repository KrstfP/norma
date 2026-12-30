---
id: 4
type: story
title: "Choisir une station d'un clic"
parent: epic-radio-fm
covers: [E08-REQ-35, E08-REQ-36, E08-REQ-37, E08-REQ-38, E08-REQ-39, E08-REQ-40, E08-REQ-41, E08-REQ-42, E08-REQ-43]
okrs: []
invariants: [INV-4]
context: [_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md, _bmad-output/arch-sdr-lab/contrat-interface.md, _bmad-output/ux-spectre/EXPERIENCE.md]
after: [3]
refined: true
hitl: false
risk: low
---

# Choisir une station d'un clic

## Description

Le sponsor change de station d'un clic. SDR Lab est une application web personnelle : un Raspberry Pi 5 reçoit la radio avec une clé, la SDR, et le sponsor l'utilise depuis son navigateur. Dans l'onglet Radio, il doit pour l'instant connaître la fréquence et la saisir.

- **Petit spectrogramme :** il montre les signaux de la bande reçue, large de 2,4 MHz. Un repère encadre la station écoutée.
- **Échelle FM :** elle va de 87,5 à 108 MHz. Une aiguille montre la station, une zone claire montre la bande reçue.

## Requirements

- **E08-REQ-35 — Petit spectrogramme :** WHILE l'onglet Radio reçoit un signal, SDR Lab shall afficher le spectrogramme de la bande reçue, avec la palette choisie dans l'onglet Spectre.
- **E08-REQ-36 — Repère :** SDR Lab shall encadrer la station écoutée sur le spectrogramme.
- **E08-REQ-37 — Clic sur le spectrogramme :** WHEN le sponsor clique sur le spectrogramme, SDR Lab shall jouer la station au 0,1 MHz le plus proche du curseur.
- **E08-REQ-38 — Clic sur l'échelle FM :** WHEN le sponsor clique sur l'échelle FM, SDR Lab shall jouer la station au 0,1 MHz le plus proche du curseur.
- **E08-REQ-39 — Aiguille :** SDR Lab shall montrer la station active sur l'échelle FM par une aiguille.
- **E08-REQ-40 — Zone claire :** SDR Lab shall montrer la bande reçue sur l'échelle FM par une zone claire.
- **E08-REQ-41 — Survol :** WHILE le curseur survole le spectrogramme ou l'échelle FM, SDR Lab shall afficher la fréquence sous le curseur.
- **E08-REQ-42 — Historique :** WHEN la bande reçue change, SDR Lab shall décaler l'historique pour garder chaque signal à sa fréquence.
- **E08-REQ-43 — Pas de glissement :** WHEN le sponsor glisse le spectrogramme de l'onglet Radio, SDR Lab shall garder la bande en cours.

## Invariants & Boundaries

- Binding invariants: `INV-4` (indépendance du matériel)
- Must not change: dans l'onglet Spectre, glisser change la bande et un simple clic n'a aucun effet.
- Must not change: la saisie de la fréquence ; ses règles valent aussi pour le clic.

## Verification

« Station de test » : celle de la story 2.

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
|---|---|---|---|
| E08-REQ-35 | Palette Viridis choisie dans Spectre, puis Radio | Bande reçue en Viridis | Test dans un navigateur |
| E08-REQ-36 | Station de test à 100,6 MHz | Repère centré sur 100,6 MHz | Test dans un navigateur |
| E08-REQ-37 | Clic à 100,57 MHz sur le spectrogramme | Station 100,6 MHz jouée | Test dans un navigateur |
| E08-REQ-37 | Clic sous 87,5 MHz, bande reçue au bas de la FM | Station gardée ; message de la story 2 | Test dans un navigateur |
| E08-REQ-38 | Clic aux deux bouts de l'échelle | 87,5, puis 108,0 MHz | Test dans un navigateur |
| E08-REQ-39, 40 | Station dans la bande, puis hors de la bande | L'aiguille suit la station ; la zone claire bouge seulement la seconde fois | Test dans un navigateur |
| E08-REQ-41 | Survol du spectrogramme, puis de l'échelle | Fréquence sous le curseur | Test dans un navigateur |
| E08-REQ-42 | Changement de bande avec de l'historique | Chaque signal reste à sa fréquence ; partie inconnue noire | Test dans un navigateur |
| E08-REQ-43 | Glissement sur le spectrogramme | Bande inchangée | Test dans un navigateur |
| INV-4 | Toutes les suites, sans SDR ni pilote | Réussies | CI |

Verify: avec la station de test ou sur le Pi, cliquer un signal du spectrogramme : le repère s'y place et le son change. Cliquer à l'autre bout de l'échelle FM : la zone claire se déplace et une nouvelle station démarre.

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/epic-radio-fm.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#écran
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#choix-de-la-station
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html
- architecture — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md (AD-17)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md

## Notes

- Decision: 2026-12-30 (sponsor) — un glissement dans l'onglet Radio ne choisit aucune station ; seul un clic sans déplacement le fait.
