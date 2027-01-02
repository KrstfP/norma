---
type: epic
title: "Radio FM"
parent: "initiative-sdr-lab"
covers: ["CAP-7"]
okrs: ["OKR-2"]
invariants: ["INV-2", "INV-3", "INV-4", "INV-5", "INV-7"]
sources: ["_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md", "_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md"]
companions: ["_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md", "_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/ux-epic-radio-fm.md", "_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md", "_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md", "_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html", "_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md", "_bmad-output/arch-sdr-lab/contrat-interface.md", "_bmad-output/ux-spectre/EXPERIENCE.md"]
after: []
status: done
refined: true
risk: high
---

# Radio FM

## Description

Dans un nouvel onglet, le sponsor écoute une station FM comme sur un poste de radio, et voit son nom et le texte qu'elle diffuse. L'onglet a l'aspect d'un autoradio. Epic ajouté par le sponsor le 2026-12-29, absent du PRD ; la réception depuis la SDR (E02) est livrée.

## Outcome

Le sponsor écoute une station FM dans son navigateur et lit ses informations RDS.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
|---|---|---|---|---|---|---|---|
| OKR-2 | Signaux identifiés | Aucune | 3 | 8, sur 3 bandes | 15, sur 5 bandes | Carnet : fréquence, type, gain utilisé | S3 |

## Invariants

- **INV-2 — Un seul mode actif :** SDR Lab shall exécuter un seul mode à la fois.
- **INV-3 — Réception seule :** SDR Lab shall recevoir des signaux sans jamais en émettre.
- **INV-4 — Indépendance du matériel :** SDR Lab shall fonctionner avec une source simulée ou un fichier IQ pour toute fonction qui n'exige pas de SDR.
- **INV-5 — Erreurs visibles :** IF la SDR est absente, en erreur ou débranchée en cours de session, THEN SDR Lab shall afficher la cause réelle dans l'interface.
- **INV-7 — Réseau local uniquement :** SDR Lab shall servir l'interface uniquement sur le réseau local, sans mot de passe.

## Requirements

Les textes exacts, l'aspect et les valeurs détaillées sont dans l'[UX](ux-epic-radio-fm/EXPERIENCE.md) ; les échanges avec le backend, dans l'[architecture](arch-epic-radio-fm/arch-epic-radio-fm.md).

**Charge du Pi 5 (essai S1)**

- **E08-REQ-01 — Prototype :** WHEN la mesure se termine sur le Pi 5, le rapport shall donner la part d'un cœur prise à 2,4 Méch/s par la chaîne FM du prototype, par 8 FFT par ligne et par 59 FFT par ligne.
- **E08-REQ-02 — Application actuelle :** WHEN la mesure se termine sur le Pi 5, le rapport shall donner le processeur, la mémoire et les échantillons perdus de l'application, avec la SDR et un navigateur, à 8 puis à 59 FFT par ligne.
- **E08-REQ-03 — Réglage de la FFT :** WHEN la mesure se termine sur le Pi 5, le rapport shall fixer `SDRLAB_FFTS_PER_LINE` à la plus grande valeur, 59 au plus, qui garde la radio et l'affichage à 50 % d'un cœur au plus, ou à 8 si aucune n'y parvient.
- **E08-REQ-04 — Charge trop forte :** IF la radio et l'affichage à 8 FFT par ligne dépassent 80 % d'un cœur, THEN le rapport shall demander une révision du débit ou du calcul avant l'acceptation de la radio.

**Écoute (story S2)**

