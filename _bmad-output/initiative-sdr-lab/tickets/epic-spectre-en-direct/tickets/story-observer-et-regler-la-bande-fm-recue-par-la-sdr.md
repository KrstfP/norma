---
id: 1
type: story
title: "Observer et régler la bande FM reçue par la SDR"
parent: epic-spectre-en-direct
covers: [E02-REQ-01, E02-REQ-02, E02-REQ-03, E02-REQ-04, E02-REQ-05, E02-REQ-06, E02-REQ-07, E02-REQ-08, E02-REQ-09, E02-REQ-10, E02-REQ-11, E02-REQ-12, E02-REQ-13, E02-REQ-14, E02-REQ-15, E02-REQ-16, E02-REQ-17]
okrs: [OKR-1, OKR-2, OKR-3, OKR-4]
invariants: [INV-3, INV-4, INV-7]
context: [_bmad-output/ux-spectre/EXPERIENCE.md, _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md, _bmad-output/arch-sdr-lab/contrat-interface.md, deploy/pi-check/README.md, deploy/README.md]
after: [epic-spectre-sans-materiel]
refined: true
hitl: true
risk: high
---

# Observer et régler la bande FM reçue par la SDR

## Description

Le sponsor observe de vrais signaux radio et les règle depuis son navigateur. SDR Lab est son application web personnelle ; elle tourne sur un Raspberry Pi 3 auquel une clé de réception radio, la SDR, est branchée. Aujourd'hui, l'application ne montre qu'un signal simulé.

- **Réception :** la bande FM reçue par la SDR s'affiche dès l'ouverture, avec l'état de la SDR et le nombre d'échantillons perdus.
- **Réglages :** le champ de fréquence, le glissement et le curseur de gain, déjà à l'écran, agissent sur la SDR. L'alerte de saturation porte sur son signal.
- **Preuve :** le Pi 3 doit tenir une heure avec un navigateur. C'est le critère d'arrêt technique du projet.

Le sponsor branche la clé et l'antenne, installe l'image sur le Pi, lance l'essai d'une heure et remplit son carnet d'observation.

## Requirements

- **E02-REQ-01 — Ouverture :** WHEN le sponsor ouvre l'interface avec la SDR branchée au Pi 3, SDR Lab shall afficher sans réglage la courbe de spectre et le spectrogramme de la bande reçue autour de 100 MHz.
- **E02-REQ-02 — Bonne fréquence :** SDR Lab shall afficher une station FM connue à sa fréquence, à 0,05 MHz près.
- **E02-REQ-03 — SDR détectée :** WHILE SDR Lab reçoit des échantillons de la SDR, SDR Lab shall afficher « SDR détectée ».
- **E02-REQ-04 — Gain au démarrage :** WHEN l'application démarre avec la SDR, SDR Lab shall régler la SDR sur le plus bas des gains qu'elle accepte.
- **E02-REQ-05 — Pertes à l'écran :** SDR Lab shall afficher « Échantillons perdus : `{count}` », où `{count}` est le total depuis le démarrage de l'application.
- **E02-REQ-06 — Pertes de la SDR :** WHEN des échantillons manquent entre la SDR et l'application, SDR Lab shall ajouter leur nombre estimé au total affiché et au journal.
- **E02-REQ-07 (OKR-3, OKR-4) — Essai d'une heure :** WHEN l'essai d'une heure à 2,4 Méch/s se termine sur le Pi 3 avec la SDR et un navigateur connecté, le rapport d'essai shall donner les coupures d'affichage, le taux d'échantillons perdus, le processeur et la mémoire.
- **E02-REQ-08 — Essai réduit :** IF l'essai dépasse 1 % de pertes ou coupe l'affichage, THEN l'essai shall être refait à environ 1 Méch/s.
- **E02-REQ-09 — Bande :** WHEN le sponsor demande une fréquence dans les limites de la SDR, SDR Lab shall centrer la réception de la SDR sur cette fréquence.
- **E02-REQ-10 — Hors limites :** IF la fréquence demandée dépasse les limites de la SDR, THEN SDR Lab shall garder l'ancienne fréquence et afficher « Hors limites : la SDR couvre `{min}` à `{max}` MHz. » avec les limites de la SDR.
- **E02-REQ-11 — Gain :** WHEN le sponsor déplace le curseur de gain, SDR Lab shall appliquer à la SDR une des valeurs qu'elle accepte.
- **E02-REQ-12 — Réglage actif :** SDR Lab shall afficher la fréquence et le gain réellement actifs sur la SDR.
- **E02-REQ-13 — Transition :** WHEN un réglage change, SDR Lab shall écarter les échantillons dont la fréquence ou le gain est incertain.
- **E02-REQ-14 — Réglage refusé :** IF la SDR refuse un réglage, THEN SDR Lab shall garder le réglage précédent et afficher le message réel de la SDR.
- **E02-REQ-15 — Saturation :** WHILE le signal brut de la SDR sature, SDR Lab shall afficher « Saturation : baisse le gain. Certains signaux affichés peuvent être faux. »
- **E02-REQ-16 (OKR-1) — Effet du gain :** WHEN la story 1 se termine, le carnet du sponsor shall décrire l'effet d'un gain trop bas, correct et trop haut sur une station FM.
- **E02-REQ-17 (OKR-2) — Signaux identifiés :** WHEN la story 1 se termine, le carnet du sponsor shall contenir au moins 3 signaux, chacun avec sa fréquence, son type, le gain utilisé et sa présence ou non après une baisse du gain.

