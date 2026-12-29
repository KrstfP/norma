---
id: 1
type: spike
title: "Le Pi 5 tient-il la radio FM et toute la FFT ?"
parent: epic-radio-fm
covers: [E08-REQ-01, E08-REQ-02, E08-REQ-03, E08-REQ-04]
context: [_bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md, _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/evidence/fm_cost.py, _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/evidence/fm_cost-results-pi3.txt, README.md, deploy/pi-check/README.md]
after: [epic-spectre-en-direct]
refined: true
hitl: true
risk: high
---

# Le Pi 5 tient-il la radio FM et toute la FFT ?

## Description

Cet essai mesure la charge de SDR Lab sur le Raspberry Pi 5, attendu le 2026-12-31. SDR Lab affiche le spectre radio reçu par une clé branchée au Pi ; il doit bientôt jouer aussi la radio FM.

- **Le problème :** la radio et l'affichage partagent un seul cœur. Sur le Pi 3, ils en demandent 109,7 %, donc du son serait perdu.
- **La FFT :** ce calcul produit l'image du spectre. Il est limité à 8 FFT par ligne et ignore ainsi la plus grande partie du signal. Il en faut environ 59 pour tout couvrir.
- **Qui attend la réponse :** la story 3, qui vérifie la charge réelle, et l'acceptation de la story 2 sur le Pi. Leur code n'attend pas.

Le sponsor installe SDR Lab sur le Pi 5, branche la clé et lance les mesures.

## Approach

1. Avant l'arrivée du Pi 5, ajouter au prototype `fm_cost.py` une mesure à 59 FFT par ligne.
2. Installer SDR Lab sur le Pi 5 en suivant le `README.md`, puis lancer `pi-check` en version courte.
3. Arrêter SDR Lab, puis lancer le prototype sur le Pi 5.
4. Lancer SDR Lab avec la clé et un navigateur au premier plan, 10 minutes à 8 FFT par ligne.
5. Recommencer 10 minutes avec `-e SDRLAB_FFTS_PER_LINE=59`.
6. Pendant chaque essai, relever `docker stats` et la température ; à la fin, `vcgencmd get_throttled` et les pertes affichées.
7. Appliquer la règle de décision, puis écrire le rapport.

**Règle de décision**, en part d'un cœur à 2,4 Méch/s, sur les chiffres du prototype :

| Radio et affichage | Décision |
|---|---|
| 50 % au plus à 59 FFT par ligne | Garder 59 |
| Plus de 50 % à 59 FFT par ligne | Garder la plus grande valeur qui tient dans 50 %, 8 au moins |
| De 50 à 80 % à 8 FFT par ligne | Garder 8 ; signaler que l'objectif de 50 % n'est pas tenu |
| Plus de 80 % à 8 FFT par ligne | Demander à Winston de revoir le débit ou le calcul |

## Acceptance Criteria

1. **E08-REQ-01 — Prototype :** Mesurer à 2,4 Méch/s la chaîne FM, 8 FFT par ligne et 59 FFT par ligne.
   Verify: la sortie complète est dans `arch-epic-radio-fm/evidence/fm_cost-results-pi5.txt`, à côté de celle du Pi 3.
2. **E08-REQ-02 — Application actuelle :** Relever processeur, mémoire, température et échantillons perdus à 8, puis à 59 FFT par ligne.
   Verify: le rapport contient un tableau avec une colonne par essai, et le résultat de `get_throttled`.
3. **E08-REQ-03 — Réglage de la FFT :** Choisir la valeur de `SDRLAB_FFTS_PER_LINE` avec la règle de décision.
   Verify: le rapport donne la valeur et le calcul ; relancé avec elle, SDR Lab affiche le spectre sur le Pi 5.
4. **E08-REQ-04 — Charge trop forte :** Dire si la radio et l'affichage à 8 FFT par ligne dépassent 80 % d'un cœur.
   Verify: le rapport conclut « continuer » ou « revoir le débit ou le calcul ».
5. **Accord du sponsor :** Faire valider la conclusion par le sponsor.
   Verify: une ligne `Decision:` datée dans les Notes de l'epic Radio FM.

Rapport : `spike-le-pi-5-tient-il-la-radio-fm-et-toute-la-fft-result.md`, à côté de ce ticket.

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/epic-radio-fm.md
- architecture — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/arch-epic-radio-fm.md#open-questions
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md (AD-11)
- prototype — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/evidence/fm_cost.py
- mesure sur le Pi 3 — _bmad-output/initiative-sdr-lab/tickets/epic-radio-fm/arch-epic-radio-fm/evidence/fm_cost-results-pi3.txt
- installation — README.md

## Notes

- Assumption: 10 minutes par essai suffisent pour voir la charge et la chauffe. L'heure complète se fait dans la story 3, avec la vraie radio.
- Le prototype ne décode pas le RDS : seul le filtrage de sa bande est compté. La story 3 mesure la chaîne complète.
- Après la décision, Winston met à jour AD-11, et le défaut de 8 dans le contrat d'interface si la valeur change.
- Contrôle en plus des critères (risque élevé) : comparer le processeur de l'application à 8 et à 59 FFT avec l'écart annoncé par le prototype. Un grand écart rend sa prévision douteuse.
