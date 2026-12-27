---
type: epic
title: "Spectre sans matériel"
parent: "initiative-sdr-lab"
covers: ["CAP-1"]
okrs: ["OKR-3", "OKR-4"]
invariants: ["INV-4", "INV-7"]
sources: ["_bmad-output/prd-sdr-lab/prd-sdr-lab.md", "_bmad-output/ux-spectre/EXPERIENCE.md", "_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md"]
companions: ["_bmad-output/ux-spectre/EXPERIENCE.md", "_bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md", "_bmad-output/ux-spectre/mockups/key-spectre.html"]
after: []
status: in-progress
refined: true
risk: medium
---

# Spectre sans matériel

## Description

Le sponsor voit le spectrogramme et la courbe de spectre dans son navigateur, depuis une source simulée ou un fichier IQ, sans SDR. L'epic valide la chaîne complète, de la source IQ au navigateur, et vérifie en parallèle que le Pi 3 suit le débit de la SDR.

## Outcome

Le sponsor voit le spectrogramme et la courbe de spectre dans son navigateur, depuis une source simulée ou un fichier IQ, sans SDR.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
|---|---|---|---|---|---|---|---|
| OKR-3 | Affichage sans interruption | Aucune | 1 h (brief) | 4 h | 24 h | Journal de l'application sur le Pi 3 | S1, S5 |
| OKR-4 | Échantillons perdus sur 1 h | Aucune | 1 % | 0,1 % | 0 | Compteur de l'application | S1, S5 |

## Invariants

- **INV-4 — Indépendance du matériel :** SDR Lab shall fonctionner avec une source simulée ou un fichier IQ pour toute fonction qui n'exige pas de SDR.
- **INV-7 — Réseau local uniquement :** SDR Lab shall servir l'interface uniquement sur le réseau local, sans mot de passe.

## Requirements

- **E01-REQ-01 — Ouverture :** WHEN le sponsor ouvre l'interface avec la source simulée, SDR Lab shall afficher sans réglage la courbe de spectre et le spectrogramme d'une bande centrée sur 100 MHz.
- **E01-REQ-02 — Bonne fréquence :** SDR Lab shall afficher chaque signal simulé à sa fréquence, à un point de spectre près.
- **E01-REQ-03 — Échelle :** SDR Lab shall représenter les niveaux en dBFS, avec une échelle de couleurs fixe de -100 à -10 dBFS et une légende toujours visible.
- **E01-REQ-04 — Source affichée :** SDR Lab shall afficher « Source simulée » quand la source active est le simulateur.
- **E01-REQ-05 — Connexion en cours :** WHILE la connexion au backend s'établit, SDR Lab shall afficher « Connexion au Raspberry Pi… » et désactiver les commandes.
- **E01-REQ-06 — Liaison perdue :** IF la liaison avec le backend est perdue, THEN SDR Lab shall afficher « Connexion au Raspberry Pi perdue. Nouvelle tentative… », désactiver les commandes et se reconnecter sans action du sponsor.
- **E01-REQ-07 — Navigateur lent :** IF le navigateur prend du retard, THEN SDR Lab shall poursuivre l'acquisition sans perdre d'échantillons.
- **E01-REQ-08 — Origine refusée :** IF une commande ou un WebSocket porte un en-tête `Host` ou `Origin` absent de la configuration, THEN SDR Lab shall le refuser.
- **E01-REQ-09 (OKR-3) — Coupures :** WHEN l'affichage s'interrompt ou reprend, SDR Lab shall écrire l'événement et son heure UTC dans le journal.
- **E01-REQ-10 (OKR-4) — Pertes :** WHEN des échantillons sont perdus, SDR Lab shall écrire leur nombre dans le journal.
- **E01-REQ-11 — Saisie de fréquence :** WHEN le sponsor saisit une fréquence en MHz, avec une virgule ou un point, puis appuie sur Entrée, SDR Lab shall centrer la bande sur cette fréquence.
- **E01-REQ-12 — Glissement :** WHEN le sponsor relâche la courbe ou le spectrogramme après l'avoir fait glisser, SDR Lab shall centrer la bande sur la fréquence obtenue.
- **E01-REQ-13 — Historique :** WHEN la bande change, SDR Lab shall décaler l'historique pour garder chaque signal à sa fréquence et afficher en noir la partie inconnue.
- **E01-REQ-14 — Hors limites :** IF la fréquence demandée dépasse les limites de la source, THEN SDR Lab shall garder l'ancienne fréquence et afficher « Hors limites : la SDR couvre `{min}` à `{max}` MHz. »
- **E01-REQ-15 — Gain :** WHEN le sponsor déplace le curseur de gain, SDR Lab shall appliquer une valeur acceptée par la source et afficher le gain actif en dB.
- **E01-REQ-16 — Saturation simulée :** IF le gain simulé amène le signal en butée, THEN le simulateur shall écrêter les échantillons et faire apparaître de faux signaux.
- **E01-REQ-17 — Alerte :** WHILE le signal brut sature, SDR Lab shall afficher « Saturation : baisse le gain. Certains signaux affichés peuvent être faux. »
- **E01-REQ-18 — Lecture d'un fichier :** WHEN SDR Lab démarre avec un fichier SigMF, SDR Lab shall afficher le spectre du fichier à la fréquence décrite par ses métadonnées, avec « Fichier : `{file_name}` ».
- **E01-REQ-19 — Boucle :** WHEN la lecture atteint la fin du fichier, SDR Lab shall la reprendre au début.
- **E01-REQ-20 — Réglages du fichier :** WHILE la source est un fichier, SDR Lab shall désactiver la fréquence et le gain.
- **E01-REQ-21 — Fichier illisible :** IF le fichier configuré est absent ou illisible, THEN SDR Lab shall afficher la cause réelle dans l'interface.
- **E01-REQ-22 — Curseur :** WHILE le sponsor survole la courbe ou le spectrogramme, SDR Lab shall afficher une ligne verticale, la fréquence et le niveau actuel sous le curseur.
- **E01-REQ-23 — Palettes :** SDR Lab shall proposer les palettes Inferno, Viridis, Classique SDR et Gris, avec Inferno par défaut.
- **E01-REQ-24 — Recoloration :** WHEN le sponsor choisit une palette, SDR Lab shall recolorer la légende et tout l'historique affiché sans changer les niveaux.
- **E01-REQ-25 — Palette conservée :** WHEN le sponsor rouvre l'interface, SDR Lab shall appliquer la dernière palette choisie.
- **E01-REQ-26 (OKR-3, OKR-4) — Essai sur le Pi :** WHEN l'essai d'une heure à 2,4 Méch/s se termine sur le Pi 3 avec la SDR et un navigateur connecté, le rapport d'essai shall donner les pertes, les coupures, le processeur, la mémoire et l'effet d'une clé débranchée.
- **E01-REQ-27 — Essai réduit :** IF l'essai dépasse 1 % de pertes ou coupe l'affichage, THEN l'essai shall être refait à environ 1 Méch/s.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
|---|---|---|---|---|
| **S1** | Un signal simulé s'affiche à la bonne fréquence | E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05, E01-REQ-06, E01-REQ-07, E01-REQ-08, E01-REQ-09, E01-REQ-10 | INV-4, INV-7 | OKR-3, OKR-4 |
| **S2** | Changer de bande et de gain jusqu'à la saturation | E01-REQ-11, E01-REQ-12, E01-REQ-13, E01-REQ-14, E01-REQ-15, E01-REQ-16, E01-REQ-17 | INV-4 | — |
| **S3** | Observer un fichier IQ | E01-REQ-18, E01-REQ-19, E01-REQ-20, E01-REQ-21 | INV-4 | — |
| **S4** | Lire un signal et choisir sa palette | E01-REQ-22, E01-REQ-23, E01-REQ-24, E01-REQ-25 | INV-4 | — |
| **S5** | Essai d'une heure sur le Pi 3 | E01-REQ-26, E01-REQ-27 | — | OKR-3, OKR-4 |

