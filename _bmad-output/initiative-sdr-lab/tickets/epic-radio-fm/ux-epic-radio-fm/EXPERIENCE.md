---
title: "Onglet Radio : expérience"
status: final
created: "2026-12-29"
updated: "2026-12-29"
sources:
  - DESIGN.md
  - ../epic-radio-fm.md
  - ../arch-epic-radio-fm/arch-epic-radio-fm.md
  - ../../../../ux-spectre/EXPERIENCE.md
---

# Onglet Radio : expérience

Ce contrat couvre l'[epic Radio FM](../epic-radio-fm.md) (CAP-7). Il complète le contrat de l'[onglet Spectre](../../../../ux-spectre/EXPERIENCE.md). L'aspect est dans [DESIGN.md](DESIGN.md). Ces deux contrats prévalent sur la [maquette](mockups/key-radio.html).

## Écran

Navigateur sur Mac uniquement, comme l'onglet Spectre. À 1280 × 720, tout l'écran tient sans défilement.

| Zone | Contenu |
|---|---|
| Onglets | Spectre, Radio |
| Alertes | Saturation et refus, sous les onglets, comme dans l'onglet Spectre |
| Afficheur, en haut à gauche | Fréquence de la station, témoins STEREO, MONO et MUET |
| Afficheur, en haut à droite | Analyseur du son |
| Afficheur, dessous | Nom RDS, texte RDS, puis échelle FM |
| Réglages, à droite | Station, Volume, Graves, Aigus, Muet, Mono |
| Ligne du spectrogramme | Consigne, source, échantillons perdus, gain |
| Spectrogramme | Bande reçue de 2,4 MHz ; un repère encadre la station écoutée |

La maquette ne montre ni les alertes, ni la source, ni les échantillons perdus.

## Choix de la station

| Geste | Effet |
|---|---|
| Cliquer sur le spectrogramme | L'interface demande la station sous le curseur. |
| Cliquer sur l'échelle FM | L'interface demande la station sous le curseur, de 87,5 à 108 MHz. |
| Saisir une fréquence dans Station, puis Entrée | L'interface demande cette station. Virgule et point sont acceptés. |
| Appuyer sur Échap dans Station | Le champ reprend la station en cours. |
| Survoler le spectrogramme ou l'échelle FM | La fréquence sous le curseur s'affiche. |

- L'interface arrondit la fréquence demandée au 0,1 MHz le plus proche.
- Le backend choisit la bande reçue (AD-17). Le spectrogramme ne se glisse pas dans cet onglet.
- Si la bande change, l'historique se décale comme dans l'onglet Spectre.
- Sur l'échelle FM, l'aiguille montre la station et la zone claire montre la bande reçue.

## Réglages du son

| Réglage | Plage | Départ | Effet |
|---|---|---|---|
| Volume | 0 à 100 | 60 | Règle le niveau du son |
| Graves | -10 à +10 dB, par pas de 1 | 0 dB | Un double-clic remet 0 dB |
| Aigus | -10 à +10 dB, par pas de 1 | 0 dB | Un double-clic remet 0 dB |
| Muet | Oui ou non | Non | Coupe le son sans changer le volume |
| Mono | Oui ou non | Non | Mélange les deux voies ; réduit le souffle d'une station faible |

Le navigateur applique ces réglages et les conserve d'une session à l'autre (AD-19). Le gain règle la SDR, pas le son : il garde les règles de l'onglet Spectre.

Le spectrogramme utilise la palette choisie dans l'onglet Spectre.

## Témoins

| Témoin | Allumé quand |
|---|---|
| STEREO | La station diffuse en stéréo et Mono est désactivé |
| MONO | Mono est activé |
| MUET | Muet est activé |

Une SDR absente ou une liaison perdue éteint les trois témoins.

## Analyseur du son

- L'analyseur affiche 28 barres, de 40 Hz à 15 kHz, des graves à gauche aux aigus à droite.
- Un segment clair retient la crête de chaque barre, puis redescend.
- Le trait orange montre le réglage des graves et des aigus. Il est plat à 0 dB.
- La mesure se fait après Mono, Graves et Aigus, et avant Volume et Muet. Les barres bougent donc encore quand le son est muet.
- Sans son reçu, les barres sont vides.
- Le navigateur calcule l'analyseur ; le backend n'envoie rien de plus.

## États

| État | Afficheur | Son et commandes |
|---|---|---|
| Connexion en cours | « Connexion au Raspberry Pi… » | Pas de son ; station et gain désactivés |
| En écoute | Nom et texte RDS | Actifs |
| Nouvelle station | « En attente du nom de la station… » ; texte vide | Le son de la nouvelle station démarre |
| Station sans RDS | Même affichage que « Nouvelle station », sans limite de temps | Actifs |
| Aucune station à cette fréquence | Même affichage que « Station sans RDS » | Souffle |
| Son bloqué par le navigateur | Affichage normal ; barres vides | « ▶ Écouter » remplace « Muet » ; un clic lance le son |
| Fréquence hors de 87,5 à 108 MHz | « Une station FM va de 87,5 à 108 MHz. » à la place du texte RDS | La station en cours continue |
| SDR absente | « SDR not found », puis « Vérifie que la clé est branchée au Raspberry Pi. » | Pas de son ; station et gain désactivés |
| SDR en erreur | Message réel de la SDR | Pas de son ; station et gain désactivés |
| Liaison perdue | « Connexion au Raspberry Pi perdue. Nouvelle tentative… » | Pas de son ; station et gain désactivés |
| Retour de la SDR ou de la liaison | Station précédente | Le son reprend seul |
| Radio refusée à l'ouverture | L'onglet Spectre reste affiché, avec le message du backend en alerte | Inchangés |
| Source simulée | « Source simulée » | Le simulateur n'émet aucune vraie station (AD-20) |
| Saturation | Alerte de l'onglet Spectre | Actifs |

Quand la station ou le gain sont désactivés, le volume, les graves, les aigus, Muet et Mono restent réglables. L'afficheur garde la dernière fréquence.

## Changement d'onglet

- Ouvrir Radio change le mode du backend et lance le son.
- Ouvrir Spectre arrête le son et garde la bande en cours.
- Toutes les pages ouvertes affichent l'onglet du mode actif (AD-16). Une page passée à Radio sans clic peut afficher « ▶ Écouter ».

## Parcours

Écouter une station et la reconnaître :

1. Le sponsor ouvre l'onglet Radio. La dernière station démarre, ou 100 MHz la première fois.
2. Il voit un signal fort sur le spectrogramme et clique dessus. Le repère se place, le son change.
3. Le nom de la station s'affiche, puis son texte. **Il sait enfin à qui appartient ce signal.**
4. Il clique à l'autre bout de l'échelle FM. La bande reçue se déplace et une nouvelle station démarre.
5. Il monte les graves : le trait orange se plie et les barres de gauche montent.

Échec : la station souffle. Le sponsor active Mono, puis règle le gain. Si la clé est débranchée, la cause s'affiche et la radio reprend seule au retour.
