---
title: "Lire un signal et choisir sa palette"
ticket: 4
status: done
interactive: true
review: "medium"
baseline_revision: "867500885a03aac4ee776876be023793b788d9e1"
---

# Résultat de la story 4

Le sponsor lit la fréquence et le niveau sous sa souris, et choisit une palette que son navigateur garde. **Story terminée le 2026-12-27 :** tous ses critères sont vérifiés sur la source simulée dans la validation de Tess ([rapport](../../../../test-artifacts/test-report-e1-s4-228516f/test-report-e1-s4-228516f.md)). Le sponsor a fait le contrôle visuel, accepte la story et a fusionné la pull request n° 4. L'anomalie A1 du rapport reste sans cause connue : un arrêt de l'affichage de 626 ms, vu une fois et non reproduit. Murat n'a pas rendu d'avis qualité. Le reste de ce document décrit l'état avant cette validation.

## Correction du ticket

Le cas « Glissement d'un quart, puis souris sur le bord noir » demandait « – dBFS » **avant le relâchement**, ce qui est impossible à jouer. L'image suit la souris : tant que le bouton est enfoncé, la souris reste sur la fréquence saisie, jamais sur le bord noir. Le bord noir passe sous la souris seulement **après** le relâchement, avant que la nouvelle bande arrive. L'exigence est respectée à ce moment-là. Le sponsor a approuvé la correction du ticket le 2026-12-27 : « après le relâchement, avant l'arrivée de la nouvelle bande ».

## Choix faits pendant le code

- **Contrat :** la section Écran fixe les noms « Palette », « Lecture » et « Échelle de couleurs », la forme du texte et la clé `sdrlab.palette` ([contrat](../../../../arch-sdr-lab/contrat-interface.md)).
- **Ruling :** la fréquence lue est celle du milieu du pixel. Sur la porteuse à 100,600 MHz, le texte peut donc donner 100.601. Si ce choix est mauvais : un demi-pixel d'écart, environ 0,001 MHz.
- **Ruling :** un point couvert en partie par le pixel compte dans le niveau le plus haut. Si ce choix est mauvais : un pic étroit se lit sur deux pixels voisins.
- **Ruling :** le message de coupure laisse passer la souris. Sans cela, la lecture ne revenait pas avec la liaison quand la souris restait immobile. Si ce choix est mauvais : le texte du message ne peut pas être sélectionné.

## Verification & AC Proof

« Contrôle réel » : script Playwright jetable, sur le vrai backend, la source simulée et l'interface construite, fenêtre de 1 280 × 720.

| ID | Implementation | Executed Test / Command | Observed Result |
|---|---|---|---|
| E01-REQ-22 Ligne | `frontend/src/components/SignalView.tsx` | Contrôle réel, pixels des deux zones | Ligne blanche d'un pixel sur les deux |
| E01-REQ-22 Fréquence | `frontend/src/signal/reading.ts` | `reading.test.ts`, contrôle réel | 100.601 et 99.701 MHz |
| E01-REQ-22 Niveau | `frontend/src/signal/reading.ts` | `reading.test.ts`, contrôle réel | -40 et -60 dBFS |
| E01-REQ-22 Pic | `frontend/src/signal/reading.ts` | `reading.test.ts` | Réussi |
| E01-REQ-22 Souris immobile | `frontend/src/signal/plot.ts` | Contrôle réel, gain à 40 dB, bas du spectrogramme | -28 dBFS |
| E01-REQ-22 Bord de l'écran | `frontend/src/components/SignalView.tsx` | Contrôle réel, premier et dernier pixel | Texte entier ; 98.801 et 101.199 MHz |
| E01-REQ-22 Niveau inconnu | `frontend/src/signal/reading.ts` | `reading.test.ts`, contrôle réel après le relâchement | « – dBFS » |
| E01-REQ-22 Sortie | `frontend/src/components/SignalView.tsx` | Contrôle réel | Texte masqué |
| E01-REQ-22 Liaison absente | `frontend/src/components/SignalView.tsx`, `frontend/src/App.tsx` | Contrôle réel, backend arrêté puis relancé | Texte masqué, puis revenu |
| E01-REQ-23 Choix | `frontend/src/components/Banner.tsx` | `palettes.test.ts`, contrôle réel | Quatre choix |
| E01-REQ-23 Défaut | `frontend/src/signal/palettes.ts` | `palettes.test.ts`, contrôle réel | Inferno sans choix et avec une valeur inconnue |
| E01-REQ-24 Légende | `frontend/src/components/Banner.tsx` | Contrôle réel, quatre palettes | Dégradé assorti |
| E01-REQ-24 Historique | `frontend/src/signal/plot.ts`, `frontend/src/signal/drawing.ts` | Contrôle réel, historique d'environ 110 lignes sur deux bandes | Recoloré en 13 ms au plus ; parties inconnues transparentes sur fond noir |
| E01-REQ-24 Historique plein, 600 lignes | `frontend/src/signal/plot.ts` | – | Durée `NOT VERIFIED` |
| E01-REQ-24 Niveaux | `frontend/src/signal/drawing.ts` | `drawing.test.ts`, contrôle réel pendant un survol | Échelle et lecture inchangées |
| E01-REQ-25 | `frontend/src/signal/palettes.ts` | Contrôle réel, page rechargée | Viridis conservé |
| E01-REQ-05 | `frontend/src/components/Banner.tsx` | Même condition que le gain ; palette non testée pendant la première connexion | `NOT VERIFIED` |
| E01-REQ-06 | `frontend/src/components/Banner.tsx` | Contrôle réel, backend arrêté | Palette désactivée |
| Journal | `frontend/src/signal/link.ts`, inchangé | Contrôle réel, dix changements et 10 s de survol | Aucun `display_interrupted` |
| INV-4 | Backend inchangé | Tous les tests, sans SDR | Réussi ici ; CI et image Docker `NOT VERIFIED` |
| Tests d'acceptation de la story 4 | À écrire par Tess | – | `NOT VERIFIED` |

Suites sur le code final, le 2026-12-27 : 25 tests d'acceptation existants dans le navigateur, 42 tests unitaires du frontend, 47 du backend, oxlint, types et build sans erreur. Les tests d'acceptation par le réseau n'ont pas été relancés : le backend n'a pas changé.

## Review

Revue indépendante en lecture seule, niveau medium, sur tous les fichiers changés : aucun défaut. Elle a comparé le calcul des pixels à un calcul exact et les tables Inferno et Viridis à Matplotlib. Elle n'a pas lancé le navigateur ; le contrôle réel couvre cette partie, sauf les lignes `NOT VERIFIED`.
