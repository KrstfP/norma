---
id: 1
type: story
title: "Observer un fichier IQ"
parent: epic-enregistrement-sigmf
covers: [E03-REQ-01, E03-REQ-02, E03-REQ-03, E03-REQ-04]
okrs: []
invariants: [INV-4]
context: [_bmad-output/ux-spectre/EXPERIENCE.md, _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md, _bmad-output/ux-spectre/mockups/key-spectre.html]
after: [epic-spectre-en-direct]
refined: false
hitl: false
risk: low
---

# Observer un fichier IQ

## Description

Le sponsor lance SDR Lab avec un enregistrement radio et observe son spectre en boucle, sans SDR. SDR Lab est son application web personnelle pour observer la radio. L'epic 1 affiche un signal simulé et l'epic 2 le signal de la SDR ; cette story ajoute une troisième source, le fichier.

- **Fichier :** un enregistrement SigMF contient deux fichiers, les échantillons IQ (`.sigmf-data`) et leur description (`.sigmf-meta`). La description donne la fréquence, la largeur de bande et le format.
- **Lecture :** le fichier défile à la vitesse d'origine, puis reprend au début. La fréquence et le gain sont désactivés, car ils ont été fixés à l'enregistrement.
- **Erreur :** si le fichier ne peut pas être lu, l'interface s'ouvre quand même et dit pourquoi.

## Requirements

- **E03-REQ-01 — Fréquence :** WHEN SDR Lab démarre avec un fichier SigMF, SDR Lab shall afficher chaque signal du fichier à la fréquence calculée depuis ses métadonnées, à un point de spectre près (largeur de bande / 2 048).
- **E03-REQ-01 — Largeur de bande :** SDR Lab shall afficher un axe des fréquences aussi large que la bande décrite par les métadonnées.
- **E03-REQ-01 — Formats :** SDR Lab shall lire les échantillons aux formats SigMF `cu8`, `ci16_le` et `cf32_le`.
- **E03-REQ-01 — Vitesse :** SDR Lab shall lire le fichier à la vitesse de l'enregistrement.
- **E03-REQ-01 — Source affichée :** WHILE la source est un fichier lisible, SDR Lab shall afficher « Fichier : `{file_name}` », sans le dossier.
- **E03-REQ-02 — Boucle :** WHEN la lecture atteint la fin du fichier, SDR Lab shall la reprendre au début sans action du sponsor.
- **E03-REQ-02 — Raccord :** WHEN la lecture reprend au début, SDR Lab shall afficher uniquement des signaux présents dans le fichier.
- **E03-REQ-03 — Commandes :** WHILE la source est un fichier, SDR Lab shall désactiver le champ de fréquence et le curseur de gain.
- **E03-REQ-03 — Glissement :** WHILE la source est un fichier, SDR Lab shall garder l'image en place quand le sponsor la fait glisser.
- **E03-REQ-03 — Commande directe :** IF une commande de fréquence ou de gain arrive au backend pendant la lecture d'un fichier, THEN SDR Lab shall la refuser.
- **E03-REQ-03 — Gain inconnu :** IF les métadonnées ne donnent pas le gain, THEN SDR Lab shall afficher « – dB ».
- **E03-REQ-04 — Interface disponible :** IF le fichier configuré est absent ou illisible, THEN SDR Lab shall continuer à servir l'interface.
- **E03-REQ-04 — Cause :** IF le fichier configuré est absent ou illisible, THEN SDR Lab shall afficher à la place du graphique le message du tableau ci-dessous.

| Cause | Message |
|---|---|
| Aucun fichier configuré | « Aucun fichier IQ configuré. » |
| `.sigmf-meta` ou `.sigmf-data` absent | « Fichier introuvable : `{file_name}` » |
| Lecture refusée par le système | « Lecture refusée : `{file_name}` » |
| Métadonnées illisibles, ou sans fréquence, largeur de bande ou format | « Métadonnées SigMF invalides : `{detail}` » |
| Format d'échantillons non pris en charge | « Format non pris en charge : `{format}` » |
| Plusieurs fréquences dans le fichier | « Fichier à plusieurs fréquences non pris en charge. » |
| Moins de 50 ms d'échantillons, durée d'une ligne | « Fichier vide ou trop court : `{file_name}` » |
| Largeur de bande inférieure à 40 960 Hz | « Largeur de bande trop faible : `{rate}` Hz. » |

## Invariants & Boundaries

