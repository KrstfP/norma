---
type: epic
title: "Radio FM"
parent: "initiative-sdr-lab"
covers: ["CAP-7"]
okrs: ["OKR-2"]
invariants: ["INV-2", "INV-3", "INV-4", "INV-5", "INV-7"]
sources: []
companions: ["_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md"]
after: []
refined: false
risk: high
---

# Radio FM

## Description

Dans un nouvel onglet, le sponsor écoute une station FM comme sur un poste de radio, et voit son nom et le texte qu'elle diffuse. Epic ajouté par le sponsor le 2026-12-29, absent du PRD ; il attend E02 : la réception depuis la SDR.

## Outcome

Le sponsor écoute une station FM dans son navigateur et lit ses informations RDS.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
|---|---|---|---|---|---|---|---|
| OKR-2 | Signaux identifiés | Aucune | 3 | 8, sur 3 bandes | 15, sur 5 bandes | Carnet : fréquence, type, gain utilisé | À définir |

## Invariants

- **INV-2 — Un seul mode actif :** SDR Lab shall exécuter un seul mode à la fois.
- **INV-3 — Réception seule :** SDR Lab shall recevoir des signaux sans jamais en émettre.
- **INV-4 — Indépendance du matériel :** SDR Lab shall fonctionner avec une source simulée ou un fichier IQ pour toute fonction qui n'exige pas de SDR.
- **INV-5 — Erreurs visibles :** IF la SDR est absente, en erreur ou débranchée en cours de session, THEN SDR Lab shall afficher la cause réelle dans l'interface.
- **INV-7 — Réseau local uniquement :** SDR Lab shall servir l'interface uniquement sur le réseau local, sans mot de passe.

## Done when

- Une station FM connue est audible dans le navigateur, servie par le Pi 3 avec la SDR.
- Le nom et le texte RDS d'une station qui les diffuse s'affichent dans l'onglet.
- Le code reste vérifiable en CI sans SDR ni pilote (INV-4).

## Boundaries

- Périmètre : un nouvel onglet. Son visuel principal ressemble à un poste de radio : fréquence, nom de la station, texte RDS. Un spectrogramme plus petit l'accompagne.
- Non-goal: émission (INV-3).
- Périmètre : son stéréo, option mono/stéréo, volume, bouton muet, basses et aigus.
- Non-goal: écoute aéronautique (E04).
- Non-goal: mixeur et égaliseur à plusieurs bandes.

## References

- parent — _bmad-output/initiative-sdr-lab/initiative-sdr-lab.md, section Capabilities
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md (AD-4, AD-11, décisions reportées)

## Notes

- Decision: 2026-12-29 — la radio FM est le prochain epic, dans un nouvel onglet (sponsor). Il veut un nouvel usage rapidement, et la FM est déjà reçue.
- Decision: 2026-12-29 — la station se choisit au clic sur le spectrogramme et à la saisie de la fréquence (sponsor).
- Decision: 2026-12-29 — son stéréo dès la première version (sponsor).
- Decision: 2026-12-29 — réglages des basses et des aigus dès la première version si possible, en plus du volume et du bouton muet (sponsor). Pas de mixeur ni d'égaliseur à plusieurs bandes.
- Decision: 2026-12-29 — une option permet de passer de stéréo à mono et inversement (sponsor). Elle règle le cas d'une station trop faible pour une stéréo propre ; aucun passage automatique n'est demandé.
- Open question: le Pi 3 tient-il la démodulation stéréo et le RDS sans trou en plus de l'affichage ? AD-11 limite la FFT à une partie du signal, le son demande tout le signal. À essayer en premier.
- Open question: transport du son vers le navigateur, reporté par l'architecture au lancement de E04 ; Winston. L'interface est servie en HTTP simple, ce qui prive le navigateur de certaines fonctions audio, comme AudioWorklet.
- Assumption: le RDS peut manquer alors que le son est audible, sur une station faible.
