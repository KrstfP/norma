---
id: 2
type: story
title: "Écouter une station FM"
parent: epic-radio-fm
covers: [E08-REQ-05, E08-REQ-06, E08-REQ-07, E08-REQ-08, E08-REQ-09, E08-REQ-10, E08-REQ-11, E08-REQ-12, E08-REQ-13, E08-REQ-14, E08-REQ-15, E08-REQ-16, E08-REQ-17, E08-REQ-18, E08-REQ-19, E08-REQ-20, E08-REQ-21, E08-REQ-22, E08-REQ-23, E08-REQ-24, E08-REQ-25, E08-REQ-26, E08-REQ-27, E08-REQ-28]
okrs: []
invariants: [INV-2, INV-3, INV-4, INV-5, INV-7]
context: [_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md, _bmad-output/arch-sdr-lab/contrat-interface.md, _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md]
after: [epic-spectre-en-direct]
refined: true
hitl: true
risk: high
---

# Écouter une station FM

## Description

Le sponsor écoute une station FM dans son navigateur. SDR Lab est une application web personnelle : un Raspberry Pi 5 reçoit la radio avec une clé, la SDR, et le sponsor l'utilise depuis son navigateur. Aujourd'hui, elle montre le spectre mais ne joue aucun son.

- **Écoute :** un nouvel onglet Radio joue en stéréo la station saisie au clavier. L'afficheur d'autoradio montre sa fréquence.
- **Réglages :** volume, muet et gain de la SDR.
- **Pannes :** une clé débranchée ou une liaison perdue arrête le son et affiche la cause. La station reprend ensuite seule.

Le sponsor écoute une vraie station sur le Pi 5 pour la vérification finale.

## Requirements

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

## Invariants & Boundaries

- Binding invariants: `INV-2` (un seul mode actif), `INV-3` (réception seule), `INV-4` (indépendance du matériel), `INV-5` (erreurs visibles), `INV-7` (réseau local uniquement)
- Must not change: l'onglet Spectre garde ses gestes, ses textes et ses réglages.
- Must not change: le simulateur du produit n'émet aucune station (AD-20) ; la station FM de test reste dans les tests.
- Must not change: l'application démarre en mode spectre.
- Hors de cette story : nom et texte RDS (story 3) ; spectrogramme et échelle FM de l'onglet Radio (story 4) ; mono, graves, aigus, analyseur et réglages conservés (story 5).

## Verification

