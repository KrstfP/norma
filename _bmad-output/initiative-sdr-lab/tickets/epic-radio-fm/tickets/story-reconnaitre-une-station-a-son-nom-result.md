---
title: "Reconnaître une station à son nom"
ticket: 3
status: built
interactive: true
review: "medium"
baseline_revision: "8713c0c6e8b6a86f003991958baf908874049668"
---

# Reconnaître une station à son nom : compte rendu

Le backend décode le RDS de la station écoutée. L'afficheur montre son nom et son texte, ou « En attente du nom de la station… ».

Le code est construit, mais **la story n'est pas entièrement vérifiée** : restent la validation de Tess, le carnet et l'heure d'essai.

## Décisions du sponsor, 2026-12-31

1. **Caractères :** les afficher après deux réceptions identiques.
2. **Nouveau texte :** garder l'ancien jusqu'à ce que le nouveau soit entier.
3. **Nom qui défile :** garder le dernier nom reçu entier deux fois.
4. **Panne de la SDR ou retour à Spectre :** effacer le nom et le texte, puis attendre qu'ils reviennent.
5. **Mauvaise réception :** l'afficheur ne doit pas clignoter pour une ou deux erreurs.

Ruling: aucune erreur de réception n'efface le nom ni le texte, quel que soit leur nombre - la station n'a pas changé, donc son nom reste vrai, et aucun seuil n'est à régler - si la station cesse d'émettre, son nom reste affiché jusqu'au changement de station.

Les règles exactes sont dans le [contrat d'interface](../../../../arch-sdr-lab/contrat-interface.md).

## Verification & AC Proof

Exécutions du 2026-12-31 sur le Pi 5, sur le code final. Les tests de Tess sont dans `backend/tests/acceptance/test_radio_rds.py` (`API`) et `frontend/tests/acceptance/radio-rds.e2e.ts` (`E2E`). Leurs marqueurs `skip` ont été levés hors du dépôt, sans modifier ses fichiers.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
|---|---|---|---|
| E08-REQ-29 | `core/domain/rds.py:202`, `StationDisplay.tsx:95` | 8.3-API-001, 005, 006, 007, 008, 009, 015 ; 8.3-E2E-001 | Réussi. Vraies stations : confirmé par le sponsor, voir plus bas |
| E08-REQ-30 | `core/domain/rds.py:137`, `StationDisplay.tsx:105` | 8.3-API-002, 003, 004, 005, 007, 008, 009, 015 ; 8.3-E2E-001, 002 | Réussi. Vraies stations : confirmé par le sponsor, voir plus bas |
| E08-REQ-31 | `core/usecases/play_radio.py:39` | 8.3-API-010, 012, 013 ; 8.3-E2E-003 | Réussi |
| E08-REQ-32 | `StationDisplay.tsx:95` | 8.3-API-010, 011 ; 8.3-E2E-004 | Réussi : 30 s sans trou dans le son |
| E08-REQ-33 (OKR-2) | Carnet du sponsor | Relecture du carnet | NOT VERIFIED |
| E08-REQ-34 | Chaîne complète | Une heure sur le Pi 5 | NOT VERIFIED |
| INV-4 | `core/domain/rds.py`, NumPy seul | Toutes les suites, sans SDR ni pilote | Réussi sur le Pi. CI : NOT VERIFIED |

Les chemins `core/` partent de `backend/src/sdrlab/`, `StationDisplay.tsx` de `frontend/src/components/`.

| Suite | Résultat |
|---|---|
| `pytest tests/unit` | 134 réussis |
| `pytest tests/acceptance` | 126 réussis : 104 existants, 22 pour cette story |
| `vitest run` | 52 réussis |
| `playwright test` | 82 réussis, dont 8 pour cette story |
| Ruff, import-linter, TypeScript, oxlint | Sans erreur |

### Vraie réception, sur le Pi 5

Relevé dans l'état du backend le 2026-12-31, avec la vraie clé et un gain de 2,7 dB. Aucun échantillon perdu.

| Station | Nom | Texte |
|---|---|---|
| 103,9 MHz | NRJ | « NRJ :  Hit Music Only ! », puis « NRJ :  BEBE REXHA  - New Religion » |
| 90,8 MHz | CAROLINE | « RADIO CAROLINE - La Radio de Bretagne ! 90.8 » |

Le sponsor a confirmé le 2026-12-31 que le nom et le texte s'affichent dans son navigateur : Alouette à 91,6 MHz et Caroline à 90,8 MHz.

## Review

Niveau `medium`, par un relecteur indépendant en lecture seule. Un défaut confirmé et corrigé ; aucune remarque rejetée.

**Mélange de deux noms.** Quand une station alternait deux noms et qu'un morceau se perdait, « SDZZ FM » pouvait s'afficher. Désormais, un morceau qui change fait oublier ceux reçus avec sa valeur précédente. Un test unitaire reproduit le défaut.

Simulation de deux noms alternés, envoyés 2, 3 et 4 fois, 4 000 changements par cas :

| Blocs faux | Noms mélangés avant | Après |
|---|---|---|
| 5 % | 22 sur 12 000 | 1 |
| 10 % | 72 sur 12 000 | 3 |
| 20 % | 161 sur 12 000 | 9 |

## Rulings

- Ruling: garder ce risque résiduel - le correctif strict du relecteur empêche presque toujours d'afficher un nom envoyé deux fois - un nom mélangé, très rarement, jusqu'au nom suivant.
- Ruling: un texte qui commence comme le précédent attend jusqu'à un passage de plus - c'est le prix du correctif - quelques secondes.
- Ruling: ignorer l'indicateur de nouveau texte - des stations l'oublient, et la comparaison des morceaux suffit - aucun.
- Ruling: table de caractères de la norme EN 50067, recopiée de [redsea](https://github.com/windytan/redsea) - source publiée, comme prévu - un accent faux.

## Reste à faire

- **Tess :** retirer les marqueurs `skip`, puis valider. Tant qu'ils sont là, la CI saute ces 30 tests.
- **Sponsor, sur le Pi 5 :** noter une station au carnet (fréquence, nom, type, gain), heure d'essai avec 59 FFT par ligne. Au-delà de 1 % de pertes, refaire avec 8, puis demander l'avis de Winston.
- **À surveiller sur une vraie station :** un texte court envoyé sans marque de fin ne s'affichera jamais. La norme impose cette marque.
- **Otto :** environ 7 minutes de plus pour le job `acceptance`, limité à 15.
