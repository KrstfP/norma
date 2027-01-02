---
title: "SDR Lab"
template: brief
label: "Product Brief"
version: 2.0.0
status: draft
created: "2026-12-25"
updated: "2027-01-02"
sources:
  - ../cadrage/cadrage-sponsor.md
  - ../cadrage/decisions-sponsor.md
  - ../initiative-sdr-lab/initiative-sdr-lab.md
  - ../arch-sdr-lab/arch-spine-sdr-lab.md
---

# SDR Lab

Cette version remplace celle du 2026-12-25, centrée sur un POC à une seule SDR.

## Executive summary

SDR Lab est la station radio personnelle du sponsor, ingénieur logiciel. Il la construit lui-même pour comprendre ce qui se passe entre l'antenne et l'écran. Un récepteur fonctionne déjà : il affiche le spectre en direct et joue la radio FM avec le nom des stations.

Le projet passe maintenant d'un récepteur à une station de plusieurs récepteurs, actifs en même temps. Chacun suit un **profil de réception** : une SDR, une antenne et un filtrage choisis pour un usage. Une seule interface, celle de SDR Lab, les réunit tous.

La prochaine étape se construit sans nouveau matériel : connaître les satellites, filtrer ceux qui envoient des images météo, prévoir leurs passages et planifier leur réception. Viennent ensuite une SDR et une antenne dédiées, pour obtenir les images.

## Problem

Chaque usage radio demande sa propre antenne et son propre filtrage. Une SDR unique oblige à choisir : écouter la FM ou suivre les avions, jamais les deux. Un passage de satellite dure quelques minutes ; il est perdu si la SDR est occupée ou si personne n'est là pour lancer la réception.

Des outils existent pour chaque usage, chacun avec son interface. Le projet ne comble pas un manque du marché : il sert à apprendre, et à réunir ces usages dans une interface faite par le sponsor.

## Solution

| Profil | Ce que le sponsor obtient | Matériel | État |
|---|---|---|---|
| **Généraliste** | Explorer une bande, écouter la FM ; plus tard, la voix aéronautique et des capteurs | SDR et antenne actuelles | Spectre et FM livrés |
| **Satellite VHF** | Prévoir les passages, planifier une réception, voir l'image reçue, autour de 137 MHz | SDR dédiée, antenne dipôle ou QFH, à acheter | Prochaine étape |
| **Aviation** | Voir sur une carte les avions captés, en ADS-B | SDR dédiée, amplificateur filtré sur 1090 MHz, à acheter | Ensuite |
| **Satellite bande L** | Recevoir des images plus détaillées, vers 1,7 GHz | SDR dédiée et parabole, sans doute au jardin | Intention |

**Règles du produit**

- **Simultané :** les profils fonctionnent en même temps. Une SDR n'a qu'un usage à la fois.
- **Une seule interface :** le sponsor voit l'état de tous les récepteurs, puis ouvre celui qui l'intéresse.
- **Outils existants acceptés derrière l'interface :** décodeurs et calculs peuvent venir d'outils reconnus. Une interface externe n'est admise que si la refaire est vraiment trop complexe.
- **Panne isolée :** un récepteur absent ou en erreur n'arrête pas les autres.

**Un ou plusieurs Raspberry Pi.** La parabole au jardin pourrait demander un second Pi. La première version reste sur un seul Pi, mais rien ne doit supposer que tous les récepteurs y sont branchés. Le choix se fera avec le profil bande L.

## What makes it different

Construire soi-même, et réunir ses propres usages au même endroit. SDR++, OpenWebRX, `readsb` ou SatDump font déjà très bien chaque partie. Le projet ne revendique aucun autre avantage.

## Who it serves

Un seul utilisateur : le sponsor. Il écoute la radio pendant que la station attend le prochain satellite. Le soir, il regarde les passages du lendemain, en choisit un, et retrouve l'image à son retour.

## Success criteria

**Étape 1, sans matériel**

1. L'interface donne accès à tous les satellites du catalogue public. Un filtre par famille limite l'affichage et les calculs ; la famille météo montre ceux qui envoient des images, avec leur fréquence.
2. Elle liste les prochains passages de la famille choisie, vus de chez le sponsor : début, fin et hauteur maximale.
3. Les heures correspondent à une prévision publique, à une minute près.
4. Le sponsor planifie et annule une réception. Le planning survit à un redémarrage.
5. À l'heure prévue, l'enregistrement démarre et s'arrête seul, avec un récepteur simulé.

**Étape 2, avec la nouvelle SDR et son antenne**

6. Un passage réel planifié est enregistré, puis transformé en image après le passage, sans intervention. L'image s'affiche dans SDR Lab.
7. La FM reste écoutable pendant cette réception, sans coupure.
8. Débrancher une SDR n'arrête pas l'autre.

