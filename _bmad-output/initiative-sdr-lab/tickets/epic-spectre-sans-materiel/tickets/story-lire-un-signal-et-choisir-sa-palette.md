---
id: 4
type: story
title: "Lire un signal et choisir sa palette"
parent: epic-spectre-sans-materiel
covers: [E01-REQ-22, E01-REQ-23, E01-REQ-24, E01-REQ-25]
okrs: []
invariants: [INV-4]
context: [_bmad-output/ux-spectre/EXPERIENCE.md, _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md, _bmad-output/ux-spectre/mockups/key-spectre.html]
after: [2]
refined: true
hitl: false
risk: low
---

# Lire un signal et choisir sa palette

## Description

Le sponsor lit la fréquence et le niveau d'un signal en le survolant, et choisit les couleurs qui le montrent le mieux. SDR Lab est son application web personnelle pour observer la radio. Aujourd'hui, il doit estimer ces valeurs sur les axes, et le spectrogramme n'a qu'un jeu de couleurs.

- **Lecture :** une ligne verticale suit la souris sur la courbe et le spectrogramme. À côté, un texte donne la fréquence et le niveau actuel.
- **Palette :** le bandeau propose quatre jeux de couleurs. Un changement recolore la légende et tout l'historique, sans toucher aux niveaux.
- **Mémoire :** le navigateur garde le dernier choix.

## Requirements

- **E01-REQ-22 — Ligne :** WHILE le sponsor survole la courbe ou le spectrogramme, SDR Lab shall afficher sous la souris une ligne verticale qui traverse les deux.
- **E01-REQ-22 — Fréquence :** WHILE le sponsor survole la courbe ou le spectrogramme, SDR Lab shall afficher la fréquence sous la souris en MHz avec trois décimales, à un pixel de l'écran près.
- **E01-REQ-22 — Niveau :** WHILE le sponsor survole la courbe ou le spectrogramme, SDR Lab shall afficher en dBFS, sans décimale, le niveau de la ligne de spectre la plus récente à cette fréquence.
- **E01-REQ-22 — Pic :** WHERE un pixel de l'écran couvre plusieurs points du spectre, SDR Lab shall afficher le niveau le plus haut de ces points.
- **E01-REQ-22 — Souris immobile :** WHEN une nouvelle ligne de spectre arrive, SDR Lab shall mettre à jour le niveau affiché sans mouvement de la souris.
- **E01-REQ-22 — Bord de l'écran :** SDR Lab shall garder le texte de lecture entièrement visible sur toute la largeur du graphique.
- **E01-REQ-22 — Niveau inconnu :** IF la souris se trouve sur un bord noir pendant un glissement, THEN SDR Lab shall afficher « – dBFS » à la place du niveau.
- **E01-REQ-22 — Sortie :** WHEN la souris quitte le graphique, SDR Lab shall retirer la ligne et le texte.
- **E01-REQ-22 — Liaison absente :** WHILE la liaison avec le backend n'est pas établie, SDR Lab shall masquer la ligne et le texte.
- **E01-REQ-23 — Choix :** SDR Lab shall proposer dans le bandeau les palettes Inferno, Viridis, Classique SDR et Gris.
- **E01-REQ-23 — Défaut :** IF aucun choix valable n'est enregistré dans le navigateur, THEN SDR Lab shall appliquer Inferno.
- **E01-REQ-24 — Légende :** WHEN le sponsor choisit une palette, SDR Lab shall recolorer la légende.
- **E01-REQ-24 — Historique :** WHEN le sponsor choisit une palette, SDR Lab shall recolorer toutes les lignes du spectrogramme en moins d'une seconde.
- **E01-REQ-24 — Niveaux :** WHEN le sponsor choisit une palette, SDR Lab shall garder l'échelle de -100 à -10 dBFS.
- **E01-REQ-25 — Palette conservée :** WHEN le sponsor rouvre l'interface dans le même navigateur, SDR Lab shall appliquer la dernière palette choisie.

## Invariants & Boundaries

- Binding invariants: `INV-4` (indépendance du matériel)
- La palette est désactivée comme les autres commandes pendant la connexion et pendant une coupure (E01-REQ-05, E01-REQ-06).
- Le frontend applique la palette ; le backend ne la connaît pas (AD-10).
- Must not change: le glissement continue de changer la bande ; une fréquence inconnue reste noire dans toutes les palettes ; la courbe garde sa couleur.
- Must not change: ni la lecture ni un changement de palette ne provoque de coupure au journal.
- Hors de cette story : lecture du niveau d'une ancienne ligne, repères, zoom, échelle de couleurs réglable, clavier et écran tactile pour la lecture.

