---
title: "Architecture de l'epic Radio FM"
template: arch-epic
label: "Epic Technical Design"
version: 1.1.0
status: final
created: "2026-12-29"
updated: "2026-12-29"
sources:
  - ../epic-radio-fm.md
  - ../../../initiative-sdr-lab.md
  - ../../../../arch-sdr-lab/arch-spine-sdr-lab.md
  - ../../../../arch-sdr-lab/contrat-interface.md
  - ../../../../ux-spectre/EXPERIENCE.md
  - ../ux-epic-radio-fm/EXPERIENCE.md
---

# Architecture de l'epic Radio FM

## Table of Contents

- [Context and inherited spine](#context-and-inherited-spine)
- [Codebase grounding](#codebase-grounding)
- [Story seam contracts](#story-seam-contracts)
- [Component and state flows](#component-and-state-flows)
- [Invariants and decisions](#invariants-and-decisions)
- [Spine impact and deferred](#spine-impact-and-deferred)
- [Open questions](#open-questions)
- [Assumptions](#assumptions)

## Context and inherited spine

L'[epic Radio FM](../epic-radio-fm.md) porte l'écoute FM et RDS (CAP-7) et fait avancer les signaux identifiés (OKR-2). Il dépend de la réception livrée par E02.

| Hérité de l'[architecture](../../../../arch-sdr-lab/arch-spine-sdr-lab.md) | Effet ici |
|---|---|
| Cœur sans framework (AD-2) | Démodulation et RDS en NumPy, dans `core` |
| Source par blocs (AD-3) | La radio lit les mêmes blocs que le spectre, sans nouveau port |
| Acquisition qui n'attend personne (AD-4) | Tampon audio borné par navigateur |
| État détenu par le backend (AD-6) | Mode, station et RDS viennent de l'état |
| HTTP pour régler, IQ jamais envoyés (AD-7) | Le backend démodule et envoie du son |
| FFT limitée à l'affichage (AD-11) | Inchangé : seule la radio traite tout le signal |

Invariants concernés : un seul mode (INV-2), réception seule (INV-3), indépendance du matériel (INV-4), erreurs visibles (INV-5), réseau local (INV-7).

## Codebase grounding

| Module livré | Ce que l'epic en fait |
|---|---|
| `core/usecases/observe_spectrum.py` | Son thread `_compute` reçoit chaque bloc ; la radio s'y branche |
| `core/usecases/tune_receiver.py` | Applique la fréquence centrale choisie pour la station |
| `core/domain/iq.py` | `to_complex` et les champs `lost_samples` et `restarted` servent à la démodulation |
| `adapters/inbound/web/` | Nouvelles commandes, nouveau WebSocket audio, état complété |
| `adapters/outbound/simulated/` | Inchangé (AD-20) |
| `backend/tests/acceptance/serve_with_test_source.py` | Lance déjà l'application sur une source de test ; modèle pour la station FM de test |
| `frontend/src/components/SignalView.tsx` | Réutilisé en petit ; un simple clic n'y a encore aucun effet |
| `frontend/src/signal/link.ts` | Ignore déjà un message binaire de type inconnu |

**Coût mesuré.** Un [prototype](evidence/fm_cost.py) démodule une station stéréo de test avec 27 à 30 dB de séparation entre les voies. Il ne décode pas le RDS : seul le filtrage de sa bande est compté. Résultats en part d'un cœur, sur le [Pi 3](evidence/fm_cost-results-pi3.txt) et sur la [machine de développement](evidence/fm_cost-results.txt) :

| Étape | Pi 3, 2,4 Méch/s | Pi 3, 1,2 Méch/s | Développement, 2,4 Méch/s |
|---|---|---|---|
| Extraction de la station et démodulation | 90,3 % | 52,0 % | 9,2 % |
| Stéréo et bande RDS | 9,1 % | 9,2 % | 0,8 % |
| Spectre, 8 FFT par ligne | 10,2 % | 10,2 % | 1,8 % |
| **Total** | **109,7 %** | **71,4 %** | **11,8 %** |

Le calcul tient dans un seul thread, donc au plus un cœur : à 2,4 Méch/s, le Pi 3 perdrait des échantillons. Le sponsor garde 2,4 Méch/s et remplace le Pi 3 par un Pi 5, attendu le 2026-12-31. La charge du Pi 5 n'est pas encore mesurée.

## Story seam contracts

Cette section ira dans le [contrat d'interface](../../../../arch-sdr-lab/contrat-interface.md) avec la première story concernée. Le sponsor n'en a pas validé les détails.

**Commandes HTTP**

| Requête | Effet | Refus |
|---|---|---|
| `PUT /api/mode`, `{"mode": "spectrum"}` ou `{"mode": "fm_radio"}` | Change de mode | 422 `invalid_command` ; vers `fm_radio` : 503 `source_unavailable`, 422 `setting_refused`, 409 `sample_rate_not_supported` |
| `PUT /api/radio/station`, `{"frequency_hz": 105500000}` | Choisit la station ; le backend place la fréquence centrale | 409 `wrong_mode` ; 422 `frequency_out_of_range` ; 422 `setting_refused` ; 503 `source_unavailable` |

- Une station va de 87,5 à 108 MHz.
- À l'ouverture de la radio, le backend reprend la dernière station choisie depuis son démarrage, ou 100 MHz.
- Le retour en mode `spectrum` est toujours accepté et garde la bande en cours.
- Un refus ne change ni le mode ni la station.

En mode `fm_radio`, `PATCH /api/receiver` accepte le gain et refuse `center_frequency_hz` avec 409 `wrong_mode`.

**État JSON, champs ajoutés**

```json
{"mode": "fm_radio",
 "radio": {"station_frequency_hz": 105500000, "stereo_pilot": true,
           "rds": {"name": "STATION", "text": "Texte diffusé"}}}
```

- `radio` vaut `null` en mode `spectrum`.
- `rds.name` et `rds.text` valent `null` tant que rien n'est reçu, et après chaque changement de station.

**WebSocket audio** : `/ws/audio`, mêmes contrôles d'origine que `/ws`. Messages binaires, petit-boutistes :

| Position | Type | Champ |
|---|---|---|
| 0 | uint8 | Version du format : 1 |
| 1 | uint8 | Type de message : 2 |
| 2 | uint16 | Nombre d'instants `n` : 2 400, soit 50 ms |
| 4 | uint32 | `packet_number`, croissant de 1 en 1 ; un saut signale du son jeté |
| 8 | int16 × 2 × `n` | Gauche et droite entrelacées, à 48 kHz |

Débit : environ 1,5 Mbit/s par navigateur.

## Component and state flows

```mermaid
flowchart LR
  SRC[IqSource] --> CALC[Thread de calcul]
  CALC --> SPEC[LineBuilder] --> WS["/ws : lignes et état"]
  CALC -->|mode fm_radio| FM[FmReceiver]
  FM --> AUD["/ws/audio : son stéréo"]
  FM --> RDS[RdsDecoder] --> WS
  WS --> UI[Poste de radio]
  AUD --> TONE[Navigateur : mono, graves, aigus] --> VOL[Navigateur : volume, muet] --> HP[Haut-parleurs]
  TONE --> ANA[AnalyserNode] --> UI
```

| Situation | Comportement |
|---|---|
| SDR absente ou en erreur | Le son s'arrête, la cause s'affiche, la radio reprend seule sur la même station |
| Échantillons perdus | `FmReceiver` repart proprement au bloc suivant ; le son a un trou |
| Navigateur en retard | Le backend jette ses paquets audio les plus anciens au-delà de 1 s |
| Changement de station | Le backend vide le RDS et le son en attente |
| Aucune station à cette fréquence | Souffle, comme sur un poste ; pas de RDS |

## Invariants and decisions

### AD-15 — Démodulation dans le backend

- **Binds:** E08
- **Prevents:** du traitement radio réparti entre Python et TypeScript.
- **Rule:** `core/domain` extrait la station, démodule la FM, sépare la stéréo, applique la désaccentuation de 50 µs et décode le RDS, avec NumPy seul. Le débit de la source est un multiple de 240 kHz ; sinon, le backend refuse le mode `fm_radio`. Un trop-plein de calcul jette des blocs entiers, comptés comme perdus (AD-4).
- **Why:** La chaîne reste testable en CI sans navigateur ni SDR (INV-4).

### AD-16 — Le mode appartient au backend

- **Binds:** all
- **Prevents:** deux onglets ou deux pages qui règlent la SDR chacun de leur côté.
- **Rule:** Le backend exécute un seul mode, `spectrum` ou `fm_radio`, et le publie dans l'état (INV-2). Ouvrir un onglet demande son mode. Toutes les pages affichent l'onglet du mode actif. Quitter la radio arrête le son.

### AD-17 — Station distincte de la fréquence centrale

- **Binds:** E08
- **Prevents:** une station posée sur la raie centrale de la clé, et une bande qui saute à chaque clic.
- **Rule:** L'interface envoie seulement la fréquence de la station. Le backend garde la fréquence centrale si la station en est distante de 150 kHz au moins, et reste à 200 kHz au moins du bord de la bande. Sinon, il place la fréquence centrale 300 kHz sous la station.

### AD-18 — Son PCM sur un WebSocket séparé

- **Binds:** E08, E04
- **Prevents:** du son jeté par la règle de confirmation des lignes de spectre (AD-12).
- **Rule:** Le backend envoie du PCM 16 bits à 48 kHz sur `/ws/audio`. Le navigateur programme chaque paquet avec `AudioBufferSourceNode`, garde environ 300 ms d'avance et se recale quand cette avance sort de 100 à 600 ms.
- **Why:** `AudioWorklet` exige HTTPS, que le Pi ne sert pas. Le débit tient sur un réseau local, donc aucun codec n'est ajouté.

### AD-19 — Réglages d'écoute dans le navigateur

- **Binds:** E08
- **Prevents:** une charge inutile sur le Pi, un volume partagé entre deux pages et un analyseur qui se vide quand le son est muet.
- **Rule:** Le backend envoie toujours les deux voies. Le navigateur applique mono, graves, aigus, volume et muet avec Web Audio, et garde ces choix dans `localStorage`. Un `AnalyserNode`, branché après mono, graves et aigus et avant volume et muet, alimente l'[analyseur du son](../ux-epic-radio-fm/EXPERIENCE.md#analyseur-du-son). Muet met le gain de sortie à zéro, sans suspendre l'`AudioContext` ni arrêter les paquets. Le backend n'envoie rien pour l'analyseur.
- **Why:** La moyenne des deux voies annule le souffle propre à la stéréo ; le mono n'a donc rien à demander au Pi.

### AD-20 — Simulateur figé, signaux de test hors du produit

- **Binds:** E03 à E08
- **Prevents:** un simulateur qui imite chaque émetteur et grossit à chaque epic.
- **Rule:** Le simulateur du produit garde ses deux porteuses et son bruit. Aucun epic ne lui ajoute un type de signal. Le signal FM de test (stéréo et RDS) est un générateur dans `backend/tests/`, fourni par `create_app` (AD-14). Un signal trop complexe à générer vient d'un enregistrement IQ réel, une fois E03 livré.
- **Why:** Un générateur sert à un seul décodeur et disparaît avec lui.
- **Limite :** sans clé, l'application lancée normalement ouvre l'onglet Radio mais n'y fait entendre aucune vraie station. La réception réelle se vérifie sur le Pi.

## Spine impact and deferred

Reporté dans l'architecture générale le 2026-12-29, sauf les deux dernières lignes.

| Élément de l'architecture | Mise à jour |
|---|---|
| Décisions reportées | « Transport audio vers le navigateur » est réglé par AD-18, pour E04 aussi |
| Capability map | Ajouter E08 et ses décisions |
| Stack et environnements, AD-11 | Le Pi 5 remplace le Pi 3 : refaire la mesure, puis viser environ 59 FFT par ligne avec `SDRLAB_FFTS_PER_LINE` |
| Ticket de l'epic et OKR-3 | Ils nomment le Pi 3 : à passer au Pi 5 (Sofia) |
| Contrat d'interface | Ajouter mode, station, état `radio` et `/ws/audio` |

Reporté :

| Sujet | Qui | Quand |
|---|---|---|
| Découpage en stories | Sofia | Après ce document |

## Open questions

| Question | Qui répond | Bloque |
|---|---|---|
| Quelle part d'un cœur le prototype prend-il sur le Pi 5, à 2,4 Méch/s ? Objectif : 50 % au plus. Au-delà de 80 %, revoir le débit ou le calcul | Le sponsor, à l'arrivée du Pi 5 | L'acceptation, pas le code |
| Le Pi 5 a-t-il aussi la marge pour 59 FFT par ligne ? Radio comprise, le Pi 3 demanderait environ 160 % d'un cœur | Le sponsor, avec la même mesure | Le réglage de l'affichage (AD-11) |

## Assumptions

Le sponsor n'a pas confirmé ces valeurs une par une. Chacune se change sans revoir le reste.

| Sujet | Hypothèse |
|---|---|
| Station (AD-17) | 150 kHz du centre, 200 kHz du bord, 300 kHz de décalage |
| Son (AD-18) | 300 ms d'avance, recalage hors de 100 à 600 ms, 1 s au plus en attente dans le backend |
| Analyseur (AD-19) | `fftSize` de 8 192, soit environ 6 Hz par point à 48 kHz : la première des 28 barres, vers 40 Hz, ne couvre qu'environ 9 Hz |
| Première station | 100 MHz |
| Charge du Pi 5 | Seuils de 50 % et 80 % d'un cœur |
| Contrat | Noms des commandes, des champs et des codes de refus |