- **E08-REQ-05 — Ouverture :** WHEN le sponsor ouvre l'onglet Radio, SDR Lab shall jouer la dernière station choisie depuis le démarrage du backend, ou 100 MHz s'il n'y en a aucune.
- **E08-REQ-06 — Stéréo :** WHILE la station diffuse en stéréo, SDR Lab shall envoyer au navigateur les voies gauche et droite séparées.
- **E08-REQ-07 — Mode partagé :** SDR Lab shall afficher l'onglet du mode actif dans toutes les pages ouvertes.
- **E08-REQ-08 — Retour au spectre :** WHEN le sponsor ouvre l'onglet Spectre, SDR Lab shall arrêter le son.
- **E08-REQ-09 — Bande gardée :** WHEN le sponsor ouvre l'onglet Spectre, SDR Lab shall garder la bande en cours.
- **E08-REQ-10 — Radio refusée :** IF le backend refuse le mode radio, THEN SDR Lab shall garder l'onglet Spectre affiché avec le message du backend en alerte.
- **E08-REQ-11 — Saisie :** WHEN le sponsor saisit une fréquence de 87,5 à 108 MHz puis Entrée, SDR Lab shall jouer la station au 0,1 MHz le plus proche.
- **E08-REQ-12 — Hors de la bande FM :** IF la fréquence demandée sort de 87,5 à 108 MHz, THEN SDR Lab shall garder la station en cours et afficher « Une station FM va de 87,5 à 108 MHz. »
- **E08-REQ-13 — Bande reçue :** WHEN la station demandée respecte les distances de AD-17 dans la bande reçue, SDR Lab shall garder cette bande.
- **E08-REQ-14 — Fréquence affichée :** SDR Lab shall afficher la fréquence de la station active, en MHz avec une décimale.
- **E08-REQ-15 — Témoin STEREO :** WHILE la station diffuse en stéréo et que Mono est désactivé, SDR Lab shall allumer le témoin STEREO.
- **E08-REQ-16 — Volume :** WHEN le sponsor déplace Volume, SDR Lab shall régler le niveau du son de cette page, de 0 à 100.
- **E08-REQ-17 — Muet :** WHILE Muet est activé, SDR Lab shall couper le son de cette page sans changer la valeur de Volume.
- **E08-REQ-18 — Témoin MUET :** WHILE Muet est activé, SDR Lab shall allumer le témoin MUET.
- **E08-REQ-19 — Son bloqué :** IF le navigateur bloque le son, THEN SDR Lab shall remplacer « Muet » par « ▶ Écouter », qui lance le son au clic.
- **E08-REQ-20 — Gain :** WHEN le sponsor règle le gain dans l'onglet Radio, SDR Lab shall appliquer à la SDR une des valeurs qu'elle accepte.
- **E08-REQ-21 — État de la réception :** SDR Lab shall afficher dans l'onglet Radio l'état de la source, les échantillons perdus et l'alerte de saturation de l'onglet Spectre.
- **E08-REQ-22 — SDR en panne :** IF la SDR devient absente ou en erreur, THEN SDR Lab shall arrêter le son et afficher la cause réelle dans l'afficheur.
- **E08-REQ-23 — Liaison perdue :** IF la liaison avec le Pi est perdue, THEN SDR Lab shall arrêter le son et afficher « Connexion au Raspberry Pi perdue. Nouvelle tentative… » dans l'afficheur.
- **E08-REQ-24 — Commandes en panne :** WHILE la SDR ou la liaison manque, SDR Lab shall désactiver la station et le gain, et eux seuls.
- **E08-REQ-25 — Témoins en panne :** WHILE la SDR ou la liaison manque, SDR Lab shall éteindre tous les témoins.
- **E08-REQ-26 — Reprise :** WHEN la SDR ou la liaison revient, SDR Lab shall rejouer la même station sans action du sponsor.
- **E08-REQ-27 — Échantillons perdus :** IF des échantillons manquent, THEN SDR Lab shall reprendre le son au bloc suivant.
- **E08-REQ-28 — Navigateur en retard :** IF un navigateur prend plus de 1 s de retard, THEN SDR Lab shall jeter pour lui le son le plus ancien.

**Nom et texte RDS (story S3)**

