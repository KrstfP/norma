---
id: 1
type: story
title: "Un signal simulé s'affiche à la bonne fréquence"
parent: epic-spectre-sans-materiel
covers: [E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05, E01-REQ-06, E01-REQ-07, E01-REQ-08, E01-REQ-09, E01-REQ-10]
okrs: [OKR-3, OKR-4]
invariants: [INV-4, INV-7]
context: [_bmad-output/ux-spectre/EXPERIENCE.md, _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md, _bmad-output/ux-spectre/mockups/key-spectre.html]
after: []
refined: true
hitl: true
risk: medium
---

# Un signal simulé s'affiche à la bonne fréquence

## Description

Le sponsor ouvre son navigateur et voit défiler le spectre d'un signal simulé, sans SDR. SDR Lab est son application web personnelle pour observer la radio. Cette première story valide la chaîne complète, de la source de signal à l'écran.

- **À l'écran :** l'onglet Spectre montre la courbe de spectre, l'axe des fréquences et le spectrogramme. Le bandeau montre la fréquence, le gain, la légende des couleurs et la source.
- **En cas de coupure :** un message apparaît, puis l'affichage reprend seul.
- **Pour le suivi :** le journal de l'application note les coupures et les échantillons perdus.
- **Socle :** la story crée aussi le backend et le frontend. Otto fournit l'image Docker et la CI.
- **Part du sponsor :** il lance l'image sur son Mac pour la vérification finale, car l'environnement des agents n'a pas accès à Docker.

## Requirements

Signal de référence, au gain par défaut du simulateur : une porteuse à 100,600 MHz et -40 dBFS, une autre à 99,700 MHz et -60 dBFS, et un bruit de fond sous -80 dBFS.

- **E01-REQ-01 — Ouverture :** WHEN le sponsor ouvre l'interface avec la source simulée, SDR Lab shall afficher sans réglage la courbe et le spectrogramme d'une bande de 2,4 MHz centrée sur 100 MHz.
- **E01-REQ-01 — Défilement :** WHILE la source simulée fournit des échantillons, SDR Lab shall ajouter 20 lignes par seconde en haut du spectrogramme.
- **E01-REQ-02 — Bonne fréquence :** SDR Lab shall afficher chaque porteuse à sa fréquence, à un point de spectre près (environ 1,2 kHz).
- **E01-REQ-03 — Niveau :** SDR Lab shall afficher chaque porteuse à son niveau en dBFS, à 2 dB près.
- **E01-REQ-03 — Couleurs :** SDR Lab shall colorer le spectrogramme en Inferno, sur une échelle fixe de -100 à -10 dBFS.
- **E01-REQ-03 — Légende :** SDR Lab shall garder visible la légende des couleurs avec ses deux bornes.
- **E01-REQ-04 — Source affichée :** WHILE la source active est le simulateur, SDR Lab shall afficher « Source simulée ».
- **E01-REQ-05 — Connexion en cours :** WHILE la première connexion au backend s'établit, SDR Lab shall afficher « Connexion au Raspberry Pi… ».
- **E01-REQ-06 — Liaison perdue :** IF la liaison avec le backend est perdue, THEN SDR Lab shall afficher « Connexion au Raspberry Pi perdue. Nouvelle tentative… » en moins de 5 secondes.
- **E01-REQ-06 — Reprise :** WHEN le backend redevient joignable, SDR Lab shall reprendre l'affichage en moins de 5 secondes, sans action du sponsor.
- **E01-REQ-07 — Navigateur lent :** IF un navigateur cesse de lire les données pendant 30 secondes, THEN SDR Lab shall poursuivre l'acquisition sans perdre d'échantillons.
- **E01-REQ-07 — Retour au direct :** WHEN ce navigateur recommence à lire, SDR Lab shall lui envoyer des lignes datant de moins d'une seconde.
- **E01-REQ-08 — Requête refusée :** IF une requête HTTP porte un en-tête `Host` ou `Origin` absent de la configuration, THEN SDR Lab shall la refuser.
- **E01-REQ-08 — WebSocket refusé :** IF une demande de WebSocket porte un en-tête `Host` ou `Origin` absent de la configuration, THEN SDR Lab shall la refuser.
- **E01-REQ-08 — WebSocket sans origine :** IF une demande de WebSocket ne porte pas d'en-tête `Origin`, THEN SDR Lab shall la refuser.
- **E01-REQ-09 (OKR-3) — Coupure notée :** WHEN un navigateur connecté ne reçoit plus de ligne pendant plus d'une seconde, SDR Lab shall écrire dans le journal le début de la coupure en heure UTC.
- **E01-REQ-09 (OKR-3) — Reprise notée :** WHEN l'affichage reprend, SDR Lab shall écrire dans le journal l'heure UTC de la reprise.
- **E01-REQ-09 (OKR-3) — Fermeture volontaire :** WHEN le sponsor ferme la page, SDR Lab shall écrire dans le journal une fermeture distincte d'une coupure.
- **E01-REQ-10 (OKR-4) — Pertes :** WHEN des échantillons sont perdus, SDR Lab shall écrire dans le journal leur nombre et l'heure UTC.

