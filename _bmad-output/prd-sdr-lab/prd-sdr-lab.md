---
title: "SDR Lab"
template: prd
label: "Initiative PRD"
version: 1.9.0
status: final
created: "2026-12-25"
updated: "2026-12-27"
sources:
  - ../brief-sdr-lab/brief-sdr-lab.md
  - ../cadrage/cadrage-sponsor.md
  - ../cadrage/decisions-sponsor.md
  - ../ux-spectre/EXPERIENCE.md
---

# SDR Lab

## Table of Contents

- [Problem and users](#problem-and-users)
- [OKRs](#okrs)
- [Scope and non-goals](#scope-and-non-goals)
- [Invariants](#invariants)
- [Shared nouns and seams](#shared-nouns-and-seams)
- [Journeys](#journeys)
- [Capabilities Matrix](#capabilities-matrix)
- [Epic map](#epic-map)
- [Deferred decisions and risks](#deferred-decisions-and-risks)

## Problem and users

Ce PRD s'adresse au sponsor et aux agents qui construisent SDR Lab. Il s'appuie sur le [brief](../brief-sdr-lab/brief-sdr-lab.md), le [cadrage](../cadrage/cadrage-sponsor.md) et les [décisions du sponsor](../cadrage/decisions-sponsor.md).

Le sponsor, ingénieur logiciel et futur radioamateur, veut comprendre ce qui se passe entre l'antenne et l'écran en construisant son propre outil. SDR Lab est une application web personnelle, servie par un Raspberry Pi 3 auquel la SDR est branchée. Il en est le seul utilisateur.

## OKRs

**Objectif 1 — Mieux comprendre la radio en l'observant.** Le POC vaut le coup si le sponsor comprend mieux l'effet des changements de gain et voit quels signaux il peut capter avec cette SDR et cette antenne.

| ID | Mesure | Passable | Good | Excellent | Comment on mesure | Epics |
|---|---|---|---|---|---|---|
| OKR-1 | **Effet du gain** | Décrire l'effet d'un gain trop bas, correct et trop haut sur une station FM | Prédire l'effet avant de changer le gain, sur 3 bandes | Choisir du premier coup un gain adapté à une bande inconnue | Carnet d'observation du sponsor | E02 |
| OKR-2 | **Signaux identifiés** | 3 | 8, sur 3 bandes | 15, sur 5 bandes | Carnet : fréquence, type, gain utilisé | E02, E04, E05, E06 |

**Objectif 2 — Un outil auquel se fier pendant l'observation.**

| ID | Mesure | Passable | Good | Excellent | Comment on mesure | Epics |
|---|---|---|---|---|---|---|
| OKR-3 | **Affichage sans interruption** | 1 h (brief) | 4 h | 24 h | Journal de l'application sur le Pi 3 | E01, E02 |
| OKR-4 | **Échantillons perdus sur 1 h** | 1 % | 0,1 % | 0 | Compteur de l'application | E02, E03 |

**Réussite du POC :** les sept [critères du brief](../brief-sdr-lab/brief-sdr-lab.md#success-criteria) restent valables. Les mesures ci-dessus les complètent.

**Critères d'arrêt du POC**

- **Technique :** le Pi 3 ne tient pas une heure d'affichage continu, même avec une largeur de bande réduite à environ 1 MHz. Le sponsor arrête ou fait revoir l'architecture.
- **Intérêt :** après cinq sessions d'observation, le sponsor n'a rien appris de nouveau sur le gain ni sur les signaux. Il n'enchaîne pas sur les autres onglets.

**Contre-mesure de OKR-2 :** nombre de signaux du carnet qui disparaissent quand on baisse le gain, donc probablement créés par la saturation.

## Scope and non-goals

- **Périmètre du PRD :** tout SDR Lab. Le POC est l'onglet Spectre ; Écoute, Avions et Satellites météo viennent après. Détail : [brief](../brief-sdr-lab/brief-sdr-lab.md).
- **Ajouts au POC par rapport au brief :** échelle en dBFS, fréquence et niveau sous le curseur, gain de la SDR affiché et réglable, alerte de saturation, échantillons perdus, courbe de spectre au-dessus du spectrogramme, choix de la palette du spectrogramme.
- **Enregistrement :** IQ au format SigMF. Aucun usage des enregistrements n'est défini pour l'instant ; le sponsor verra plus tard.
- **Plus tard :** mesure du SNR ; réglage de la FFT depuis l'interface (E07).
- **Exclu :** toute émission ; balayage plus large que la bande de la SDR ; SDR branchée en USB sur le Mac ; exposition de l'interface sur Internet.

## Invariants

- **INV-1 — Disque jamais saturé :** IF l'espace libre du disque d'enregistrement est inférieur ou égal à la réserve configurée (20 Go par défaut), THEN SDR Lab shall arrêter l'enregistrement en conservant un fichier SigMF lisible.
- **INV-2 — Un seul mode actif :** SDR Lab shall exécuter un seul mode à la fois.
- **INV-3 — Réception seule :** SDR Lab shall recevoir des signaux sans jamais en émettre. (brief)
- **INV-4 — Indépendance du matériel :** SDR Lab shall fonctionner avec une source simulée ou un fichier IQ pour toute fonction qui n'exige pas de SDR. (cadrage, 5.3)
- **INV-5 — Erreurs visibles :** IF la SDR est absente, en erreur ou débranchée en cours de session, THEN SDR Lab shall afficher la cause réelle dans l'interface.
- **INV-6 — Une bande par enregistrement :** IF le sponsor demande un changement de mode ou de bande pendant un enregistrement, THEN SDR Lab shall refuser ce changement.
- **INV-7 — Réseau local uniquement :** SDR Lab shall servir l'interface uniquement sur le réseau local, sans mot de passe.

## Shared nouns and seams

| Nom | Définition | États | Référence |
|---|---|---|---|
| **Source IQ** | Origine des échantillons : simulée, fichier ou SDR | Disponible, absente, en erreur | SDR Lab |
| **Mode** | Usage actif, un par onglet | Actif, inactif | SDR Lab |
| **Bande observée** | Fréquence centrale et largeur de bande | — | SDR Lab |
| **Gain** | Amplification réglée sur la SDR | — | SDR |
| **Enregistrement** | Fichiers SigMF : données IQ et description | En cours, terminé | Disque |

| Frontière | Ce qui passe | Qui la possède |
|---|---|---|
| SDR en USB | Échantillons IQ, réglages, erreurs | Fabricant et pilote |
| Disque externe | Enregistrements SigMF | Sponsor |
| Navigateur | Interface, spectre, commandes | Sponsor |
| Données orbitales (E06) | Prévisions de passage | Service externe, à choisir en E06 |

## Journeys

**UJ-1 — Observer une bande en direct.** Le sponsor ouvre l'interface dans son navigateur.

```mermaid
flowchart TD
  A[Ouvrir l'interface] --> B{SDR opérationnelle ?}
  B -- Non détectée --> C[Message « SDR not found »]
  B -- Autre problème --> D[Message d'erreur réel de la SDR]
  B -- Oui --> E[Spectrogramme en temps réel sur la bande par défaut]
  E --> F[Changer de bande, dans les limites de la SDR]
  F --> G[Le spectrogramme suit la nouvelle bande]
  G --> F
```

E01 apporte le spectrogramme, ainsi que le changement de bande et de gain sur la source simulée. E02 apporte l'état de la SDR, ses erreurs et ces mêmes réglages sur la SDR.

## Capabilities Matrix

| ID | Capability | Owning Epics | OKRs Moved |
|---|---|---|---|
| CAP-1 | **Visualiser le spectre** | E01, E02, E07 | OKR-1, OKR-2, OKR-3 |
| CAP-2 | **Piloter la SDR** | E02 | OKR-1, OKR-2, OKR-4 |
| CAP-3 | **Enregistrer les IQ** | E03 | OKR-4 |
| CAP-4 | **Écouter la bande aéronautique** | E04 | OKR-2 |
| CAP-5 | **Suivre les avions** | E05 | OKR-2 |
| CAP-6 | **Recevoir les images météo** | E06 | OKR-2 |

## Epic map

**POC : E01 à E03.** Commencer par E01 : son spectrogramme ne demande aucune SDR et valide la chaîne complète jusqu'au navigateur. En parallèle, un essai de performance avec la SDR branchée au Pi 3 vérifie que le Pi suit le débit, sans attendre E02.

### E01: Spectre sans matériel

CAP-1. Le sponsor voit le spectrogramme et la courbe de spectre dans son navigateur, depuis une source simulée. Il change de bande et de gain. Vérification : un signal simulé apparaît à la bonne fréquence, y compris après un changement de bande ; un gain trop haut déclenche l'alerte de saturation. Fait avancer OKR-3. Ne dépend d'aucun epic.

Saved for this epic:
- Échelle en dBFS ; fréquence et niveau sous le curseur.
- Choix de la palette du spectrogramme.
- Source simulée : fréquence et gain réglables, saturation reproduite avec son alerte.
- Écran, états et textes : [spec UX de l'onglet Spectre](../ux-spectre/EXPERIENCE.md).

### E02: Spectre en direct

CAP-1, CAP-2. Sur le Pi 3, le sponsor observe la bande reçue par la SDR, change de bande et de gain, et voit l'état de la SDR. Vérification : une station FM connue apparaît à la bonne fréquence. Fait avancer OKR-1 à OKR-4. Dépend de E01.

Saved for this epic:
- Bande par défaut affichée dès l'ouverture ; changement dans les limites de la SDR.
- « SDR not found » si elle est absente, sinon le vrai message d'erreur.
- Alerte de saturation sur le signal de la SDR ; échantillons perdus.

### E03: Enregistrement SigMF

CAP-3. Le sponsor démarre et arrête un enregistrement IQ avec REC, puis l'observe en choisissant le fichier au lancement. Vérification : l'application relit le fichier comme source au lancement. Fait avancer OKR-4. Dépend de E02.

Saved for this epic:
- Gain noté dans l'enregistrement ; répertoire fixé par la configuration.
- Si possible, taille du fichier affichée en temps réel.
- Lecture d'un fichier IQ, reprise de E01 le 2026-12-27 : fréquence et gain désactivés ; lecture en boucle.
- Pas d'écran de relecture.

### E04: Écoute aéronautique

CAP-4. Le sponsor écoute avions et tour de contrôle à partir de fréquences mémorisées. Vérification : une communication est audible dans le navigateur. Fait avancer OKR-2. Dépend de E02.

### E05: Avions

CAP-5. Le sponsor voit la position des avions captés par la SDR. Vérification : un avion affiché correspond à un suivi public. Fait avancer OKR-2. Dépend de E02.

### E06: Satellites météo

CAP-6. Le sponsor sait quand passe un satellite et sur quelle fréquence, puis récupère ses images. Vérification : une image d'un passage réel s'affiche. Fait avancer OKR-2. Dépend de E02.

### E07: Réglages de la FFT

CAP-1. Le sponsor règle les paramètres de FFT depuis l'interface. Vérification : le spectre reflète le nouveau réglage. Fait avancer OKR-2. Dépend de E02.

## Deferred decisions and risks

| ID | Question | Qui tranche | Quand |
|---|---|---|---|
| OQ-1 | **Design system :** fermée, shadcn/ui retenu ([architecture](../arch-sdr-lab/arch-spine-sdr-lab.md), AD-10) | Le sponsor, avec l'accord de l'UX et de l'architecture | Tranché le 2026-12-25 |
| OQ-2 | **Cadre légal** de l'écoute aéronautique | Le sponsor | Avant E04 |
| OQ-3 | **Modèle de clé et antennes** exacts | Le sponsor | Avant l'essai sur le Pi, pendant E01 |
| OQ-4 | **Satellites actifs** en LRPT | E06 | Au lancement de E06 |
| OQ-5 | **Usage des enregistrements** | Le sponsor | Après E03 |

| Risque | Réponse |
|---|---|
| Le Pi 3 ne suit pas le débit de la SDR | Essai de performance sur le Pi dès E01 ; critère d'arrêt technique |
| L'antenne limite les signaux captés | Relever les antennes (OQ-3) et noter les essais dans le carnet |