« Station de test » : un générateur, réservé aux tests, qui émet une station FM stéréo à une fréquence choisie, avec 1 kHz à gauche et 3 kHz à droite.

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
|---|---|---|---|
| E08-REQ-05 | Premier passage à Radio ; puis 105,5 MHz, Spectre, Radio | 100,0 MHz, puis 105,5 MHz ; son reçu | Test dans un navigateur |
| E08-REQ-06 | Station de test stéréo | 1 kHz à gauche, 3 kHz à droite, au moins 20 dB de séparation | Test du son envoyé |
| E08-REQ-07 | Deux pages ouvertes ; l'une passe à Radio, puis à Spectre | L'autre page suit à chaque fois | Test dans un navigateur |
| E08-REQ-08, 09 | Retour à Spectre après une station à 105,5 MHz | Plus aucun paquet de son ; bande inchangée | Test avec station de test |
| E08-REQ-10 | Radio demandée : sans SDR, réglage refusé, débit non multiple de 240 kHz | Onglet Spectre affiché, message du backend en alerte | Test pour chaque refus |
| E08-REQ-11 | « 105,54 » puis « 105.5 », avec Entrée | 105,5 MHz joué les deux fois | Test dans un navigateur |
| E08-REQ-12 | 87,4 puis 108,1 MHz | Station en cours gardée ; message exact | Test dans un navigateur |
| E08-REQ-13 | Station à 150 kHz du centre, puis à 200 kHz du bord | Bande inchangée | Test du backend |
| E08-REQ-13 | Station à moins de 150 kHz du centre, puis à moins de 200 kHz du bord | Centre placé 300 kHz sous la station | Test du backend |
| E08-REQ-14 | 98,5 puis 105,5 MHz | « 98.5 », premier chiffre éteint, puis « 105.5 » | Test dans un navigateur |
| E08-REQ-15 | Station de test avec, puis sans signal stéréo | Témoin STEREO allumé, puis éteint | Test dans un navigateur |
| E08-REQ-16 | Première ouverture ; puis Volume à 0 et à 100 | 60 au départ ; silence, puis niveau maximal | Test dans un navigateur |
| E08-REQ-17, 18 | Muet activé, puis désactivé | Silence et témoin MUET, puis même volume qu'avant | Test dans un navigateur |
| E08-REQ-19 | Navigateur qui bloque le son | « ▶ Écouter » à la place de « Muet » ; un clic lance le son | Test dans un navigateur |
| E08-REQ-20 | Une flèche du clavier sur le gain | Valeur voisine acceptée par la SDR, appliquée puis affichée | Test avec pilote simulé |
| E08-REQ-21 | Source simulée, puis pertes, puis saturation | « Source simulée », total des pertes, alerte de saturation | Test dans un navigateur |
| E08-REQ-22, 24, 25 | Clé absente, puis en erreur, pendant l'écoute | Silence, cause exacte, station et gain désactivés, témoins éteints ; Volume et Muet actifs | Test avec pilote simulé, puis sponsor sur le Pi 5 |
| E08-REQ-23, 24, 25 | Backend arrêté pendant l'écoute | Silence, message de liaison perdue, mêmes commandes désactivées | Test dans un navigateur |
| E08-REQ-26 | Retour de la clé, puis de la liaison sans redémarrage du backend | Même station, son repris sans clic | Test, puis sponsor sur le Pi 5 |
| E08-REQ-27 | Échantillons retirés pendant l'écoute | Son repris au bloc suivant, stéréo séparée | Test du backend |
| E08-REQ-28 | Une page cesse de lire pendant 5 s, une autre écoute | La première perd ses paquets les plus anciens ; la seconde ne perd rien | Test du backend |
| INV-2 | Fréquence centrale demandée en mode radio | Refus `wrong_mode` ; rien ne change | Test du backend |
| INV-3 | Fonctions du pilote utilisées | Aucune fonction d'émission | Revue de code |
| INV-4 | Toutes les suites, sans SDR ni pilote | Réussies | CI |
| INV-7 | WebSocket du son avec une origine inconnue, puis absente | Refus 403 | Test du backend |

Verify: sur le Pi 5, clé et antenne branchées, ouvrir Radio depuis le Mac et saisir une station connue. On l'entend dix minutes sans trou. Débrancher la clé : le son s'arrête et la cause s'affiche. La rebrancher : la station revient seule. Ouvrir Spectre : le son s'arrête.

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/epic-radio-fm.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/DESIGN.md
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#écran
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#réglages-du-son
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#témoins
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#états
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#changement-donglet
- design — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/mockups/key-radio.html
- architecture — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md (AD-15 à AD-20)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md

## Notes

- Contrat d'interface à compléter avant les tests : reprendre la section « Story seam contracts » de l'architecture de l'epic (mode, station, état `radio`, son). `rds` reste à `null` jusqu'à la story 3.
- Le code n'attend pas l'essai du Pi 5 (ticket 1). La vérification finale a besoin du Pi 5 installé.
- Contrôle en plus des critères (risque élevé) : dès que la station de test s'entend, écouter une vraie station sur le Pi 5, sans attendre la fin de l'interface.
- Decision: 2026-12-30 (sponsor) — 20 dB de séparation suffisent ; le prototype atteint 27 à 30 dB.
- Decision: 2026-12-30 (sponsor) — après un redémarrage du backend, l'application revient au mode spectre et oublie la dernière station.
