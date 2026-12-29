---
title: "Observer et régler la bande FM reçue par la SDR"
ticket: 1
status: done
interactive: true
review: "medium"
baseline_revision: "34a51829482b36906ce58801f61c5f79360d2445"
---

# Résultat de la story 2.1

Le code produit est prêt : la source `rtlsdr`, le compteur de pertes et les refus de la SDR à l'écran. Le sponsor a reçu de vrais signaux sur le Pi le 2026-12-29. Il reste le travail de Tess, d'Otto et du sponsor, listé plus bas.

## Choix faits pendant le code

- **pyrtlsdr :** ses fonctions de réglage ferment la clé quand un réglage échoue, ce qui contredit E02-REQ-14. L'adaptateur appelle donc les fonctions de librtlsdr que pyrtlsdr expose.
- **Contrat :** complété avec la configuration, `lost_samples`, `setting_refused`, `restarted` et le pilote simulé ([contrat](../../../../arch-sdr-lab/contrat-interface.md)).
- **Ruling :** une perte apparaît au plus 4 s après - un retard rattrapé en moins de 2 s ne doit pas compter - si ce choix est mauvais, le compteur semble en retard.
- **Ruling :** un écart d'horloge de 100 ppm au plus n'est pas compté - les quartz de la clé et du Pi diffèrent - si ce choix est mauvais, jusqu'à 0,01 % de pertes reste invisible.
- **Ruling :** 20 ms sont écartées après un réglage - le temps que le tuner se stabilise - si ce choix est mauvais, une ligne fausse apparaît après un réglage. À vérifier sur la clé.
- **Ruling :** les limites de fréquence viennent du type de tuner - librtlsdr ne les donne pas - si ce choix est mauvais, une fréquence valable est refusée.
- **Ruling :** les milliers du compteur sont séparés par une espace - un total d'une heure est long - si ce choix est mauvais, un texte à changer.
- **Bandeau :** les espaces, le champ de fréquence et le curseur sont un peu plus étroits. Sans cela, le compteur passait à la ligne et décalait le graphique à 1 280 pixels de large.

## Verification & AC Proof

« Contrôle réel » : script Playwright jetable, sur le vrai backend, l'interface construite et un pilote simulé en temps réel, avec une porteuse à 100,3 MHz. Le code de l'adaptateur est dans `backend/src/sdrlab/adapters/outbound/rtlsdr/`.

| ID | Implementation | Executed Test / Command | Observed Result |
|---|---|---|---|
| E02-REQ-01 | `__init__.py:55` | Contrôle réel | 100,000 MHz à l'ouverture ; sur le Pi `NOT VERIFIED` |
| E02-REQ-02 | `__init__.py:133` | Contrôle réel, trois bandes | 100.300 ou 100.301 MHz ; station réelle `NOT VERIFIED` |
| E02-REQ-03 | `frontend/src/components/Banner.tsx` | Contrôle réel | « SDR détectée » |
| E02-REQ-04 | `__init__.py:55` | `test_rtlsdr.py`, contrôle réel | 0,0 dB appliqué et affiché |
| E02-REQ-05 | `core/usecases/observe_spectrum.py`, `Banner.tsx` | Contrôle réel, page rechargée | Total gardé ; source de test 1 000 puis 500 `NOT VERIFIED` |
| E02-REQ-06, pertes | `clock.py:11` | Contrôle réel, 1 % pendant 60 s, avant les corrections de la revue | 1 410 510 comptés pour 1 424 625 ; journal égal à l'écran |
| E02-REQ-06, pertes, code final | `clock.py:11` | `test_rtlsdr.py` ; contrôle réel de 8 s | 187 194 comptés pour 189 950 |
| E02-REQ-06, retard | `clock.py:11` | `test_rtlsdr.py`, contrôle réel, 0,35 s de retard | 0 perte |
| E02-REQ-07 | – | Essai d'une heure sur le Pi | `NOT VERIFIED` |
| E02-REQ-08 | `SDRLAB_SAMPLE_RATE_HZ` | Contrôle réel à 1 Méch/s, avant les corrections de la revue | L'application tourne ; essai sur le Pi `NOT VERIFIED` |
| E02-REQ-09 | `__init__.py:66` | Contrôle réel, clavier et glissement | Bande changée, station à sa fréquence |
| E02-REQ-10 | `adapters/inbound/web/receiver.py` | Contrôle réel, 23,999 MHz | Message avec 24 et 1766, ancienne fréquence gardée ; limite haute `NOT VERIFIED` |
| E02-REQ-11 | `dongle.py:85` | `test_rtlsdr.py`, contrôle réel | Valeur voisine de la liste |
| E02-REQ-12 | `dongle.py:78` | `test_rtlsdr.py` | Valeurs relues dans librtlsdr |
| E02-REQ-13 | `__init__.py:90`, `core/domain/spectrum.py` | `test_rtlsdr.py`, `test_spectrum.py` | Anciens blocs écartés, 0 perte |
| E02-REQ-14 | `__init__.py:95`, `frontend/src/App.tsx` | `test_rtlsdr.py`, contrôle réel, bande et gain | Message tel quel, ancien réglage gardé |
| E02-REQ-15 | `core/domain/saturation.py`, inchangé | Contrôle réel, gain au plus haut puis au plus bas | Alerte affichée puis retirée ; 0,5 % et 2 % `NOT VERIFIED` |
| E02-REQ-16 | – | Carnet du sponsor | `NOT VERIFIED` |
| E02-REQ-17 | – | Carnet du sponsor | `NOT VERIFIED` |
| OKR-1 | – | Carnet du sponsor | `NOT VERIFIED` |
| OKR-2 | – | Carnet du sponsor | `NOT VERIFIED` |
| OKR-3 | – | Essai d'une heure | `NOT VERIFIED` |
| OKR-4 | – | Essai d'une heure | `NOT VERIFIED` |
| INV-3 | `dongle.py` | Relecture | Fonctions de réception uniquement |
| INV-4 | `dongle.py:46` | Toutes les suites, sans clé ni librtlsdr | Réussies ici ; CI `NOT VERIFIED` |
| INV-7 | `adapters/inbound/web/origin.py`, inchangé | Tests d'acceptation existants | Réussis |

