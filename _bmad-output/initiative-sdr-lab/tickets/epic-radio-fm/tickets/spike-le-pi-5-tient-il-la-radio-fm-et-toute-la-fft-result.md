---
title: "Le Pi 5 tient-il la radio FM et toute la FFT ?"
ticket: 1
status: done
interactive: true
review: "low"
baseline_revision: "d824567fb78f5ff5ee55f8d81284f5f91be6f4a8"
---

# Résultat de l'essai sur le Pi 5

**Verdict : continuer, avec `SDRLAB_FFTS_PER_LINE=59`.** Selon le prototype, la radio FM et toute la FFT prennent 20,9 % d'un cœur à 2,4 Méch/s. L'objectif est de 50 % au plus. Ni le débit ni le calcul ne sont à revoir.

## Prototype

Part d'un cœur, à 2,4 Méch/s, SDR Lab arrêté. Sortie complète : [fm_cost-results-pi5.txt](../arch-epic-radio-fm/evidence/fm_cost-results-pi5.txt).

| Étape | Pi 3 | Pi 5 |
|---|---|---|
| Extraction de la station et démodulation | 90,3 % | 9,9 % |
| Stéréo et bande RDS | 9,1 % | 1,2 % |
| Spectre, 8 FFT par ligne | 10,2 % | 1,1 % |
| Spectre, 59 FFT par ligne | non mesuré | 9,8 % |
| **Total, 8 FFT par ligne** | **109,7 %** | **12,2 %** |
| **Total, 59 FFT par ligne** | non mesuré | **20,9 %** |

## Application actuelle, avec la clé

Dix minutes par essai, une page simulée connectée, sans radio FM. Relevés : [app-load-results-pi5.txt](../arch-epic-radio-fm/evidence/app-load-results-pi5.txt).

| Mesure | 8 FFT par ligne | 59 FFT par ligne |
|---|---|---|
| Processeur, moyenne (part d'un cœur) | 6,3 % | 20,2 % |
| Processeur, maximum relevé | 6,8 % | 21,4 % |
| Mémoire du processus | 79 Mo | 80 Mo (maximum 84 Mo) |
| Température | 55 à 65 °C | 59 à 63 °C |
| Échantillons perdus | 0 | 0 |
| Lignes reçues / sautées | 11 999 / 0 | 12 000 / 0 |
| `get_throttled` | `0x0` | `0x0` |

`pi-check`, version courte : tout est bon, 0 % de pertes estimées, 12 % d'un cœur.

## Décision

- **Règle du ticket :** 50 % au plus à 59 FFT par ligne, donc garder 59. C'est déjà le défaut de l'application (AD-11).
- **Contrôle du prototype :** passer de 8 à 59 FFT coûte 13,9 points dans l'application, contre 8,7 annoncés. Le prototype sous-estime donc la FFT de l'application.
- **Estimation prudente :** application à 59 FFT (20,2 %) plus la chaîne FM du prototype (11,1 %), soit environ 31 % d'un cœur. La conclusion ne change pas.

## Verification & AC Proof

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
|---|---|---|---|
| E08-REQ-01 | `evidence/fm_cost.py`, boucle `per_line` | `docker run --rm -i sdrlab:local python - < fm_cost.py` | Sortie complète dans `fm_cost-results-pi5.txt` |
| E08-REQ-02 | Aucun code | Application 10 min à 8, puis à 59 FFT | Tableau ci-dessus ; `0x0` pendant les deux essais |
| E08-REQ-03 | `backend/src/sdrlab/bootstrap/__init__.py:31` | SDR Lab relancé avec 59 ; `deploy/smoke_test.py` | Page servie, ligne reçue, 200 lignes sans perte en 10 s |
| E08-REQ-04 | Aucun code | Total du prototype à 8 FFT par ligne | 12,2 %, sous 80 % : continuer |
| Accord du sponsor | Notes de l'epic | Ligne `Decision:` datée | Validé par le sponsor le 2026-12-30 |

## Écarts et limites

- Ruling : une page simulée remplace le navigateur au premier plan - le travail du Pi est le même - l'affichage dans un vrai navigateur n'est pas vérifié ici.
- Ruling : la mémoire vient de `/proc`, un relevé par essai - Docker affiche 0 sur ce Pi - une pointe plus courte n'est visible que par le maximum du processus.
- Ruling : à 1,2 Méch/s, le prototype mesure 29 FFT par ligne et non 59 - 59 fenêtres ne tiennent pas côte à côte dans une ligne - sans effet sur la décision, prise à 2,4 Méch/s.
- Le décodage RDS n'est pas compté. La story 3 mesure la chaîne complète pendant une heure.
- Les essais ont eu lieu sur un port USB 2. Le même jour, la clé a décroché plusieurs fois sur l'autre type de port ; cause non établie.

## Review

Niveau `low`, en ligne : le diff ne touche qu'un script de mesure et des documents. Aucun défaut restant. La valeur 59, refusée à 1,2 Méch/s, a été corrigée pendant l'essai.
