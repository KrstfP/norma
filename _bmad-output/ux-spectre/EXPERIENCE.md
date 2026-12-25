---
title: "Onglet Spectre : expérience"
status: final
created: "2026-12-25"
updated: "2026-12-25"
---

# Onglet Spectre : expérience

Ce contrat couvre E01 et E02 du [PRD](../prd-sdr-lab/prd-sdr-lab.md). Il prévaut sur la maquette en cas d'écart. Composants : shadcn/ui ([architecture](../arch-sdr-lab/arch-spine-sdr-lab.md), AD-10).

## Écran

Navigateur sur Mac uniquement. Aucune adaptation au téléphone ni à la tablette.

De haut en bas, sur toute la largeur :

| Zone | Contenu |
|---|---|
| Onglets | Spectre, Écoute, Avions, Satellites météo. Les onglets non construits restent masqués. |
| Bandeau | Fréquence centrale (MHz), gain (dB), place réservée à REC (E03), palette, légende des couleurs, état de la SDR, échantillons perdus |
| Alerte | Saturation, visible seulement quand elle se produit |
| Courbe de spectre | Niveau en dBFS selon la fréquence |
| Axe des fréquences | Commun à la courbe et au spectrogramme |
| Spectrogramme | Ligne la plus récente en haut ; le temps descend |

## Interactions

| Geste | Effet |
|---|---|
| Saisir une fréquence puis Entrée | L'interface change de bande. Virgule et point sont acceptés. |
| Glisser la courbe ou le spectrogramme | L'image suit la souris ; la SDR reçoit la fréquence au relâchement. Les bords inconnus restent noirs pendant le geste. |
| Déplacer le curseur de gain | Le gain change ; sa valeur s'affiche en dB. Gain manuel uniquement, sur les valeurs acceptées par la SDR. |
| Choisir une palette | Les couleurs du spectrogramme et de la légende changent ; les niveaux restent identiques. |
| Survoler la courbe ou le spectrogramme | Une ligne verticale montre la fréquence et le niveau actuel sous le curseur. |

Au changement de bande, l'historique se décale pour que chaque signal reste à sa fréquence ; la partie inconnue est noire.

À la fin d'un fichier IQ, la lecture reprend au début, en boucle.

## Couleur

- La couleur du spectrogramme représente uniquement le niveau en dBFS, avec une légende toujours visible.
- L'échelle va de -100 à -10 dBFS et reste fixe : un changement de gain se voit donc à l'écran.
- Le sponsor choisit la palette dans le bandeau : Inferno, Viridis, Classique SDR ou Gris.
- Inferno est la palette par défaut. Le choix est conservé d'une session à l'autre.
- Un changement de palette recolore aussi l'historique affiché.

## États

| État | Affichage | Commandes |
|---|---|---|
| Connexion en cours | « Connexion au Raspberry Pi… » | Désactivées |
| En direct | « SDR détectée » | Actives |
| SDR absente | « SDR not found », puis « Vérifie que la clé est branchée au Raspberry Pi. » | Désactivées |
| SDR en erreur | Message réel de la SDR, sans reformulation | Désactivées |
| SDR débranchée en cours de session | Même affichage que l'absence ou l'erreur ; reprise automatique au retour | Désactivées |
| Liaison avec le Pi perdue | « Connexion au Raspberry Pi perdue. Nouvelle tentative… » | Désactivées |
| Source simulée (E01) | « Source simulée » | Actives : le simulateur applique la fréquence et le gain, saturation comprise |
| Fichier IQ (E01) | « Fichier : `{file_name}` » | Fréquence et gain désactivés |
| Saturation | « Saturation : baisse le gain. Certains signaux affichés peuvent être faux. » | Actives |
| Fréquence hors limites | « Hors limites : la SDR couvre `{min}` à `{max}` MHz. » ; l'ancienne fréquence reste active | Actives |
| Échantillons perdus | « Échantillons perdus : `{count}` » | Actives |
| Enregistrement en cours (E03) | Changement de bande refusé (INV-6) | Fréquence désactivée |

## Parcours

Observer une bande en direct (UJ-1) :

1. Le sponsor ouvre l'interface sur son Mac. La bande FM autour de 100 MHz s'affiche sans réglage.
2. Il survole un signal et lit sa fréquence : il reconnaît une station.
3. Il monte le gain. Les signaux faibles sortent du bruit.
4. Il monte encore. L'alerte de saturation apparaît, avec de nouveaux signaux.
5. Il baisse le gain. Ces signaux disparaissent : ils étaient faux. **C'est le moment où l'outil lui apprend quelque chose.**

Échec : si la SDR manque à l'étape 1, l'état « SDR absente » remplace le graphique.

## Hypothèses

Ces choix n'ont pas été confirmés un par un par le sponsor.

| Sujet | Hypothèse |
|---|---|
| Gain | Manuel uniquement, sur les valeurs acceptées par la SDR |
| Échelle de couleurs | Bornes de -100 à -10 dBFS, à ajuster sur la vraie SDR |
| Palette | Inferno par défaut, choix conservé d'une session à l'autre, historique recoloré |
| SDR débranchée | Reprise automatique au retour |
| Liaison avec le Pi | Textes de connexion et de reconnexion |
