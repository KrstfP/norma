---
type: initiative
title: "SDR Lab"
okrs: ["OKR-1", "OKR-2", "OKR-3", "OKR-4"]
sources: ["_bmad-output/prd-sdr-lab/prd-sdr-lab.md", "_bmad-output/brief-sdr-lab/brief-sdr-lab.md", "_bmad-output/cadrage/cadrage-sponsor.md", "_bmad-output/cadrage/decisions-sponsor.md"]
companions: ["_bmad-output/prd-sdr-lab/prd-sdr-lab.md", "_bmad-output/ux-spectre/EXPERIENCE.md", "_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md"]
risk: high
---

# SDR Lab

## Description

SDR Lab est une application web personnelle, servie par un Raspberry Pi 5 auquel la SDR est branchée. Le sponsor la construit pour comprendre ce qui se passe entre l'antenne et l'écran. Le POC couvre E01 à E03.

## Outcome

Le sponsor comprend l'effet du gain et identifie au moins 3 signaux, avec un outil qui affiche le spectre pendant une heure sans interruption.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Children |
|---|---|---|---|---|---|---|---|
| OKR-1 | Effet du gain | Aucune | Décrire l'effet d'un gain trop bas, correct et trop haut sur une station FM | Prédire l'effet avant de changer le gain, sur 3 bandes | Choisir du premier coup un gain adapté à une bande inconnue | Carnet d'observation du sponsor | E02 |
| OKR-2 | Signaux identifiés | Aucune | 3 | 8, sur 3 bandes | 15, sur 5 bandes | Carnet : fréquence, type, gain utilisé | E02, E04, E05, E06, E07, E08 |
| OKR-3 | Affichage sans interruption | Aucune | 1 h (brief) | 4 h | 24 h | Journal de l'application sur le Pi 5 | E01, E02 |
| OKR-4 | Échantillons perdus sur 1 h | Aucune | 1 % | 0,1 % | 0 | Compteur de l'application | E01, E02, E03 |

Contre-mesure de OKR-2 : nombre de signaux du carnet qui disparaissent quand on baisse le gain.

## Capabilities

| ID | Capability / Workstream | Owning Children | OKRs Moved |
|---|---|---|---|
| CAP-1 | Visualiser le spectre | E01, E02, E07 | OKR-1, OKR-2, OKR-3 |
| CAP-2 | Piloter la SDR | E02 | OKR-1, OKR-2, OKR-4 |
| CAP-3 | Enregistrer les IQ | E03 | OKR-4 |
| CAP-4 | Écouter la bande aéronautique | E04 | OKR-2 |
| CAP-5 | Suivre les avions | E05 | OKR-2 |
| CAP-6 | Recevoir les images météo | E06 | OKR-2 |
| CAP-7 | Écouter la radio FM et lire ses informations RDS | E08 | OKR-2 |

## Invariants

- **INV-1 — Disque jamais saturé :** IF l'espace libre du disque d'enregistrement est inférieur ou égal à la réserve configurée (20 Go par défaut), THEN SDR Lab shall arrêter l'enregistrement en conservant un fichier SigMF lisible.
- **INV-2 — Un seul mode actif :** SDR Lab shall exécuter un seul mode à la fois.
- **INV-3 — Réception seule :** SDR Lab shall recevoir des signaux sans jamais en émettre.
- **INV-4 — Indépendance du matériel :** SDR Lab shall fonctionner avec une source simulée ou un fichier IQ pour toute fonction qui n'exige pas de SDR.
- **INV-5 — Erreurs visibles :** IF la SDR est absente, en erreur ou débranchée en cours de session, THEN SDR Lab shall afficher la cause réelle dans l'interface.
- **INV-6 — Une bande par enregistrement :** IF le sponsor demande un changement de mode ou de bande pendant un enregistrement, THEN SDR Lab shall refuser ce changement.
- **INV-7 — Réseau local uniquement :** SDR Lab shall servir l'interface uniquement sur le réseau local, sans mot de passe.

## Done when

- Les sept critères de réussite du brief sont vérifiés sur le Raspberry Pi 5 avec la SDR branchée (POC, E01 à E03).
- L'affichage tient une heure sans interruption (OKR-3) avec 1 % d'échantillons perdus au plus (OKR-4).
- Le carnet du sponsor décrit l'effet d'un gain trop bas, correct et trop haut (OKR-1) et contient au moins 3 signaux identifiés (OKR-2).
- Après le POC, les vérifications de E04 à E08 passent sur des signaux réels.

## Boundaries

- Non-goal: toute émission radio.
- Non-goal: balayage plus large que la bande de la SDR.
- Non-goal: SDR branchée en USB sur le Mac.
- Non-goal: exposition de l'interface sur Internet.
- Critère d'arrêt technique : le Pi 5 ne tient pas une heure d'affichage continu, même à environ 1 MHz de bande.
- Critère d'arrêt d'intérêt : après cinq sessions d'observation, le sponsor n'a rien appris de nouveau.
- Touch point: pilote RTL-SDR — réception et réglages ; owner: E02.
- Touch point: disque externe — enregistrements SigMF ; owner: E03.
- Touch point: service de données orbitales — prévisions de passage ; owner: E06.

## References

- prd — _bmad-output/prd-sdr-lab/prd-sdr-lab.md, sections Epic map et Capabilities Matrix
- brief — _bmad-output/brief-sdr-lab/brief-sdr-lab.md, section Success criteria
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md
- design — _bmad-output/ux-spectre/EXPERIENCE.md
- décisions — _bmad-output/cadrage/decisions-sponsor.md

## Notes

- Decision: 2026-12-25 — les sept epics reprennent l'Epic map du PRD, dans son ordre ; seul E01 est découpé pour l'instant.
- Open question: OQ-2, cadre légal de l'écoute aéronautique ; le sponsor, avant E04.
- Decision: 2026-12-29 — OQ-3 réglée : clé Nooelec NESDR SMArt v5, tuner annoncé R820T par `rtl_test`, avec l'antenne télescopique fournie (sponsor).
- Decision: 2026-12-29 — E08, Radio FM, est ajouté et passe avant E03, à la demande du sponsor. L'ordre de E03 à E07 sera revu après son essai de réception à l'étage.
- Decision: 2026-12-29 — le Pi 5, attendu le 2026-12-31, remplace le Pi 3 (sponsor). Les essais déjà faits restent ceux du Pi 3.
- Source conflict: le PRD ne contient ni CAP-7 ni E08, et il nomme encore le Pi 3 ; il reste à mettre à jour.
- Open question: OQ-4, satellites actifs en LRPT ; au lancement de E06.
- Parked: OQ-5, usage des enregistrements ; le sponsor, après E03.
