---
id: 2
type: story
title: "Changer de bande et de gain jusqu'à la saturation"
parent: epic-spectre-sans-materiel
covers: [E01-REQ-11, E01-REQ-12, E01-REQ-13, E01-REQ-14, E01-REQ-15, E01-REQ-16, E01-REQ-17]
okrs: []
invariants: [INV-4]
context: [_bmad-output/ux-spectre/EXPERIENCE.md, _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md, _bmad-output/ux-spectre/mockups/key-spectre.html]
after: [1]
refined: true
hitl: false
risk: medium
---

# Changer de bande et de gain jusqu'à la saturation

## Description

Le sponsor règle lui-même la fréquence et le gain du récepteur simulé, et découvre qu'un gain trop haut crée de faux signaux. SDR Lab est son application web personnelle pour observer la radio. La story 1 affiche un signal simulé avec des commandes désactivées ; celle-ci les active.

- **Bande :** le sponsor saisit une fréquence ou fait glisser l'image. L'historique suit, donc chaque signal reste à sa fréquence.
- **Gain :** le sponsor déplace le curseur. Les niveaux montent ou descendent à l'écran, car l'échelle de couleurs est fixe.
- **Saturation :** au-delà d'un certain gain, une alerte et de faux signaux apparaissent. Baisser le gain les fait disparaître.

## Requirements

Récepteur simulé : fréquence centrale de 24 à 1 766 MHz, gain de 0 à 80 dB par pas de 2 dB. Il démarre à 100 MHz et 28 dB. Les deux porteuses de la story 1 restent à 100,600 et 99,700 MHz ; ailleurs, il n'y a que du bruit.

- **E01-REQ-11 — Saisie :** WHEN le sponsor saisit une fréquence en MHz puis appuie sur Entrée, SDR Lab shall centrer la bande sur cette fréquence en moins d'une seconde.
- **E01-REQ-11 — Virgule ou point :** SDR Lab shall accepter la virgule et le point comme séparateur décimal.
- **E01-REQ-11 — Saisie illisible :** IF le texte saisi n'est pas un nombre, THEN SDR Lab shall remettre la fréquence active dans le champ.
- **E01-REQ-12 — Pendant le geste :** WHILE le sponsor fait glisser la courbe ou le spectrogramme, SDR Lab shall déplacer l'image avec la souris, bords inconnus en noir.
- **E01-REQ-12 — Relâchement :** WHEN le sponsor relâche l'image, SDR Lab shall centrer la bande sur la fréquence obtenue en moins d'une seconde.
- **E01-REQ-13 — Historique décalé :** WHEN la bande change, SDR Lab shall garder chaque signal de l'historique à sa fréquence, à un point de spectre près (environ 1,2 kHz).
- **E01-REQ-13 — Partie inconnue :** WHEN la bande change, SDR Lab shall afficher en noir les fréquences que l'historique ne contient pas.
- **E01-REQ-14 — Fréquence gardée :** IF la fréquence demandée dépasse les limites de la source, THEN SDR Lab shall garder l'ancienne fréquence.
- **E01-REQ-14 — Message :** IF la fréquence demandée dépasse les limites de la source, THEN SDR Lab shall afficher « Hors limites : la SDR couvre `{min}` à `{max}` MHz. » jusqu'au prochain changement de bande accepté.
- **E01-REQ-15 — Réglage du gain :** WHEN le sponsor déplace le curseur de gain, SDR Lab shall appliquer la valeur choisie parmi celles de la source en moins d'une seconde.
- **E01-REQ-15 — Gain affiché :** SDR Lab shall afficher en dB le gain actif de la source.
- **E01-REQ-15 — Effet :** WHEN le gain simulé change sans saturation, le simulateur shall changer le niveau des porteuses et du bruit du même nombre de dB.
- **E01-REQ-16 — Écrêtage :** IF le gain simulé amène le signal en butée, THEN le simulateur shall écrêter les échantillons.
- **E01-REQ-16 — Faux signaux :** WHILE les échantillons simulés sont écrêtés à 72 dB sur la bande de départ, SDR Lab shall afficher un faux signal à 99,100 MHz.
- **E01-REQ-17 — Alerte :** WHILE au moins 1 % des échantillons bruts sont en butée, SDR Lab shall afficher « Saturation : baisse le gain. Certains signaux affichés peuvent être faux. »
- **E01-REQ-17 — Délais :** WHEN la saturation commence ou cesse, SDR Lab shall afficher ou retirer l'alerte en moins de 2 secondes.

## Invariants & Boundaries