- **E08-REQ-29 — Nom :** WHEN la station diffuse son nom RDS, SDR Lab shall l'afficher dans l'afficheur.
- **E08-REQ-30 — Texte :** WHEN la station diffuse un texte RDS, SDR Lab shall l'afficher sous le nom.
- **E08-REQ-31 — Changement de station :** WHEN la station change, SDR Lab shall effacer le nom et le texte de la précédente.
- **E08-REQ-32 — RDS absent :** WHILE aucun nom RDS n'est reçu, SDR Lab shall afficher « En attente du nom de la station… » sans arrêter le son.
- **E08-REQ-33 (OKR-2) — Station identifiée :** WHEN la story S3 se termine, le carnet du sponsor shall contenir au moins une station identifiée par son nom RDS, avec sa fréquence, son type et le gain utilisé.
- **E08-REQ-34 — Charge réelle :** WHEN une heure de radio avec RDS, SDR et navigateur se termine sur le Pi 5, le rapport d'essai shall donner le processeur, la mémoire, les échantillons perdus et les coupures.

**Choix au clic (story S4)**

- **E08-REQ-35 — Petit spectrogramme :** WHILE l'onglet Radio reçoit un signal, SDR Lab shall afficher le spectrogramme de la bande reçue, avec la palette choisie dans l'onglet Spectre.
- **E08-REQ-36 — Repère :** SDR Lab shall encadrer la station écoutée sur le spectrogramme.
- **E08-REQ-37 — Clic sur le spectrogramme :** WHEN le sponsor clique sur le spectrogramme, SDR Lab shall jouer la station au 0,1 MHz le plus proche du curseur.
- **E08-REQ-38 — Clic sur l'échelle FM :** WHEN le sponsor clique sur l'échelle FM, SDR Lab shall jouer la station au 0,1 MHz le plus proche du curseur.
- **E08-REQ-39 — Aiguille :** SDR Lab shall montrer la station active sur l'échelle FM par une aiguille.
- **E08-REQ-40 — Zone claire :** SDR Lab shall montrer la bande reçue sur l'échelle FM par une zone claire.
- **E08-REQ-41 — Survol :** WHILE le curseur survole le spectrogramme ou l'échelle FM, SDR Lab shall afficher la fréquence sous le curseur.
- **E08-REQ-42 — Historique :** WHEN la bande reçue change, SDR Lab shall décaler l'historique pour garder chaque signal à sa fréquence.
- **E08-REQ-43 — Pas de glissement :** WHEN le sponsor glisse le spectrogramme de l'onglet Radio, SDR Lab shall garder la bande en cours.

**Réglages et analyseur du son (story S5)**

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

## Story Coverage Matrix

| Ticket | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
|---|---|---|---|---|
| **S1** (essai) | Mesurer la charge de la radio FM et de la FFT sur le Pi 5 | E08-REQ-01 à E08-REQ-04 | — | — |
| **S2** | Écouter une station FM | E08-REQ-05 à E08-REQ-28 | INV-2, INV-3, INV-4, INV-5, INV-7 | — |
| **S3** | Reconnaître une station à son nom | E08-REQ-29 à E08-REQ-34 | INV-4 | OKR-2 |
| **S4** | Choisir une station d'un clic | E08-REQ-35 à E08-REQ-43 | INV-4 | — |
| **S5** | Régler le son et le voir bouger | E08-REQ-44 à E08-REQ-55 | INV-4 | — |

## Done when

- Une station FM connue est audible dans le navigateur, en stéréo, servie par le Pi 5 avec la SDR.
- Le nom et le texte RDS d'une station qui les diffuse s'affichent dans l'onglet, et le carnet du sponsor contient cette station (OKR-2).
- Un clic sur le spectrogramme ou sur l'échelle FM change de station.
- Une heure de radio sur le Pi 5 perd 1 % des échantillons au plus.
- Débrancher la SDR arrête le son et affiche la cause ; la rebrancher relance la station (INV-5).
- Le code reste vérifiable en CI sans SDR ni pilote (INV-4).

## Boundaries

- Périmètre : un nouvel onglet Radio, à l'aspect d'un autoradio : fréquence, nom de la station, texte RDS, échelle FM cliquable, analyseur du son. Un spectrogramme plus petit l'accompagne.
- Non-goal: émission (INV-3).
- Périmètre : son stéréo, option mono/stéréo, volume, bouton muet, basses et aigus.
- Non-goal: écoute aéronautique (E04).
- Non-goal: mixeur et égaliseur à plusieurs bandes.
- Non-goal: passage automatique en mono sur une station faible.
- Non-goal: signal FM dans le simulateur du produit (AD-20) ; le signal de test reste dans les tests.
- Non-goal: téléphone et tablette.