**Apprentissage :** le sponsor sait expliquer pourquoi un passage a donné une bonne ou une mauvaise image.

## Scope

**Ordre des étapes**

| Étape | Contenu | Achat |
|---|---|---|
| **1. Satellites, sans réception** | Catalogue, filtre météo, passages, planning | Aucun |
| **2. Satellite VHF** | Deux récepteurs simultanés, enregistrement du passage, image | SDR et antenne 137 MHz |
| **3. Aviation** | Avions sur une carte, en ADS-B | SDR et amplificateur filtré |
| **4. Bande L** | À réévaluer, y compris son coût | SDR, parabole et pointage |

Deux ajouts au profil généraliste peuvent s'intercaler, par exemple en attendant du matériel :

- **Voix aéronautique :** pilotes et contrôleurs, en AM, entre 118 et 137 MHz. Elle utilise la SDR actuelle, à la place de la FM pendant l'écoute.
- **Capteurs :** météo et humidité des plantes, une dizaine environ, sur une seule bande (433 ou 868 MHz). Un relevé permanent aura sa propre SDR, ce que le sponsor accepte ; ce sera alors un profil à part.

**Enregistrement :** il n'y a pas de bouton REC. Chaque réception planifiée enregistre les IQ ; l'image est reconstruite ensuite.

**Anciens epics**

| Epic | Décision |
|---|---|
| Enregistrement SigMF | Remplacé par l'enregistrement des passages |
| Réglages de la FFT | Retiré : aucun besoin exprimé |
| Écoute aéronautique | Gardée comme ajout au profil généraliste |
| Avions, Satellites météo | Remplacés par les profils aviation et satellite VHF |

**L'ancien POC est clos**, sans REC (sponsor, 2027-01-02). L'heure d'affichage continu n'a jamais été démontrée ; elle devient un préalable à l'étape 2, comme l'anomalie de la clé.

**Exclu :** toute émission radio ; les bandes radioamateurs, pour l'instant ; l'ouverture de l'interface sur Internet ; l'usage par d'autres personnes.

## Risks

| Risque | Réponse |
|---|---|
| **Peu de satellites :** les NOAA n'émettent plus en 137 MHz. Restent Meteor-M [N2-3](https://space.oscar.wmo.int/satellites/view/meteor_m_n2_3), qui fonctionne avec des limites, et [N2-4](https://space.oscar.wmo.int/satellites/view/meteor_m_n2_4), donnés opérationnels en janvier 2026 | Vérifier leur état juste avant d'acheter |
| **Données externes :** les orbites viennent de [CelesTrak](https://celestrak.org/usage-policy.php), qui limite les téléchargements. Les fréquences peuvent venir de [SatNOGS DB](https://wiki.satnogs.org/DB), libre sous condition de citer la source | Garder une copie locale ; rester utilisable sans Internet |
| **Clé actuelle instable :** la lecture a échoué deux fois en 20 minutes, cause inconnue (anomalie `e8-s3-237dd24-A1`) | La traiter avant l'étape 2 : un échec pendant un passage peut abîmer l'image |
| **Limites du Pi 5 :** processeur, USB et alimentation ne sont mesurés qu'avec une SDR | Essai avec deux SDR au début de l'étape 2 |
| **Bande L exigeante :** selon [un guide](https://sgcderek.github.io/blog/beginner-hrpt-guide.html) ancien, il faut environ 2,6 MHz de bande, contre 2,4 aujourd'hui. Il faut aussi [suivre le satellite avec la parabole](https://www.rtl-sdr.com/hackrf-receiving-hrpt-weather-satellite-images) | Étude séparée avant tout achat |

## Vision

Chaque profil apporte une notion de radio : orbites et décodage d'image pour les satellites, décodage numérique pour les avions, micro-ondes et pointage pour la bande L. À terme, la station reçoit seule ce qui a été planifié, à partir d'antennes placées où elles captent le mieux.

## Open questions

| Question | Qui | Quand |
|---|---|---|
| Deux passages se chevauchent : lequel garder ? | Le sponsor | PRD |
| Combien de temps garder les IQ d'un passage après l'image ? | Le sponsor | PRD |
| Quelles familles de satellites, et laquelle à l'ouverture ? | Le sponsor | PRD |
| Cadre légal de l'écoute de la voix aéronautique : non vérifié | Le sponsor | Avant cet ajout |
| Décoder avec SatDump, ou autrement ? | Architecture | Avant l'étape 2 |
| Accès par le réseau privé Tailscale : élargir la règle « réseau local uniquement » ? | Le sponsor | PRD |
| Dipôle ou QFH, et quelle SDR ? | Le sponsor | Avant l'étape 2 |
| Quels capteurs, sur quelle bande, et avec quel historique ? | Le sponsor | Avant les capteurs |
