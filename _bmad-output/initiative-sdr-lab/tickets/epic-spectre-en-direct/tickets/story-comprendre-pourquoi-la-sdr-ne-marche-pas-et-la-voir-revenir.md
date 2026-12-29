---
id: 2
type: story
title: "Comprendre pourquoi la SDR ne marche pas, et la voir revenir"
parent: epic-spectre-en-direct
covers: [E02-REQ-18, E02-REQ-19, E02-REQ-20, E02-REQ-21, E02-REQ-22, E02-REQ-23, E02-REQ-24, E02-REQ-25, E02-REQ-26]
okrs: []
invariants: [INV-4, INV-5]
context: [_bmad-output/ux-spectre/EXPERIENCE.md, _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md, _bmad-output/arch-sdr-lab/contrat-interface.md, README.md]
after: [1]
refined: true
hitl: true
risk: medium
---

# Comprendre pourquoi la SDR ne marche pas, et la voir revenir

## Description

Quand la SDR ne marche pas, le sponsor lit la vraie cause dans son navigateur, puis l'affichage reprend seul. SDR Lab est son application web personnelle ; elle tourne sur un Raspberry Pi 3 auquel une clé de réception radio, la SDR, est branchée. Aujourd'hui, une clé absente ou débranchée arrête l'application : le navigateur annonce une liaison perdue avec le Pi, ce qui est faux.

- **Cause :** une clé absente donne « SDR not found » ; une clé présente mais inutilisable, par exemple occupée par un autre programme, donne le message du pilote.
- **Attente :** l'application reste ouverte, commandes désactivées, et cherche la clé.
- **Reprise :** au retour de la clé, le signal revient avec la même bande et le même gain.

Le sponsor recrée le conteneur sur le Pi, puis débranche et rebranche la clé pour la vérification finale.

## Requirements

- **E02-REQ-18 — SDR absente :** IF aucune SDR n'est détectée, THEN SDR Lab shall afficher « SDR not found », puis « Vérifie que la clé est branchée au Raspberry Pi. » à la place du graphique.
- **E02-REQ-19 — SDR en erreur :** IF la SDR est présente mais ne fonctionne pas, THEN SDR Lab shall afficher le message réel de la SDR, sans reformulation, à la place du graphique.
- **E02-REQ-20 — SDR débranchée :** IF la SDR est débranchée en cours de session, THEN SDR Lab shall afficher l'état absent ou en erreur en moins de 5 s.
- **E02-REQ-21 — Interface disponible :** WHILE la SDR est absente ou en erreur, SDR Lab shall continuer à servir l'interface.
- **E02-REQ-22 — Commandes :** WHILE la SDR est absente ou en erreur, SDR Lab shall désactiver les commandes.
- **E02-REQ-23 — Reprise :** WHEN la SDR redevient disponible, SDR Lab shall reprendre l'affichage en moins de 10 s sans action du sponsor.
- **E02-REQ-24 — Réglages repris :** WHEN l'affichage reprend après une absence ou une erreur de la SDR, SDR Lab shall appliquer la dernière fréquence et le dernier gain actifs.
- **E02-REQ-25 — Journal :** WHEN la SDR devient absente, en erreur ou de nouveau disponible, SDR Lab shall écrire l'événement, sa cause et son heure UTC dans le journal.
- **E02-REQ-26 — Spectrogramme vide :** WHEN l'affichage reprend après une absence ou une erreur de la SDR, SDR Lab shall repartir d'un spectrogramme vide.

## Invariants & Boundaries

- Binding invariants: `INV-4` (indépendance du matériel), `INV-5` (erreurs visibles)
- Must not change: la source simulée et ses tests ; la CI fonctionne sans SDR ni pilote.
- Must not change: un réglage refusé par une SDR qui fonctionne garde l'affichage et suit E02-REQ-14 (story 1).
- Must not change: une liaison perdue avec le Pi affiche « Connexion au Raspberry Pi perdue. Nouvelle tentative… ».
- Must not change: au démarrage de l'application, la SDR prend 100 MHz et son gain le plus bas (E02-REQ-04).
- Hors de cette story : garder les réglages après un redémarrage de l'application ; réparer la cause à la place du sponsor.

## Verification