## References

- parent — _bmad-output/initiative-sdr-lab/initiative-sdr-lab.md, section Capabilities
- architecture de l'epic — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md (AD-15 à AD-20)
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md (AD-4, AD-11)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/ux-epic-radio-fm.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html
- design — _bmad-output/ux-spectre/EXPERIENCE.md

## Notes

- Decision: 2026-12-29 — la radio FM est le prochain epic, dans un nouvel onglet (sponsor). Il veut un nouvel usage rapidement, et la FM est déjà reçue.
- Decision: 2026-12-29 — la station se choisit au clic sur le spectrogramme et à la saisie de la fréquence (sponsor).
- Decision: 2026-12-29 — son stéréo dès la première version (sponsor).
- Decision: 2026-12-29 — réglages des basses et des aigus dès la première version si possible, en plus du volume et du bouton muet (sponsor). Pas de mixeur ni d'égaliseur à plusieurs bandes.
- Decision: 2026-12-29 — une option permet de passer de stéréo à mono et inversement (sponsor). Elle règle le cas d'une station trop faible pour une stéréo propre ; aucun passage automatique n'est demandé.
- Decision: 2026-12-29 — l'échelle FM est cliquable, en plus du spectrogramme et de la saisie (sponsor, maquette validée).
- Decision: 2026-12-29 — le Pi 5 remplace le Pi 3 et le débit reste à 2,4 Méch/s (sponsor). Sur le Pi 3, le prototype demande 109,7 % d'un cœur.
- Decision: 2026-12-29 — le transport du son est réglé par l'architecture : PCM sur un WebSocket séparé (AD-18).
- Decision: 2026-12-29 — un essai et quatre stories (sponsor) : charge du Pi 5, écoute, RDS, choix au clic, réglages du son. L'écoute et le RDS passent d'abord, car ils sont les plus risqués.
- Decision: 2026-12-29 — les stories S2 à S5 se suivent, car elles modifient le même onglet. S3 attend aussi l'essai S1, qui fixe le nombre de FFT par ligne.
- Decision: 2026-12-29 — S2 peut être codée avant l'essai S1 ; sa vérification finale se fait sur le Pi 5, installé pendant S1.
- Decision: 2026-12-30 — essai S1 validé (sponsor) : le Pi 5 tient la radio FM et toute la FFT ; garder `SDRLAB_FFTS_PER_LINE=59` et 2,4 Méch/s. Le prototype demande 20,9 % d'un cœur ; estimation avec l'application réelle : environ 31 %, sans le décodage RDS.
- Decision: 2026-12-30 — contrat d'interface de la radio validé (sponsor) : mode, station, son et écran. Le navigateur confirme chaque paquet de son ; la radio demande au moins 1,2 Méch/s.
- Decision: 2027-01-02 — epic clos par le sponsor, avec trois réserves. L'heure de radio à 1 % de pertes au plus (E08-REQ-34) n'est pas démontrée : essai abandonné le 2026-12-31 ; la plus longue mesure avec la vraie clé est de 10 minutes sans perte, avant l'ajout du RDS. L'anomalie `e8-s3-237dd24-A1`, des échecs passagers de lecture de la vraie clé, reste ouverte, à traiter à part. La reprise après débranchement de la vraie clé repose sur la déclaration du sponsor ; seul le pilote simulé la prouve.
- Assumption: S3 vérifie la charge réelle pendant une heure avec 1 % de pertes au plus, le seuil de OKR-4. Le prototype ne compte pas le décodage du RDS.
- Assumption: les valeurs non confirmées de l'architecture et de l'UX sont listées dans leurs sections « Assumptions » ; elles se règlent à l'oreille sur le Pi.
- Assumption: le RDS peut manquer alors que le son est audible, sur une station faible.