- Binding invariants: `INV-4` (indépendance du matériel)
- L'interface lit les limites et les valeurs de gain de la source ; elle ne les suppose pas (AD-3).
- Une commande dont l'en-tête `Host` ou `Origin` est inconnu est refusée (E01-REQ-08, première commande du produit).
- Les commandes sont désactivées pendant la connexion et pendant une coupure (E01-REQ-05, E01-REQ-06).
- Must not change: un réglage ne provoque ni coupure ni perte au journal ; le signal de référence de la story 1 reste le même au démarrage.
- Hors de cette story : fichier IQ, palettes, curseur de lecture, vraies limites de la SDR (E02).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
|---|---|---|---|
| E01-REQ-11 | `100,3` puis Entrée ; `100.3` puis Entrée | Axe centré sur 100,300 MHz ; porteuses toujours à 100,600 et 99,700 MHz | Test dans un navigateur et sur les lignes reçues |
| E01-REQ-11 | `abc` puis Entrée | Le champ reprend la fréquence active ; la bande ne change pas | Test dans un navigateur |
| E01-REQ-12 | Image glissée d'un quart de sa largeur vers la droite | Elle suit la souris ; aucune commande avant le relâchement ; puis bande centrée sur 99,400 MHz | Test dans un navigateur, pour la courbe et le spectrogramme |
| E01-REQ-13 | 100 MHz, puis 100,3 MHz | La trace de chaque porteuse reste continue ; 0,3 MHz de noir à droite de l'ancien historique | Test dans un navigateur |
| E01-REQ-13 | Bande sans porteuse, par exemple 200 MHz | Bruit seul : aucune porteuse repliée dans la bande ; ancien historique noir | Test sur les lignes reçues et dans un navigateur |
| E01-REQ-14 | `23,999` et `1766,001`, puis `24` et `1766` | Deux refus avec « Hors limites : la SDR couvre 24 à 1766 MHz. » ; puis deux acceptations et message retiré | Tests aux limites, API et navigateur |
| E01-REQ-15 | Gain de 28 à 40 dB | 40,0 dB affichés ; porteuses à -28 et -48 dBFS, à 2 dB près | Test sur les lignes reçues et dans un navigateur |
| E01-REQ-15 | Gain absent de la liste, envoyé directement au backend | Refus ; le gain actif ne change pas | Test négatif |
| E01-REQ-16, 17 | Gain à 64 dB | Pas d'alerte ; pas de signal à 99,100 MHz | Test sur les lignes et l'état reçus |
| E01-REQ-16, 17 | Gain à 72 dB, puis 28 dB | Alerte en moins de 2 s et signal à 99,100 MHz au-dessus de -40 dBFS ; les deux disparaissent des nouvelles lignes en moins de 2 s | Test sur les lignes et l'état reçus, et dans un navigateur |
| AD-5 | Source de test avec 0,5 %, puis 2 % d'échantillons en butée | Pas d'alerte, puis alerte | Test automatisé |
| AD-6 | Deux pages ouvertes, réglage dans la première | La seconde affiche la nouvelle bande et le nouveau gain | Test dans un navigateur |
| E01-REQ-08 | Commande avec `Host` puis `Origin` inconnu | Deux refus ; aucun réglage changé | Tests négatifs |
| E01-REQ-05, 06 | Connexion en cours, puis liaison perdue | Fréquence, gain et glissement sans effet | Test dans un navigateur |
| Journal | Dix changements de bande et de gain | Ni `display_interrupted`, ni `samples_lost` | Test sur la sortie standard |

Verify: sur le Mac, sans SDR, lancer l'image et ouvrir l'interface. Saisir 100,3 : les deux porteuses gardent leur fréquence. Glisser l'image : elle suit la souris. Monter le gain à 72 dB : l'alerte et un faux signal à 99,100 MHz apparaissent. Revenir à 28 dB : ils disparaissent des nouvelles lignes.

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-spectre-sans-materiel/epic-spectre-sans-materiel.md, section Requirements
- design — _bmad-output/ux-spectre/EXPERIENCE.md#interactions
- design — _bmad-output/ux-spectre/EXPERIENCE.md#états
- design — _bmad-output/ux-spectre/EXPERIENCE.md#parcours
- design — _bmad-output/ux-spectre/mockups/key-spectre.html
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md (AD-3, AD-5, AD-6, AD-7, AD-8, AD-13)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md, à compléter avant les tests : commandes, limites, valeurs de gain et saturation

## Notes

- Decision: 2026-12-27 — limites de 24 à 1 766 MHz pour le simulateur ; E02 mettra celles de la vraie clé.
- Decision: 2026-12-27 — gain simulé de 0 à 80 dB, plus large que sur une vraie clé. À 50 dB, la porteuse la plus forte n'atteint que -18 dBFS et ne sature jamais.
- Decision: 2026-12-27 — alerte à partir de 1 % d'échantillons en butée ; seuil à revoir en E02 sur la vraie SDR. Essai du 2026-12-27 sur le modèle « tout amplifier, puis écrêter », bande de départ : 0 % à 64 dB, 0,04 % à 66 dB, 50 % à 68 dB, plus de 99,9 % à 72 dB. Faux signal à 99,100 MHz : absent à 66 dB, -32 dBFS à 68 dB, -22 dBFS à 72 dB.
- Decision: 2026-12-27 — une saisie illisible remet la fréquence active, sans message.
- Decision: 2026-12-27 — le message « Hors limites » reste jusqu'au prochain changement de bande accepté.
- Decision: 2026-12-27 — réglage visible en moins d'une seconde ; alerte affichée ou retirée en moins de 2 secondes.
