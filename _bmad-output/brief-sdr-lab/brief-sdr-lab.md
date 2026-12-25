---
title: "SDR Lab"
template: brief
label: "Product Brief"
version: 1.5.0
status: final
created: "2026-12-25"
updated: "2026-12-25"
sources:
  - ../cadrage/cadrage-sponsor.md
  - ../cadrage/decisions-sponsor.md
---

# SDR Lab

## Executive summary

SDR Lab est une application web personnelle pour découvrir la radio. Le sponsor, ingénieur logiciel et futur radioamateur, la construit lui-même pour comprendre ce qui se passe entre l'antenne et l'écran. Des logiciels comparables existent ; l'intérêt est de construire le sien.

Le POC tient en une phrase : ouvrir son navigateur, choisir une fréquence centrale et voir en continu le spectrogramme de l'activité radio, sur toute la largeur de bande de la SDR. Un bouton REC enregistre les échantillons IQ bruts. Le POC tourne sur un Raspberry Pi 3 auquel la SDR est branchée.

Viendront ensuite l'écoute aéronautique, les positions d'avions et les images de satellites météo, chacun dans son onglet.

## Problem

Le sponsor veut devenir radioamateur et apprendre la radio en construisant lui-même son outil. Des logiciels existants couvrent déjà une partie du besoin : le projet ne comble pas un manque du marché, il sert à comprendre ce qui se passe entre l'antenne et l'écran.

## Solution

Une application web personnelle, servie par un Raspberry Pi 3 auquel la SDR est branchée. Elle s'organise en onglets, un par usage :

| Onglet | Ce qu'il permet |
|---|---|
| Spectre | Observer une bande en continu sur un spectrogramme, choisir la fréquence centrale, enregistrer les IQ ; plus tard, régler les paramètres de FFT |
| Écoute | Écouter la bande aéronautique (avions, tour de contrôle) comme une radio, à partir d'une liste de fréquences mémorisées |
| Avions | Voir la position des avions |
| Satellites météo | Savoir quand passe un satellite et sur quelle fréquence l'écouter, puis récupérer ses images |

## What makes it different

SDR++, GQRX et OpenWebRX offrent déjà des fonctions comparables. L'intérêt est de construire soi-même et de réunir ses propres usages dans une seule interface. Le projet ne revendique aucun autre avantage.

## Who it serves

Un seul utilisateur : le sponsor, ingénieur logiciel expérimenté et futur radioamateur. Il ouvre l'interface dans son navigateur, explore une bande et reconnaît peu à peu ce qu'il y voit.

## Success criteria

Le POC est réussi si, sur le Raspberry Pi 3 avec la SDR branchée :

1. l'interface s'affiche dans le navigateur ;
2. l'utilisateur choisit la fréquence centrale depuis l'interface ;
3. le spectrogramme s'affiche en continu sur toute la largeur de bande de la SDR, autour de cette fréquence ;
4. une station FM connue apparaît à la bonne fréquence ;
5. l'affichage tient une heure sans interruption ;
6. le bouton REC enregistre les IQ dans un fichier que l'application sait relire ;
7. l'interface indique si la SDR est détectée ou non.

Souhaité, sans conditionner la réussite : pendant l'enregistrement, la taille du fichier s'affiche et augmente en temps réel.

## Scope

**POC :** l'onglet Spectre.

- Choix de la fréquence centrale par un curseur ou équivalent.
- Spectrogramme continu sur la largeur de bande maximale de la SDR, soit environ 2,4 MHz, valeur usuelle d'une RTL-SDR à mesurer sur le Pi.
- État de la SDR visible dans l'interface : détectée ou non.
- Bouton REC pour démarrer et arrêter l'enregistrement des IQ. À 2,4 MHz, compter environ 17 Go par heure (échantillons de 8 bits), soit de l'ordre de 29 heures sur les 500 Go libres du disque externe.
- Répertoire d'enregistrement fixé par la configuration de l'application, sans choix depuis l'interface.
- Si possible, taille du fichier affichée en temps réel pendant l'enregistrement.
- Fonctionnement sans matériel avec une source simulée ou un fichier IQ, comme l'exige le [cadrage](../cadrage/cadrage-sponsor.md). Le fichier à lire se choisit au lancement de l'application.

**Après le POC :** écoute aéronautique, positions d'avions, satellites météo, réglage des paramètres de FFT depuis l'interface.

**Exclu :** toute émission radio ; le balayage d'une plage plus large que la bande de la SDR ; la SDR branchée en USB sur le Mac.

**Matériel disponible :** Raspberry Pi 3 (1 Go de RAM), clé Nooelec RTL-SDR v5, disque externe de 1 To dont environ 500 Go libres.

## Vision

Chaque onglet ajoute une notion de radio : démodulation AM pour l'écoute, décodage numérique ADS-B pour les avions, prévision de passage et décodage d'image pour les satellites.

Les satellites NOAA n'émettent plus d'images APT depuis août 2025. L'onglet météo viserait donc les Meteor-M N2-3 et N2-4, en LRPT autour de 137 MHz ([état en 2026](https://www.sdrstore.eu/rtl-sdr-weather-satellite-reception-2026-what-still-works/)), à reconfirmer avant de lancer ce travail.

## Open questions

- Design system : le sponsor souhaite shadcn/ui. À examiner avec le choix du frontend, encore à l'état d'hypothèse (React et TypeScript), lors de l'UX et de l'architecture.
- Cadre légal de l'écoute aéronautique dans le pays d'utilisation : aucune source officielle trouvée à ce stade. À vérifier par le sponsor avant l'onglet Écoute.
- Modèle exact de la clé Nooelec et antennes fournies : à relever par le sponsor avant le premier essai sur matériel.
- Critère d’arrêt du POC : à fixer par le sponsor au moment du PRD.
