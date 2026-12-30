---
title: "Architecture de SDR Lab"
template: arch-spine
label: "Architecture Spine"
version: 1.0.0
status: final
created: "2026-12-25"
updated: "2026-12-29"
sources:
  - ../prd-sdr-lab/prd-sdr-lab.md
  - ../ux-spectre/EXPERIENCE.md
  - ../cadrage/cadrage-sponsor.md
  - ../cadrage/decisions-sponsor.md
  - ../test-artifacts/test-design/test-design-epic-1.md
---

# Architecture de SDR Lab

## Table of Contents

- [Context and inherited invariants](#context-and-inherited-invariants)
- [Coupling radar](#coupling-radar)
- [Design paradigm and boundaries](#design-paradigm-and-boundaries)
- [Invariants and decisions](#invariants-and-decisions)
- [Consistency conventions](#consistency-conventions)
- [Stack](#stack)
- [Structural seed and operations](#structural-seed-and-operations)
- [Contract index](#contract-index)
- [Capability map](#capability-map)
- [Explicitly deferred decisions](#explicitly-deferred-decisions)
- [Open questions](#open-questions)
- [Hypothèses](#hypothèses)

## Context and inherited invariants

Ce document fixe ce que les epics doivent partager. Il s'appuie sur le [PRD](../prd-sdr-lab/prd-sdr-lab.md), la [spec UX](../ux-spectre/EXPERIENCE.md) et le [cadrage](../cadrage/cadrage-sponsor.md). E01 et E02 sont livrés. E08, la radio FM, est le prochain epic ; il a sa [propre architecture](../initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md), avec AD-15 à AD-20.

**Matériel :** un Raspberry Pi 5, attendu le 2026-12-31, remplace le Pi 3 (sponsor, 2026-12-29). Les mesures faites sur le Pi 3 restent citées comme telles. Le débit reste à 2,4 Méch/s.

| Exigence du PRD | Effet sur l'architecture |
|---|---|
| Affichage sans interruption (OKR-3) : 1 h passable, 4 h good | Un retard du navigateur ne bloque jamais l'acquisition (AD-4) |
| Échantillons perdus sur 1 h (OKR-4) : 1 % passable, 0,1 % good | Pertes comptées à chaque étape (AD-5) |
| Un seul mode actif (INV-2), indépendance du matériel (INV-4) | Un port unique pour toutes les sources (AD-3) |
| Erreurs visibles (INV-5) | État de la source transmis à l'interface (AD-6) |
| Une bande par enregistrement (INV-6), disque jamais saturé (INV-1) | Règles tenues par le cœur, pas par l'interface |
| Réseau local uniquement, sans mot de passe (INV-7) | Contrôle de l'origine des requêtes (AD-8) |

## Coupling radar

| Signal | Epics | Réponse |
|---|---|---|
| Fréquence et gain attachés aux échantillons | E01, E02, E03 | Portés par chaque bloc IQ (AD-3) |
| Saturation, simulée ou réelle | E01, E02 | Calculée une seule fois, dans le cœur (AD-5) |
| Un seul mode actif, plusieurs onglets | E01, E02, E04 à E08 | Le mode appartient au backend (AD-16) |
| Son vers le navigateur | E04, E08 | PCM sur un WebSocket séparé (AD-18) |
| Signaux de test | E03 à E08 | Simulateur figé, générateurs dans les tests (AD-20) |
| Fichier enregistré relu comme source | E01, E03 | Même format SigMF en lecture et en écriture |

## Design paradigm and boundaries

Architecture hexagonale (cadrage, 5.2), dans un seul processus Python.

```mermaid
flowchart LR
  UI[Navigateur] <--> WEB[adapters/inbound/web]
  WEB --> IN[Ports entrants]
  IN --> UC[Cas d'utilisation]
  UC --> DOM[Domaine : bande, gain, FFT, saturation]
  UC --> OUT[Ports sortants]
  SIM[Simulateur] -.implémente.-> OUT
  FILE[Fichier IQ] -.implémente.-> OUT
  SDR[RTL-SDR] -.implémente.-> OUT
  REC[Enregistreur SigMF] -.implémente.-> OUT
```

| Élément | Responsabilité |
|---|---|
| Domaine | Types (`IqBlock`, `SpectrumLine`, `ReceiverSettings`) et calculs : FFT, dBFS, saturation |
| Cas d'utilisation | Observer, régler la bande et le gain, enregistrer |
| Ports entrants | Ce que l'interface peut demander |
| Ports sortants | `IqSource` (E01), `RecordingSink` (E03) |
| Adaptateurs | Web, simulateur, fichier, RTL-SDR, SigMF |
| `bootstrap` | Lit la configuration, choisit la source, assemble le tout |

Le frontend n'est pas hexagonal : il isole seulement la réception des données et le dessin des composants React.

## Invariants and decisions

### AD-1 — Un seul processus Python [ADOPTED]

- **Binds:** all
- **Prevents:** un protocole interne et deux démarrages à coordonner pour un seul utilisateur.
- **Rule:** Le backend acquiert le signal, le traite et sert l'interface dans un seul processus. L'acquisition tourne dans son propre thread.
- **À revoir si :** la charge web fait perdre plus de 0,1 % des échantillons sur une heure, ou un plantage du pilote coupe l'interface.

### AD-2 — Dépendances vers le cœur [ADOPTED]

- **Binds:** all
- **Prevents:** un cœur lié à FastAPI, au pilote ou au disque.
- **Rule:** `core` importe uniquement la bibliothèque standard et NumPy. `import-linter` bloque la CI si un module de `core` importe un adaptateur ou un framework.

### AD-3 — Un port de source par blocs [ADOPTED]

- **Binds:** E01, E02, E03
- **Prevents:** des sources incompatibles et des lignes de spectre placées à la mauvaise fréquence.
- **Rule:** Toute source implémente `IqSource` et livre des blocs IQ contigus. Chaque bloc porte sa fréquence centrale, sa largeur de bande, son gain, son format d'échantillons et le nombre d'échantillons perdus avant lui. Une source déclare ses limites de fréquence, ses largeurs de bande, ses valeurs de gain et si elle accepte un changement de bande ou de gain. Le cœur et l'interface lisent ces valeurs et ne supposent jamais un modèle de SDR. Après un réglage, l'adaptateur jette les blocs dont la fréquence ou le gain est incertain.
- **Départ :** 65 536 échantillons par bloc, soit 27 ms à 2,4 Méch/s ; à ajuster pendant l'essai sur le Pi.

### AD-4 — L'acquisition n'attend personne

- **Binds:** E01, E02, E03
- **Prevents:** un navigateur lent qui fait perdre des échantillons.
- **Rule:** Des files de taille bornée séparent l'acquisition, le calcul, l'enregistrement et le web. Si le web prend du retard, le backend jette les lignes de spectre les plus anciennes. Si l'enregistrement prend du retard, le backend compte les échantillons manquants comme perdus.

### AD-5 — Mesures faites sur le signal brut

- **Binds:** E01, E02, E03
- **Prevents:** une saturation ou des pertes calculées différemment selon la source.
- **Rule:** Le cœur détecte la saturation à partir de la part d'échantillons bruts en butée, jamais à partir de la FFT. Le backend compte les pertes de ses files. Seul l'adaptateur d'une SDR compare en plus le nombre d'échantillons reçus au temps écoulé : une source simulée ou un fichier ne perd rien en USB, et un simple retard compterait comme une perte.
- **Limite :** à notre connaissance, le pilote ne signale pas les pertes USB. L'écart avec l'horloge les estime sans prouver un zéro absolu ; le niveau « Excellent » de OKR-4 ne pourra donc pas être démontré ainsi. À vérifier pendant l'essai.

### AD-6 — Le backend détient l'état

- **Binds:** all
- **Prevents:** une interface qui affiche un réglage que la SDR a refusé.
- **Rule:** Le backend publie l'état complet : source, erreur, bande, gain, saturation, pertes, enregistrement. L'interface affiche cet état et ne le déduit jamais. Le message d'erreur du pilote est transmis tel quel.

### AD-7 — WebSocket pour observer, HTTP pour régler

- **Binds:** E01, E02, E03
- **Prevents:** deux façons d'envoyer une commande.
- **Rule:** Un WebSocket diffuse les lignes de spectre en binaire et l'état en JSON. Les commandes passent par HTTP, avec une réponse d'acceptation ou de refus. Les IQ bruts ne quittent jamais le backend.

### AD-8 — Origine contrôlée

- **Binds:** all
- **Prevents:** un site web ouvert dans le même navigateur qui piloterait la SDR, puisqu'il n'y a pas de mot de passe.
- **Rule:** Le backend refuse toute requête HTTP et tout WebSocket dont l'en-tête `Host` ou `Origin` ne figure pas dans la configuration. Sans `Origin`, il accepte une requête HTTP, car un navigateur n'en envoie pas pour ouvrir une page, et refuse un WebSocket.

### AD-9 — pyrtlsdr plutôt que SoapySDR

- **Binds:** E02
- **Prevents:** deux abstractions du matériel empilées.
- **Rule:** L'adaptateur RTL-SDR utilise pyrtlsdr en lecture asynchrone et reste le seul module à ouvrir la SDR.
- **Why:** `IqSource` joue déjà le rôle de SoapySDR. Une HackRF Pro demanderait un nouvel adaptateur, qui expose un gain total unique et le répartit entre ses étages. Cet adaptateur pourra utiliser SoapySDR, sans effet sur le reste. Il n'expose aucune fonction d'émission (INV-3).

### AD-10 — shadcn/ui, et canvas pour le signal

- **Binds:** E01, E02, E03
- **Prevents:** un spectrogramme redessiné par React à chaque ligne.
- **Rule:** shadcn/ui, validé par le sponsor, fournit les commandes. Un canvas dessine la courbe et le spectrogramme hors du cycle de rendu de React. Le frontend applique la palette.

### AD-11 — FFT limitée à l'affichage (temporaire, Pi 3)

- **Binds:** E01, E02, E03
- **Prevents:** un Pi 3 saturé par des FFT que l'écran ne montre pas.
- **Rule:** Le backend calcule `SDRLAB_FFTS_PER_LINE` FFT par ligne affichée. Le défaut est 8, soit 160 FFT par seconde, au lieu d'environ 1 170 pour traiter tout le signal. Aucun code ne suppose la valeur 8. La détection de saturation, le compte des pertes et l'enregistrement portent toujours sur tous les échantillons.
- **Why:** Le premier test sur le Pi 3 utilise 70 % d'un cœur en traitant tout le signal, sans web ni enregistrement.
- **Limite :** un signal plus court qu'une ligne (50 ms) peut ne pas apparaître.
- **À lever :** à l'arrivée du Pi 5. Lancer le [prototype FM](../initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/evidence/fm_cost.py) sur cette machine, puis régler la valeur pour couvrir tout le signal : environ 59 FFT par ligne à 2,4 Méch/s et 20 lignes par seconde. Si la radio FM et ce réglage dépassent ensemble 50 % d'un cœur, l'affichage garde moins de FFT ; la radio traite toujours tout le signal.

### AD-12 — Le navigateur confirme les lignes reçues

- **Binds:** E01, E02, E03
- **Prevents:** un navigateur bloqué que le backend croit à jour, et un retour sur de vieilles lignes.
- **Rule:** Le navigateur confirme chaque ligne reçue. Le backend garde au plus 10 lignes non confirmées par navigateur, soit 0,5 s, et jette les suivantes jusqu'à la prochaine confirmation. Il note une coupure après 1 s sans nouvelle confirmation.
- **Why:** Le système garde 34 à 45 s de lignes pour un client qui ne lit plus ([mesure](../test-artifacts/test-design/evidence/results.txt)). Dans un [prototype](evidence/ack_window.py), un client gelé 30 s relit [10 vieilles lignes avec confirmation, 548 sans](evidence/ack_window-results.txt).
- **Limite :** la confirmation prouve la réception, pas le dessin à l'écran.

### AD-13 — Simulateur en 16 bits

- **Binds:** E01
- **Prevents:** des niveaux faux et de faux pics dus au simulateur.
- **Rule:** Le simulateur livre des échantillons `ci16_le`, avec un bruit moyen de -90 dBFS par point au plus au gain par défaut. Le reste du code accepte tous les formats de `IqBlock`.
- **Why:** En 8 bits, la porteuse de référence à -60 dBFS est fausse de 5 à 11 dB ([mesure](../test-artifacts/test-design/evidence/results.txt)). Le 16 bits garde une butée, utile à la saturation de la story 2.

### AD-14 — Source fournie à l'assemblage

- **Binds:** E01, E02, E03
- **Prevents:** du code de test dans le produit.
- **Rule:** `bootstrap.create_app` accepte une source `IqSource` en argument. Les sources de test restent dans `backend/tests/`.

## Consistency conventions

| Sujet | Convention |
|---|---|
| Fréquence | Entier en Hz partout ; MHz uniquement à l'affichage |
| Gain | dB, champ `gain_db` |
| Niveau | dBFS ; 0 dBFS correspond à un signal sinusoïdal complexe à pleine échelle |
| Échantillons bruts | Format de la source conservé pour l'enregistrement (`cu8` pour la RTL-SDR) ; conversion en flottant pour le calcul |
| Ligne de spectre | 2 048 points, fréquences croissantes, un octet par point : `dBFS = -octet / 2` |
| Cadence d'affichage | 20 lignes par seconde, soit environ 41 Ko/s |
| Temps | UTC, ISO 8601 ; en ms depuis 1970 dans les lignes binaires |
| Erreurs HTTP | `code` stable en anglais et `message` affichable |
| Configuration | Variables d'environnement `SDRLAB_*`, lues uniquement par `bootstrap` |
| Journal | JSON sur la sortie standard : démarrage, coupures d'affichage, pertes, erreurs de la source |

## Stack

Versions relevées le 2026-12-25 sur PyPI, npm, endoflife.date et Debian.

| Nom | Version |
|---|---|
| Python | 3.14 |
| NumPy | 2.5.5 |
| FastAPI / Uvicorn | 0.168.5 / 0.58.0 |
| pyrtlsdr | 0.5.2 |
| librtlsdr (Debian trixie) | 2.0.2 |
| SigMF | 1.16.1 |
| Node.js (construction du frontend) | 26 LTS |
| React / TypeScript / Vite | 19.3.1 / 7.1.2 / 8.4.6 |
| Tailwind CSS / CLI shadcn | 4.3.5 / 4.24.1 |
| pytest / Ruff / import-linter | 9.2.0 / 0.17.8 / 2.18 |
| Vitest / Playwright | 5.1.2 / 1.66.1 |

SciPy et SQLite, envisagés dans le cadrage, attendent un besoin réel : NumPy suffit pour la FFT et rien n'est à stocker en base dans le POC.

## Structural seed and operations

```text
backend/
  src/sdrlab/
    core/{domain,ports,usecases}/
    adapters/inbound/web/
    adapters/outbound/{simulated,iq_file,rtlsdr,sigmf}/
    bootstrap/
  tests/
frontend/
deploy/
  pi-check/
```

| Environnement | Source | Exécution |
|---|---|---|
| Mac (développement) et CI | Simulée ou fichier | Conteneur, sans USB |
| Raspberry Pi 5 (Pi 3 jusqu'à son arrivée) | SDR | Un conteneur ARM64, accès au bus USB, disque d'enregistrement monté |

- L'image est construite sur le Mac, lui aussi en ARM64, puis copiée sur le Pi.
- L'image contient le frontend déjà construit, servi par le backend.
- Le conteneur redémarre seul après un plantage ; l'interface se reconnecte.
- Aucun service payant ni cloud.
- **Essai sur le Pi, pendant E01 :** une heure à 2,4 Méch/s avec FFT et un navigateur connecté. Il relève les pertes, le processeur et la mémoire, puis l'effet d'une clé débranchée. En cas d'échec, il est refait à environ 1 MHz, comme le prévoit le critère d'arrêt du PRD. Un [premier test](../../deploy/pi-check/README.md), sans navigateur, vérifie la clé, l'USB et la FFT dès maintenant.

## Contract index

| Contract | Status | Owning epic | Canonical path |
|---|---|---|---|
| Configuration, HTTP, WebSocket, journal, source IQ | Approved | E01 | [contrat-interface.md](contrat-interface.md) |
| Mode, station FM, RDS, son | Proposed ; rejoint le contrat ci-dessus avec la première story de E08 | E08 | [Architecture de la radio FM](../initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md#story-seam-contracts) |

## Capability map

| Epic | Emplacement | Décisions |
|---|---|---|
| E01 Spectre sans matériel | `core`, `simulated`, `iq_file`, `web`, `frontend` | AD-1 à AD-8, AD-10 à AD-14 |
| E02 Spectre en direct | `rtlsdr`, `deploy` | AD-3 à AD-6, AD-9, AD-11 |
| E03 Enregistrement SigMF | `sigmf`, cas d'utilisation d'enregistrement | AD-3, AD-4, AD-6 |
| E08 Radio FM | `core`, `web`, `frontend` | AD-1 à AD-8, AD-10 à AD-12, AD-14 à AD-20 |
| E04 à E07 | À définir | AD-1, AD-2, AD-3, AD-16, AD-20 ; AD-18 pour E04 |

## Explicitly deferred decisions

| Décision | Epic | Quand |
|---|---|---|
| Fenêtre et moyennage de la FFT | E01 | Conception de l'epic |
| Modèle de saturation du simulateur | E01 | Conception de l'epic |
| Seuil de l'alerte de saturation | E01, puis E02 sur la SDR | Conception, puis essai sur le Pi |
| Limites de fréquence et valeurs de gain | E02 | Quand le modèle de clé est relevé (OQ-3) |
| Fréquence de contrôle de l'espace disque | E03 | Conception de l'epic |
| Retour à une FFT sur tout le signal (AD-11) | E02 | Mesure sur le Pi 5, attendu le 2026-12-31 |
| Débit, gains par étage et pilote de la HackRF Pro | Aucun pour l'instant | Achat de la HackRF Pro |
| Décodeur externe pour ADS-B ou LRPT, et son accès à la SDR | E05, E06 | Lancement de chaque epic |

## Open questions

| Question | Qui répond | Pour |
|---|---|---|
| Le Pi 5 affiche-t-il pendant une heure, SDR et navigateur connectés, avec 1 % de pertes au plus ? Le sponsor a accepté environ 20 minutes sur le Pi 3 | Essai sur le Pi 5 | OKR-3 et OKR-4 |
| Quelle part d'un cœur prennent la radio FM et 59 FFT par ligne sur le Pi 5 ? | Le sponsor, avec le prototype FM | E08, AD-11 |
| Le Pi 5 alimente-t-il à la fois la clé et le disque externe ? | Essai avec le disque branché | E03 |

## Hypothèses

Le sponsor n'a pas confirmé ces choix un par un. Aucun ne bloque E01.

| Sujet | Hypothèse |
|---|---|
| Dessin du spectrogramme | Un point par pixel dans le spectrogramme, étiré par le CSS |
| Gain par défaut du simulateur | 28 dB, repris de la maquette |
| Files (AD-4) | Lignes de spectre anciennes jetées ; retard d'enregistrement compté comme perte |
| Mesures (AD-5) | Saturation lue sur le signal brut ; pertes estimées avec l'horloge |
| Ligne de spectre | 2 048 points, un octet par point |
| Cadence | 20 lignes par seconde |