## Invariants & Boundaries

- Binding invariants: `INV-4` (indépendance du matériel), `INV-7` (réseau local uniquement)
- La fréquence et le gain sont affichés mais désactivés ; la story 2 les active et vérifie leur désactivation pendant une coupure (E01-REQ-05, E01-REQ-06).
- Seul l'onglet Spectre est visible. La place de REC est réservée, sans bouton actif.
- Hors de cette story : autres palettes, curseur, alerte de saturation, fichier IQ, affichage des pertes à l'écran.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
|---|---|---|---|
| E01-REQ-01 | Première ouverture, aucun réglage | Axe centré sur 100 MHz ; 200 lignes ajoutées en 10 s, à 10 % près, la plus récente en haut | Test dans un navigateur |
| E01-REQ-02, 03 | Signal de référence | Pics à 100,600 et 99,700 MHz, à -40 et -60 dBFS, dans les tolérances ; aucun autre pic au-dessus de -80 dBFS | Test automatisé sur les lignes reçues par WebSocket |
| E01-REQ-02, 03 | Signal de référence à l'écran | Traces aux deux fréquences sur la courbe et le spectrogramme ; légende de -100 à -10 dBFS | Test dans un navigateur et contrôle visuel du sponsor |
| E01-REQ-04 | Source simulée active | « Source simulée » dans le bandeau | Test dans un navigateur |
| E01-REQ-05 | Backend injoignable à l'ouverture de la connexion | « Connexion au Raspberry Pi… » | Test dans un navigateur |
| E01-REQ-06 | Backend arrêté 10 s puis relancé | Message en moins de 5 s, puis reprise en moins de 5 s sans recharger la page | Test dans un navigateur |
| E01-REQ-07 | Client bloqué 30 s, second client actif | Aucune perte au journal ; second client sans interruption ; premier client de retour au direct | Test automatisé avec deux clients |
| E01-REQ-08 | `Host` inconnu, puis `Origin` inconnu, en HTTP et en WebSocket ; `Origin` absent en WebSocket, puis en HTTP | Cinq refus, aucune ligne de spectre envoyée ; la requête HTTP sans `Origin` est acceptée | Tests négatifs automatisés |
| E01-REQ-09 | Flux suspendu 3 s, puis page fermée | Une coupure, une reprise et une fermeture distincte au journal, en JSON et en UTC | Test automatisé sur la sortie standard |
| E01-REQ-10 | Source de test déclarant 1 000 échantillons perdus | 1 000 échantillons perdus au journal | Test automatisé sur la sortie standard |
| INV-4 | CI sans SDR ni pilote RTL-SDR | Tous les tests automatisés passent et l'image ARM64 se construit | CI |
| AD-2 | Import d'un adaptateur ajouté dans `core` | Le contrôle des dépendances échoue | Test négatif, puis contrôle en CI |

Verify: sur le Mac, sans SDR, le sponsor lance l'image et ouvre l'interface. Il voit les deux porteuses à 99,700 et 100,600 MHz. Il arrête le conteneur : le message de coupure apparaît. Il le relance : le spectre revient sans recharger la page.

## References

- parent — _bmad-output/initiative-sdr-lab/tickets/epic-spectre-sans-materiel/epic-spectre-sans-materiel.md, section Requirements
- design — _bmad-output/ux-spectre/EXPERIENCE.md#écran
- design — _bmad-output/ux-spectre/EXPERIENCE.md#couleur
- design — _bmad-output/ux-spectre/EXPERIENCE.md#états
- design — _bmad-output/ux-spectre/mockups/key-spectre.html
- architecture — _bmad-output/arch-sdr-lab/arch-spine-sdr-lab.md (AD-1 à AD-8, AD-10 à AD-14)
- contrat d'interface — _bmad-output/arch-sdr-lab/contrat-interface.md
- stratégie de test — _bmad-output/test-artifacts/test-design/test-design-epic-1.md

## Notes

- Decision: 2026-12-25 — signal de référence de deux porteuses, placées de façon asymétrique pour révéler un spectre inversé.
- Decision: 2026-12-25 — tolérance de 2 dB sur les niveaux ; délais de 5 secondes pour le message et la reprise ; coupure notée au-delà d'une seconde sans ligne.
- Decision: 2026-12-25 — la CI tourne sur GitHub Actions, car le dépôt est sur GitHub.
- Decision: 2026-12-25 — un WebSocket sans `Origin` est refusé ; une requête HTTP sans `Origin` est acceptée, car un navigateur n'en envoie pas pour ouvrir une page.
- Decision: 2026-12-25 — Tess écrit les tests d'acceptation, Otto l'image Docker et la CI, Amelia le code et les tests unitaires.
- Open question: fenêtre et moyennage de la FFT ; Amelia les propose dans son plan, que le sponsor valide avant le code.