## Invariants & Boundaries

- Binding invariants: `INV-3` (réception seule), `INV-4` (indépendance du matériel), `INV-7` (réseau local uniquement)
- Must not change: sans configuration, l'application démarre avec la source simulée, à 28 dB ; tous ses tests restent valables.
- Must not change: la CI fonctionne sans SDR ni pilote.
- Must not change: l'interface lit les limites et les gains dans l'état envoyé par le backend et ne suppose aucun modèle de SDR (AD-3).
- Hors de cette story : messages d'une SDR absente ou débranchée et reprise automatique (story 2) ; enregistrement (E03).

## Verification

« Pilote simulé » : un remplaçant du pilote de la SDR, réservé aux tests, qui livre des échantillons choisis au format de la clé.

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
|---|---|---|---|
| E02-REQ-01, 03 | Ouverture de l'interface, SDR branchée | Bande de 98,8 à 101,2 MHz, courbe et spectrogramme animés, « SDR détectée » | Test avec pilote simulé, puis sponsor sur le Pi |
| E02-REQ-02 | Porteuse à une fréquence choisie | Pic à cette fréquence, à un point de spectre près | Test avec pilote simulé |
| E02-REQ-02 | Station FM connue du sponsor, survolée en son centre | Sa fréquence, à 0,05 MHz près | Sponsor sur le Pi |
| E02-REQ-04 | Démarrage avec des gains de 0 à 49,6 dB à pas inégaux | 0 dB appliqué et affiché | Test avec pilote simulé |
| E02-REQ-05 | Source de test : 1 000, puis 500 échantillons perdus | « Échantillons perdus : 0 », puis 1 000, puis 1 500 ; même total après rechargement de la page | Test dans un navigateur |
| E02-REQ-06 | 1 % des échantillons retirés pendant 60 s | Total affiché et total du journal à 10 % près de la perte réelle | Test avec pilote simulé |
| E02-REQ-06 | Livraison en retard, puis rattrapée, sans perte | Aucune perte comptée | Test avec pilote simulé |
| E02-REQ-09 | 101,3 MHz au clavier, puis glissement | SDR réglée sur la fréquence demandée ; la station reste à sa fréquence | Test avec pilote simulé, puis sponsor sur le Pi |
| E02-REQ-10 | Une fréquence juste sous la limite basse, puis juste au-dessus de la limite haute | Ancienne fréquence gardée ; message avec les limites de la SDR | Test avec pilote simulé |
| E02-REQ-11, 12 | Une flèche du clavier sur le gain | Valeur voisine de la liste de la SDR, appliquée puis affichée | Test avec pilote simulé, puis sponsor sur le Pi |
| E02-REQ-13 | Changement de bande, puis de gain, avec d'anciens échantillons encore en attente | Aucune ligne de spectre ne mélange deux réglages ; aucune perte comptée | Test avec pilote simulé |
| E02-REQ-14 | Erreur du pilote pendant un réglage | Ancien réglage actif et affiché ; message du pilote tel quel | Test avec pilote simulé, dans un navigateur |
| E02-REQ-15 | 0,5 %, puis 2 % d'échantillons bruts en butée | Pas d'alerte, puis alerte | Test avec pilote simulé |
| E02-REQ-15 | Station forte, gain au plus haut puis au plus bas | Alerte affichée puis retirée | Sponsor sur le Pi |
| E02-REQ-07 | Une heure à 2,4 Méch/s sur le Pi, SDR et navigateur actifs | Aucun `display_interrupted` au journal ; 1 % de pertes au plus ; processeur et mémoire relevés | Sponsor sur le Pi, rapport de Tess |
| E02-REQ-08 | Essai précédent en échec | Même essai à environ 1 Méch/s, mêmes relevés | Sponsor sur le Pi, seulement en cas d'échec |
| E02-REQ-16, 17 | Carnet du sponsor | Effet de trois gains sur une station FM ; au moins 3 signaux avec fréquence, type, gain et présence après une baisse du gain | Relecture du carnet |
| INV-3 | Fonctions du pilote utilisées par l'application | Aucune fonction d'émission | Revue de code |
| INV-4 | Suites des stories de E01, sans SDR ni pilote | Toutes réussies | CI |