- Binding invariants: `INV-4` (indépendance du matériel)
- Une erreur de fichier ne fait pas redémarrer le conteneur en boucle.
- Must not change: sans configuration, SDR Lab démarre sur la source simulée, avec les réglages de la story 1.2.
- Must not change: la boucle ne provoque ni coupure ni perte au journal.
- Hors de cette story : choix du fichier depuis l'interface, pause, avance et position de lecture, enregistrement avec REC (autre story de E03), palettes et curseur de lecture (story 1.4).

## Verification

Fichier de référence, généré par les tests : 2 secondes en `ci16_le`, centrées sur 433,920 MHz, 1 MHz de bande. Porteuse A à 434,120 MHz et -20 dBFS pendant tout le fichier. Porteuse B à 433,620 MHz et -40 dBFS pendant la première seconde seulement.

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
|---|---|---|---|
| E03-REQ-01 | Fichier de référence | A et B à leur fréquence, à 488 Hz près, et à leur niveau, à 2 dB près ; axe de 433,420 à 434,420 MHz | Test sur les lignes reçues et dans un navigateur |
| E03-REQ-01 | Même signal en `cu8`, puis en `cf32_le` | A à la même fréquence et au même niveau, à 2 dB près | Test sur les lignes reçues |
| E03-REQ-01 | Fichier dans un sous-dossier | « Fichier : `{file_name}` », sans le dossier | Test dans un navigateur |
| E03-REQ-01, 19 | Fichier de référence pendant 10 s | B présente 1 s, absente 1 s, en alternance ; période de 2 s, à 0,1 s près | Test sur les lignes reçues |
| E03-REQ-02 | Porteuse dont la phase saute entre la fin et le début du fichier | Sur 5 raccords, aucune ligne ne montre un niveau absent des autres lignes, à 3 dB près | Test sur les lignes reçues |
| E03-REQ-03 | Fréquence, gain et glissement | Champ et curseur désactivés ; image immobile ; aucune commande envoyée | Test dans un navigateur |
| E03-REQ-03 | Commande de fréquence, puis de gain, envoyée au backend | Deux refus ; état inchangé | Tests négatifs |
| E03-REQ-03 | Métadonnées sans gain | « – dB » | Test dans un navigateur |
| E03-REQ-04 | Un cas par ligne du tableau des messages | Message attendu à la place du graphique ; page toujours servie après 10 s ; processus non redémarré | Tests négatifs, API et navigateur |
| Journal | Cinq boucles | Ni `display_interrupted`, ni `samples_lost` | Test sur la sortie standard |
| Démarrage par défaut | Aucune configuration | « Source simulée », 100 MHz, 28 dB ; commandes actives | Tests des stories 1.1 et 1.2 |

Verify: sur le Mac, sans SDR, lancer l'image avec le fichier de référence. Les deux porteuses apparaissent à leur fréquence ; la plus faible revient une seconde sur deux. La fréquence et le gain sont désactivés. Relancer avec un nom de fichier inexistant : l'interface s'ouvre et affiche « Fichier introuvable ».

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-enregistrement-sigmf/epic-enregistrement-sigmf.md, section Requirements
- design — _bmad-output/ux-spectre/EXPERIENCE.md#interactions
- design — _bmad-output/ux-spectre/EXPERIENCE.md#états
- design — _bmad-output/ux-spectre/mockups/key-spectre.html
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md (AD-3, AD-5, AD-6, AD-7, AD-14)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md, à compléter avant les tests : configuration du fichier, état sans ligne de spectre, gain inconnu, source non réglable, code de refus et erreur de la source au journal

## Notes

- Open question: que montrer quand le fichier est saturé ? Le message actuel dit « baisse le gain », mais le gain est désactivé. Le sponsor, avant validation.
- Decision: 2026-12-27 — story déplacée de E01 à E03 par le sponsor : elle devient utile avec de vrais enregistrements. Le brouillon est à revoir au découpage de E03, avec un fichier produit par REC et la source active par défaut de E02.
- Assumption: gain absent des métadonnées affiché « – dB » ; le format SigMF de base ne prévoit pas de champ pour le gain.
- Assumption: un fichier à plusieurs fréquences est refusé avec un message. Les enregistrements de SDR Lab n'auront qu'une bande (INV-6).
- Assumption: textes des messages d'erreur du tableau ; la spec UX ne les donne pas.
- Assumption: après une erreur, le sponsor corrige le fichier puis relance SDR Lab ; pas de reprise automatique.
- Assumption: la somme de contrôle SigMF n'est pas vérifiée. Des échantillons modifiés s'affichent donc sans avertissement.