Avec la vraie librtlsdr 2.0.2 et sans clé, l'application s'arrête avec `LIBUSB_ERROR_IO` et le code 3, comme prévu avant la story 2.

Suites sur le code final, le 2026-12-29 : 66 tests unitaires et 29 tests d'acceptation du backend, 42 tests unitaires et 43 tests d'acceptation du frontend, Ruff, import-linter, oxlint, types et build sans erreur.

## Constats du sponsor sur le Pi, 2026-12-29

Rapportés par le sponsor pendant la session, sans relevé enregistré :

- L'image avec `librtlsdr0` démarre et reçoit la SDR. Un premier lancement a échoué avec `LIBUSB_ERROR_ACCESS` ; le conteneur doit avoir le droit d'ouvrir la clé.
- Changement de bande utilisé de la bande FM jusqu'à 940 MHz.
- Compteur à 0 échantillon perdu ; durée non relevée.
- Une raie suit toujours la fréquence centrale, visible à partir d'environ 300 MHz : probablement le décalage constant du convertisseur de la clé. Le logiciel ne la corrige pas.
- Une raie reste à 400 MHz quand la bande se décale : probablement l'horloge du cœur graphique du Pi 3. Le test sans antenne n'est pas rapporté.


**Acceptation par le sponsor, 2026-12-29 :**

- **E02-REQ-07 :** le sponsor accepte environ 20 minutes de fonctionnement sans problème à la place de l'essai d'une heure. Le processeur, la mémoire et le journal n'ont pas été relevés. OKR-3 et OKR-4 ne sont donc pas démontrés sur une heure.
- **E02-REQ-16 et 17 :** le sponsor déclare son carnet complet, avec 3 signaux et l'effet du gain. Il n'a pas été relu ici.
- **E02-REQ-02 et 15 :** le sponsor déclare bons la fréquence d'une station FM connue et l'alerte de saturation.
- Les tests d'acceptation de Tess restent à écrire.

## Review

Revue indépendante en lecture seule, niveau medium, sur tous les fichiers changés. Trois défauts, tous confirmés et corrigés ; les corrections n'ont pas été relues par un second relecteur :

- délai d'annonce des pertes faux dans le contrat (4 s, pas 2 s) ;
- échantillons non contigus réunis dans une FFT après un réglage identique ou refusé ;
- faux arrêt « sent nothing » sous un flux continu de commandes.

Non vérifiable sans clé : la durée de 20 ms, et une fréquence que le tuner n'atteint pas sans le signaler.

## Reste à faire

- **Accès USB sans root :** règle udev et README écrits par Amelia à la demande du sponsor, avec `librtlsdr0` dans l'image. À essayer sur le Pi.
- **Tess :** tests d'acceptation de la story ; ajouter `lost_samples` à l'état de `MockBackend`.
- **Sponsor :** modèle de la clé (OQ-3).