## Done when

- Un signal simulé apparaît à la bonne fréquence, y compris après un changement de bande.
- Un gain trop haut déclenche l'alerte de saturation ; baisser le gain la fait disparaître.
- Un fichier SigMF choisi au lancement s'affiche et reprend en boucle.
- Les stories S1 à S4 se vérifient en CI, sans SDR (INV-4).
- Le rapport de l'essai sur le Pi 3 conclut sur une heure d'affichage (OKR-3) et 1 % de pertes au plus (OKR-4).

## Boundaries

- Non-goal: adaptateur RTL-SDR définitif, états de la SDR et affichage des échantillons perdus ; owner: epic-spectre-en-direct.
- Non-goal: bouton REC, dont seule la place est réservée ; owner: epic-enregistrement-sigmf.
- Non-goal: affichage sur téléphone ou tablette.
- Non-goal: choix du fichier IQ depuis l'interface.

## References

- parent — _bmad-output/initiative-sdr-lab/initiative-sdr-lab.md, section Capabilities
- prd — _bmad-output/prd-sdr-lab/prd-sdr-lab.md, section Epic map, E01
- design — _bmad-output/ux-spectre/EXPERIENCE.md
- design — _bmad-output/ux-spectre/mockups/key-spectre.html
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md, AD-1 à AD-8, AD-10, AD-11

## Notes

- Decision: 2026-12-25 — pas de PRD d'epic : le PRD, la spec UX et l'architecture règlent le comportement, et le projet est personnel.
- Decision: 2026-12-25 — la tolérance « à un point de spectre près » vaut environ 1,2 kHz (2,4 MHz sur 2 048 points).
- Decision: 2026-12-25 — un fichier absent ou illisible affiche sa cause réelle, par analogie avec INV-5.
- Decision: 2026-12-25 — E01 écrit les pertes dans le journal ; leur affichage reste dans E02, comme dans le PRD.
- Open question: fenêtre et moyennage de la FFT ; à fixer dans le plan de S1.
- Decision: 2026-12-27 — le simulateur amplifie tout, puis écrête ; alerte à partir de 1 % d’échantillons bruts en butée (détail dans S2).
- Decision: 2026-12-25 — découpage en 4 stories et 1 essai validé par le sponsor ; S1 à S4 se suivent, car elles touchent le même écran.
- Decision: 2026-12-25 — l'essai sur le Pi suit S1, en parallèle des autres stories, avec une source RTL-SDR jetable ; l'adaptateur définitif reste dans E02.
- Decision: 2026-12-27 — essai sur le Pi clos par le sponsor avec une portée réduite : une heure de `pi-check`, sans navigateur, à 1 % de pertes au plus. L'heure d'affichage avec un navigateur (OKR-3), la clé débranchée, le processeur et la mémoire (reste de E01-REQ-26) passent à E02.
