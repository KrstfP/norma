---
title: "Le Pi 3 tient-il une heure avec la SDR et un navigateur ?"
ticket: 5
status: done
---

# Résultat de l'essai sur le Pi 3

**Verdict : continuer, avec une portée réduite.** Le Pi 3 reçoit la SDR et calcule la FFT pendant une heure avec 1 % de pertes au plus. La tenue avec le serveur web et un navigateur n'est pas prouvée : elle passe à l'epic 2.

## Ce qui a été fait

Le sponsor a lancé [`pi-check`](../../../../../deploy/pi-check/README.md) sur le Pi 3, en version courte (une à deux minutes) et pendant une heure. Il déclare « OK » les deux fois, le 2026-12-27. La sortie des tests n'a pas été conservée ici.

Dans `pi-check`, « OK » signifie : aucun arrêt de la réception, et 1 % de pertes estimées au plus.

## Ce qui est couvert

| Point demandé | État |
|---|---|
| Pertes sur une heure (OKR-4) | 1 % au plus, sur déclaration du sponsor ; taux exact non relevé |
| Débit de 2,4 Méch/s | Valeur par défaut du test ; option éventuelle non précisée |
| Coupures d'affichage avec un navigateur (OKR-3) | Non vérifié : `pi-check` n'a ni serveur web ni navigateur |
| Processeur et mémoire | Affichés par le test, non relevés |
| Effet d'une clé débranchée | Non vérifié |
| Essai réduit à 1 Méch/s (E01-REQ-27) | Sans objet pour les pertes : le seuil de 1 % est respecté |

## Reste à faire dans l'epic 2

Une heure d'affichage avec la SDR et un navigateur, et l'effet d'une clé débranchée. Les conditions de fin de l'epic 2 demandent déjà ces deux points. Relever aussi le processeur et la mémoire.
