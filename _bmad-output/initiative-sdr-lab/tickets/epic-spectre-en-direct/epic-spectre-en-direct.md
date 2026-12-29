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
status: done
refined: true
risk: high
---

# Spectre en direct

## Description

Sur le Pi 3, le sponsor observe la bande reçue par la SDR, change de bande et de gain, et voit l'état de la SDR. Epic E02 du PRD. Il reprend l'écran Spectre et le port de source IQ de E01, terminé le 2026-12-27, et remplace la source simulée par la clé RTL-SDR.

## Outcome

Sur le Pi 3, le sponsor observe la bande reçue par la SDR, change de bande et de gain, et voit l'état de la SDR.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
|---|---|---|---|---|---|---|---|
| OKR-1 | Effet du gain | Aucune | Décrire l'effet d'un gain trop bas, correct et trop haut sur une station FM | Prédire l'effet avant de changer le gain, sur 3 bandes | Choisir du premier coup un gain adapté à une bande inconnue | Carnet d'observation du sponsor | S1 |
| OKR-2 | Signaux identifiés | Aucune | 3 | 8, sur 3 bandes | 15, sur 5 bandes | Carnet : fréquence, type, gain utilisé | S1 |
| OKR-3 | Affichage sans interruption | Aucune | 1 h (brief) | 4 h | 24 h | Journal de l'application sur le Pi 3 | S1 |
| OKR-4 | Échantillons perdus sur 1 h | Aucune | 1 % | 0,1 % | 0 | Compteur de l'application | S1 |

## Invariants

- **INV-3 — Réception seule :** SDR Lab shall recevoir des signaux sans jamais en émettre.
- **INV-4 — Indépendance du matériel :** SDR Lab shall fonctionner avec une source simulée ou un fichier IQ pour toute fonction qui n'exige pas de SDR.
- **INV-5 — Erreurs visibles :** IF la SDR est absente, en erreur ou débranchée en cours de session, THEN SDR Lab shall afficher la cause réelle dans l'interface.
- **INV-7 — Réseau local uniquement :** SDR Lab shall servir l'interface uniquement sur le réseau local, sans mot de passe.

## Requirements

**Réception (story 1)**

- **E02-REQ-01 — Ouverture :** WHEN le sponsor ouvre l'interface avec la SDR branchée au Pi 3, SDR Lab shall afficher sans réglage la courbe de spectre et le spectrogramme de la bande reçue autour de 100 MHz.
- **E02-REQ-02 — Bonne fréquence :** SDR Lab shall afficher une station FM connue à sa fréquence, à 0,05 MHz près.
- **E02-REQ-03 — SDR détectée :** WHILE SDR Lab reçoit des échantillons de la SDR, SDR Lab shall afficher « SDR détectée ».
- **E02-REQ-04 — Gain au démarrage :** WHEN l'application démarre avec la SDR, SDR Lab shall régler la SDR sur le plus bas des gains qu'elle accepte.
- **E02-REQ-05 — Pertes à l'écran :** SDR Lab shall afficher « Échantillons perdus : `{count}` », où `{count}` est le total depuis le démarrage de l'application.
- **E02-REQ-06 — Pertes de la SDR :** WHEN des échantillons manquent entre la SDR et l'application, SDR Lab shall ajouter leur nombre estimé au total affiché et au journal.
- **E02-REQ-07 (OKR-3, OKR-4) — Essai d'une heure :** WHEN l'essai d'une heure à 2,4 Méch/s se termine sur le Pi 3 avec la SDR et un navigateur connecté, le rapport d'essai shall donner les coupures d'affichage, le taux d'échantillons perdus, le processeur et la mémoire.
- **E02-REQ-08 — Essai réduit :** IF l'essai dépasse 1 % de pertes ou coupe l'affichage, THEN l'essai shall être refait à environ 1 Méch/s.

**Réglages (story 1)**

- **E02-REQ-09 — Bande :** WHEN le sponsor demande une fréquence dans les limites de la SDR, SDR Lab shall centrer la réception de la SDR sur cette fréquence.
- **E02-REQ-10 — Hors limites :** IF la fréquence demandée dépasse les limites de la SDR, THEN SDR Lab shall garder l'ancienne fréquence et afficher « Hors limites : la SDR couvre `{min}` à `{max}` MHz. » avec les limites de la SDR.
- **E02-REQ-11 — Gain :** WHEN le sponsor déplace le curseur de gain, SDR Lab shall appliquer à la SDR une des valeurs qu'elle accepte.
- **E02-REQ-12 — Réglage actif :** SDR Lab shall afficher la fréquence et le gain réellement actifs sur la SDR.
- **E02-REQ-13 — Transition :** WHEN un réglage change, SDR Lab shall écarter les échantillons dont la fréquence ou le gain est incertain.
- **E02-REQ-14 — Réglage refusé :** IF la SDR refuse un réglage, THEN SDR Lab shall garder le réglage précédent et afficher le message réel de la SDR.
- **E02-REQ-15 — Saturation :** WHILE le signal brut de la SDR sature, SDR Lab shall afficher « Saturation : baisse le gain. Certains signaux affichés peuvent être faux. »
- **E02-REQ-16 (OKR-1) — Effet du gain :** WHEN la story 1 se termine, le carnet du sponsor shall décrire l'effet d'un gain trop bas, correct et trop haut sur une station FM.
- **E02-REQ-17 (OKR-2) — Signaux identifiés :** WHEN la story 1 se termine, le carnet du sponsor shall contenir au moins 3 signaux, chacun avec sa fréquence, son type, le gain utilisé et sa présence ou non après une baisse du gain.