« Pilote simulé » : le remplaçant du pilote de la SDR créé pour la story 1, à compléter avec l'absence, l'erreur et le retour de la clé.

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
|---|---|---|---|
| E02-REQ-18, 21 | Démarrage sans clé, puis ouverture de l'interface | « SDR not found », puis « Vérifie que la clé est branchée au Raspberry Pi. » à la place du graphique | Test avec pilote simulé, dans un navigateur, puis sponsor sur le Pi |
| E02-REQ-19 | Clé présente, ouverture refusée avec un message choisi | Ce message exact à la place du graphique ; pas de « SDR not found » | Test avec pilote simulé, dans un navigateur |
| E02-REQ-19 | Clé présente qui n'envoie plus rien | État en erreur affiché ; l'application tourne toujours | Test avec pilote simulé |
| E02-REQ-20 | Clé retirée en réception : une fois la lecture échoue, une fois elle se tait | État absent ou en erreur en moins de 5 s dans les deux cas ; plus de « SDR détectée » | Test avec pilote simulé, puis sponsor sur le Pi |
| E02-REQ-21 | Page rechargée pendant l'absence, puis pendant l'erreur | La page s'ouvre et affiche la cause ; même processus qu'avant | Test avec pilote simulé, dans un navigateur |
| E02-REQ-22 | Absence, puis erreur | Fréquence, gain, palette et glissement inactifs | Test dans un navigateur |
| E02-REQ-22 | Commande HTTP envoyée pendant l'absence | Refus ; les derniers réglages actifs ne changent pas | Test avec pilote simulé |
| E02-REQ-23 | Clé de retour après une absence, puis après une erreur | Signal et « SDR détectée » en moins de 10 s, sans geste ni rechargement | Test avec pilote simulé, puis sponsor sur le Pi |
| E02-REQ-23 | Démarrage sans clé, puis clé branchée | Signal à 100 MHz, au gain le plus bas, en moins de 10 s | Test avec pilote simulé, puis sponsor sur le Pi |
| E02-REQ-24 | 101,3 MHz et un gain intermédiaire, puis retrait et retour, deux fois de suite | Les deux mêmes réglages, appliqués à la clé et affichés | Test avec pilote simulé, puis sponsor sur le Pi |
| E02-REQ-25 | Absence de 30 s, puis retour ; même essai avec une erreur | Un événement par changement, avec cause et heure UTC, sans répétition à chaque tentative | Test du journal avec pilote simulé |
| Coupure au journal | Clé retirée 30 s, page ouverte, puis clé de retour | Un `display_interrupted`, puis un `display_resumed` pour cette page | Test du journal avec pilote simulé |
| E02-REQ-26 | Signal affiché, clé retirée puis de retour | Aucune ligne d'avant l'absence dans le spectrogramme ; seules les nouvelles lignes apparaissent | Test avec pilote simulé, dans un navigateur, puis sponsor sur le Pi |
| Pertes | 1 000 échantillons perdus, puis absence de 30 s et retour | Total toujours à 1 000 | Test avec pilote simulé |
| INV-4 | Suites de E01 et de la story 1, sans SDR ni pilote | Toutes réussies | CI |
| INV-5 | Chacun des cas d'absence et d'erreur ci-dessus | La cause est lisible dans l'interface, sans ouvrir le journal | Mêmes tests |

Verify: sur le Pi, clé débranchée, lancer l'application et ouvrir l'interface : « SDR not found » s'affiche. Brancher la clé : le signal arrive en moins de 10 s. Choisir une station et un gain, puis débrancher la clé : la cause s'affiche en moins de 5 s. La rebrancher, d'abord sur le même port USB, puis sur un autre : le signal revient en moins de 10 s, avec la même bande, le même gain et un spectrogramme vide, sans toucher au conteneur ni à la page.

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-spectre-en-direct/epic-spectre-en-direct.md, section Requirements
- design — _bmad-output/ux-spectre/EXPERIENCE.md#états
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md (AD-1, AD-3, AD-6, AD-9)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md
- installation sur le Pi — README.md, section Application SDR Lab

## Notes

- Decision: 2026-12-28 — cause affichée en moins de 5 s, reprise en moins de 10 s, derniers réglages repris, temps sans SDR non compté comme perte (epic).
- Decision: 2026-12-29 — après la reprise, le spectrogramme repart vide (sponsor).
- Decision: 2026-12-29 — une SDR absente ou en erreur est une coupure d'affichage dans le journal, comme le contrat le définit ; le nouvel événement de la SDR en donne la cause (sponsor).
- Decision: 2026-12-29 — risque moyen (sponsor).
- Assumption: sur le Pi, la commande d'installation actuelle ne donne au conteneur que la clé présente à son démarrage. Une clé rebranchée change d'adresse USB et risque de rester invisible. À essayer en premier ; la commande du README est à corriger dans cette story si c'est confirmé.
- Contrainte : l'arrêt actuel après 5 s sans échantillon est trop lent pour E02-REQ-20.
- Contrat d'interface à compléter avant les tests : distinction entre absence et erreur, état envoyé avant la première ligne de spectre et sans limites connues, refus d'une commande sans SDR, événements du journal. La phrase sur l'arrêt de l'application après 5 s est à retirer.