Verify: sur le Pi, avec la clé et l'antenne, lancer l'image et ouvrir l'interface depuis le Mac. « SDR détectée » s'affiche. Monter le gain jusqu'à voir une station FM connue : elle est à sa fréquence. Changer de bande : elle y reste. Laisser le navigateur ouvert une heure, au premier plan, puis lire le journal et le compteur de pertes.

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-spectre-en-direct/epic-spectre-en-direct.md
- design — _bmad-output/ux-spectre/EXPERIENCE.md#interactions
- design — _bmad-output/ux-spectre/EXPERIENCE.md#états
- design — _bmad-output/ux-spectre/EXPERIENCE.md#parcours
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md (AD-3 à AD-7, AD-9, AD-11)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md
- essai existant — deploy/pi-check/README.md

## Notes

- Decision: 2026-12-28 — réception et réglages dans une seule story, à la demande du sponsor.
- Decision: 2026-12-28 — gain le plus bas au démarrage ; pertes comptées depuis le démarrage ; station FM à 0,05 MHz près.
- Decision: 2026-12-28 — jusqu'à la story 2, une SDR absente arrête l'application, que le conteneur relance.
- Decision: 2026-12-28 — les échantillons écartés après un réglage ne comptent pas comme perdus, car leur rejet est voulu.
- Decision: 2026-12-28 — le compteur s'affiche aussi avec la source simulée, où il reste à 0.
- Decision: 2026-12-28 — le format et l'emplacement du carnet restent au choix du sponsor ; le rapport d'essai en cite les relevés utiles.
- Decision: 2026-12-28 — le seuil de saturation reste à 1 % ; à vérifier sur une station forte.
- Contrôle en plus des critères (risque élevé) : avant l'essai d'une heure, un essai de 5 minutes sur le Pi dès que la réception fonctionne, sans attendre la fin de la story.
- Contrat d'interface à compléter avant les tests : source SDR et débit dans la configuration, total des pertes dans l'état, réponse à un réglage refusé par la SDR.
- Open question: modèle exact de la clé, antenne et sortie de `pi-check` ; le sponsor, avant l'essai de 5 minutes.