**Erreurs et reprise (story 2)**

- **E02-REQ-18 — SDR absente :** IF aucune SDR n'est détectée, THEN SDR Lab shall afficher « SDR not found », puis « Vérifie que la clé est branchée au Raspberry Pi. » à la place du graphique.
- **E02-REQ-19 — SDR en erreur :** IF la SDR est présente mais ne fonctionne pas, THEN SDR Lab shall afficher le message réel de la SDR, sans reformulation, à la place du graphique.
- **E02-REQ-20 — SDR débranchée :** IF la SDR est débranchée en cours de session, THEN SDR Lab shall afficher l'état absent ou en erreur en moins de 5 s.
- **E02-REQ-21 — Interface disponible :** WHILE la SDR est absente ou en erreur, SDR Lab shall continuer à servir l'interface.
- **E02-REQ-22 — Commandes :** WHILE la SDR est absente ou en erreur, SDR Lab shall désactiver les commandes.
- **E02-REQ-23 — Reprise :** WHEN la SDR redevient disponible, SDR Lab shall reprendre l'affichage en moins de 10 s sans action du sponsor.
- **E02-REQ-24 — Réglages repris :** WHEN l'affichage reprend après une absence ou une erreur de la SDR, SDR Lab shall appliquer la dernière fréquence et le dernier gain actifs.
- **E02-REQ-25 — Journal :** WHEN la SDR devient absente, en erreur ou de nouveau disponible, SDR Lab shall écrire l'événement, sa cause et son heure UTC dans le journal.
- **E02-REQ-26 — Spectrogramme vide :** WHEN l'affichage reprend après une absence ou une erreur de la SDR, SDR Lab shall repartir d'un spectrogramme vide.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
|---|---|---|---|---|
| **S1** | Observer et régler la bande FM reçue par la SDR | E02-REQ-01 à E02-REQ-17 | INV-3, INV-4, INV-7 | OKR-1, OKR-2, OKR-3, OKR-4 |
| **S2** | Comprendre pourquoi la SDR ne marche pas, et la voir revenir | E02-REQ-18 à E02-REQ-26 | INV-4, INV-5 | — |

## Done when

- Une station FM connue apparaît à la bonne fréquence sur le Pi 3.
- Une heure d'affichage sans interruption (OKR-3), avec 1 % d'échantillons perdus au plus (OKR-4).
- Débrancher la SDR affiche la cause réelle ; la rebrancher relance l'affichage (INV-5).
- Le carnet du sponsor décrit l'effet d'un gain trop bas, correct et trop haut (OKR-1) et contient au moins 3 signaux identifiés (OKR-2).
- Le code reste vérifiable en CI sans SDR ni pilote (INV-4).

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

- Open question: OQ-3, modèle exact de la clé et antenne ; le brief indique une Nooelec RTL-SDR v5. Le sponsor, pendant la story 1. L'application lit les limites et les gains de la SDR, donc la réponse ne bloque pas le code.
- Decision: 2026-12-27 — l'essai de E01 n'a prouvé que la réception et la FFT pendant une heure, sans navigateur. E02 reprend l'heure d'affichage avec un navigateur, la clé débranchée, et le relevé du processeur et de la mémoire. À vérifier tôt : c'est le critère d'arrêt technique du projet.
- Decision: 2026-12-28 — deux stories, à la demande du sponsor : réception et réglages ensemble, puis erreurs et reprise. Sans réglage du gain, le gain le plus bas au démarrage risquait de cacher la station FM.
- Decision: 2026-12-28 — la story 2 suit la story 1, car les deux modifient la même source SDR.
- Decision: 2026-12-28 — le compteur d'échantillons perdus couvre tout depuis le démarrage de l'application.
- Decision: 2026-12-28 — après un rebranchement, la SDR reprend la dernière fréquence et le dernier gain.
- Decision: 2026-12-28 — au démarrage, la SDR prend son gain le plus bas. Le simulateur garde 28 dB.
- Decision: 2026-12-28 — pas de PRD d'epic, ni de nouvelle spec UX ou d'architecture : les documents existants règlent le comportement, et le projet est personnel. Les deux stories complètent le contrat d'interface.
- Decision: 2026-12-28 — une station FM se lit à 0,05 MHz près : son signal est large et son centre s'estime à l'œil.
- Decision: 2026-12-28 — SDR débranchée signalée en moins de 5 s, comme une liaison perdue ; reprise en moins de 10 s après le rebranchement.
- Decision: 2026-12-28 — le temps passé sans SDR ne compte pas comme des échantillons perdus.
- Decision: 2026-12-28 — avant la story 2, une SDR absente ou débranchée arrête l'application, que le conteneur relance ; c'est le comportement actuel.
- Decision: 2026-12-29 — après le retour de la SDR, le spectrogramme repart vide.
- Decision: 2026-12-29 — une SDR absente ou en erreur compte comme une coupure d'affichage dans le journal.
- Assumption: le seuil de saturation de 1 % vient du simulateur ; la story 1 vérifie qu'il convient au signal de la SDR.
- Decision: 2026-12-29 — epic clos par le sponsor (« tout est ok »), sans rétrospective. L'heure d'affichage sans interruption (OKR-3), avec 1 % de pertes au plus (OKR-4), n'est pas démontrée : le sponsor a accepté environ 20 minutes, sans relevé. Le contrôle de la clé sur le Pi et le carnet (OKR-1, OKR-2) reposent sur sa déclaration.