## Verification

Source simulée au démarrage : 100 MHz, 28 dB, porteuses à 100,600 MHz (-40 dBFS) et 99,700 MHz (-60 dBFS). Fenêtre de 1 280 pixels de large, soit environ 0,002 MHz par pixel.

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
|---|---|---|---|
| E01-REQ-22 | Souris sur chaque porteuse, sur la courbe puis sur le spectrogramme | 100,600 et 99,700 MHz, à 0,002 MHz près ; -40 et -60 dBFS, à 2 dB près ; ligne sur les deux zones | Test dans un navigateur |
| E01-REQ-22 | Souris immobile sur 100,600 MHz ; gain de 28 à 40 dB au clavier | Le niveau passe à -28 dBFS, à 2 dB près | Test dans un navigateur |
| E01-REQ-22 | Souris immobile sur le bas du spectrogramme après ce changement de gain | Niveau actuel, pas celui de l'ancienne ligne survolée | Test dans un navigateur |
| E01-REQ-22 | Premier puis dernier pixel du graphique | Texte entièrement visible ; 98,800 et 101,200 MHz, à 0,002 MHz près | Test dans un navigateur |
| E01-REQ-22 | Glissement d'un quart de la largeur vers la droite, puis souris sur le bord noir | « – dBFS » après le relâchement, avant l'arrivée de la nouvelle bande ; la bande change au relâchement | Test dans un navigateur |
| E01-REQ-22 | Souris hors du graphique, puis liaison coupée pendant un survol | Ni ligne ni texte | Test dans un navigateur |
| E01-REQ-23 | Premier lancement, puis valeur inconnue dans le stockage du navigateur | Inferno dans les deux cas ; quatre choix proposés | Test dans un navigateur |
| E01-REQ-24 | Chaque palette, avec un historique qui couvre deux bandes | Couleurs attendues aux niveaux connus, sur la première et la dernière ligne ; légende assortie ; parties inconnues noires | Test sur les pixels et test unitaire des couleurs |
| E01-REQ-24 | Changement de palette pendant un survol | Fréquence et niveau inchangés, à 2 dB près | Test dans un navigateur |
| E01-REQ-25 | Viridis, puis page rechargée | Viridis sur la liste, la légende et le spectrogramme | Test dans un navigateur |
| E01-REQ-05, 06 | Connexion en cours, puis liaison perdue | Choix de palette désactivé | Test dans un navigateur |
| Journal | Dix changements de palette et 10 s de survol | Aucun `display_interrupted` | Test sur la sortie standard |

Verify: sur le Mac, sans SDR, lancer l'image et ouvrir l'interface. Survoler la porteuse la plus forte : environ 100,600 MHz et -40 dBFS. Choisir Viridis : la légende et tout l'historique changent de couleur. Recharger la page : Viridis est toujours actif.

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-spectre-sans-materiel/epic-spectre-sans-materiel.md, section Requirements
- design — _bmad-output/ux-spectre/EXPERIENCE.md#interactions
- design — _bmad-output/ux-spectre/EXPERIENCE.md#couleur
- design — _bmad-output/ux-spectre/EXPERIENCE.md#états
- design — _bmad-output/ux-spectre/mockups/key-spectre.html
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md (AD-10)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md, section Écran, à compléter avant les tests : noms accessibles de la palette et du texte de lecture

## Notes

- Decision: 2026-12-27 — sur une ancienne ligne du spectrogramme, le niveau affiché reste celui de maintenant, comme l'écrit la spec UX (« niveau actuel »).
- Decision: 2026-12-27 — le choix de palette est une liste déroulante nommée « Palette » ; la spec UX fixe sa place, pas sa forme.
- Decision: 2026-12-27 — le choix est gardé par navigateur. Un autre navigateur ou un autre Mac garde le sien.
- Decision: 2026-12-27 — Classique SDR et Gris reprennent les couleurs de la maquette ; Viridis et Inferno sont celles de Matplotlib. En Gris, un niveau de -100 dBFS ou moins est noir, comme une partie inconnue ; le bruit simulé, vers -92 dBFS au gain par défaut, reste visible.
