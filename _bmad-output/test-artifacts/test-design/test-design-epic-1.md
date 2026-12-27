---
runScope: 'epic'
runKey: 'epic-1'
workflowStatus: 'completed'
totalSteps: 5
stepsCompleted: ['step-01-detect-mode', 'step-02-load-context', 'step-03-risk-and-testability', 'step-04-coverage-plan', 'step-05-generate-output']
lastStep: 'step-05-generate-output'
nextStep: ''
lastSaved: '2026-12-25'
---

# Stratégie de test : E01, story 1

**Date :** 2026-12-25
**Auteur :** Murat
**Statut :** Approved par le sponsor, 2026-12-25

## Résumé

**Périmètre :** la story 1, [Un signal simulé s'affiche à la bonne fréquence](../../initiative-sdr-lab/tickets/epic-spectre-sans-materiel/tickets/story-un-signal-simule-s-affiche-a-la-bonne-frequence.md). Les stories 2 à 5 s'ajouteront à ce document. Aucun test n'existe encore.

- **Risques :** 3, dont 1 élevé (R-001, niveaux faux à l'écran).
- **Tests prévus :** 34, dont 31 en P1 et 3 en P2.
- **Points d'architecture :** T-1 à T-5 ont une réponse dans l'[architecture](../../arch-sdr-lab/arch-spine-sdr-lab.md) et le [contrat d'interface](../../arch-sdr-lab/contrat-interface.md), validés par le sponsor le 2026-12-25. T-5 est tranché dans la story.

## Points d'architecture soulevés

Les mesures citées viennent de deux essais faits le 2026-12-25 : [résultats](evidence/results.txt), [signal de référence](evidence/reference_signal.py), [client lent](evidence/slow_client.py).

| ID | Constat | Proposition | Qui tranche |
|---|---|---|---|
| T-1 | **Le réseau cache un navigateur lent.** En connexion locale, le système garde 34 à 45 s de lignes pour un client qui ne lit plus. Le backend ne voit donc ni une pause de 3 s (E01-REQ-09), ni un blocage de 30 s (E01-REQ-07). Au retour, le client lit d'abord de vieilles lignes. | Le navigateur confirme les lignes reçues. Le backend garde au plus 0,5 s de lignes non confirmées, jette les autres, et note une coupure après 1 s sans confirmation. | Winston |
| T-2 | **Un simulateur en 8 bits ne tient pas les critères.** Au format `cu8` de la RTL-SDR, la porteuse à -60 dBFS est fausse de 5 à 11 dB et de faux pics montent jusqu'à -56 dBFS. | Le simulateur livre des échantillons en 16 bits ou en flottant, avec un bruit moyen de -90 dBFS par point au plus. À -85 dBFS, des pointes de bruit dépassent déjà -80. | Winston |
| T-3 | **L'interface entre backend et navigateur n'est pas écrite.** Tess ne peut pas écrire de test avant le code sans elle. | Fixer l'adresse du WebSocket, le format des messages, un numéro et une heure UTC par ligne, la fréquence de chaque point, les noms des événements du journal et des variables `SDRLAB_*`. | Winston |
| T-4 | **La « source de test » de la story n'a pas de point d'entrée.** Il faut déclarer 1 000 pertes et suspendre le flux. | `bootstrap` permet d'assembler l'application avec une source `IqSource` fournie. La source de test reste dans `backend/tests/`. | Winston |
| T-5 | **Le cas d'un `Origin` absent n'est pas décrit.** Un navigateur n'en envoie pas pour ouvrir la page, mais en envoie un pour un WebSocket. | Accepter l'absence en HTTP. La refuser pour un WebSocket. | Le sponsor, puis Sofia dans la story |

## Hors périmètre

| Item | Reasoning | Mitigation |
|---|---|---|
| Tenue du Pi 3 pendant une heure | Story 5 | Essai sur le Pi, avec la SDR et un navigateur |
| Changement de bande et de gain, saturation | Story 2 | La story 1 vérifie seulement que les commandes sont désactivées |
| Fichier IQ, autres palettes, curseur | Stories 3 et 4 | Ajout à ce document avant chaque story |
| SDR réelle et son pilote | E02 | Le simulateur ne prouve rien sur la réception réelle |

## Risques

### High-Priority Risks (Score ≥6)

| Risk ID | Category | Description | Probability | Impact | Score | Mitigation | Owner | Timeline |
|---|---|---|---|---|---|---|---|---|
| R-001 | TECH | Fenêtre et moyennage de la FFT non fixés (question ouverte de l'epic et de la story) : les niveaux affichés peuvent être faux. | 2 | 3 | 6 | Fixer la fenêtre dans le plan d'Amelia ; tester aussi une porteuse entre deux points | Amelia | Avant le code de la FFT |

### Medium-Priority Risks (Score 3-4)

| Risk ID | Category | Description | Probability | Impact | Score | Mitigation | Owner |
|---|---|---|---|---|---|---|---|
| R-002 | SEC | Interface servie sans mot de passe (INV-7) : un site ouvert dans le même navigateur pourrait lire le flux, puis piloter la SDR à partir de la story 2. | 2 | 2 | 4 | Contrôle de `Host` et `Origin` (AD-8), couvert par des tests négatifs | Amelia |
| R-003 | OPS | L'environnement des agents n'a pas accès à Docker (story) : une image cassée ne se verrait qu'à la vérification du sponsor. | 2 | 2 | 4 | La CI construit l'image ARM64, la démarre et lit des lignes de spectre | Otto |

### Low-Priority Risks (Score 1-2)

Aucun risque dans cette tranche.

**Pourquoi R-001 est élevé.** Les deux porteuses de référence tombent exactement sur un point du spectre (+512 et -256). C'est le cas le plus favorable : il cache les erreurs. Entre deux points, l'écart mesuré atteint 1,7 dB avec une fenêtre de Hann et 4,1 dB sans fenêtre, pour une tolérance de 2 dB.

## Exigences non fonctionnelles

| NFR Category | Requirement / Threshold | Risk Link | Planned Validation | Evidence Needed |
|---|---|---|---|---|
| Sécurité | `Host` ou `Origin` inconnu refusé, en HTTP et en WebSocket | R-002 | Tests négatifs | Rapport pytest |
| Fiabilité | Message et reprise en moins de 5 s ; aucune perte pendant 30 s de blocage | - | Arrêt, gel de la liaison, client bloqué | Rapports pytest et Playwright, journal |
| Performance | 20 lignes par seconde, à 10 % près | - | Comptage sur 10 s | Rapport pytest |
| Maintenabilité | `core` sans adaptateur ni framework (AD-2) ; couverture de `core` ≥ 80 % | - | `import-linter`, couverture | Rapport de CI |
| Déploiement | Image ARM64 construite et démarrée | R-003 | CI | Journal de CI |

**Seuils inconnus :** processeur et mémoire sur le Pi 3. La story 5 les mesure.

## Conditions d'entrée et de sortie

**Avant que Tess écrive les tests**
- [x] Contrat d'interface relu par le sponsor.
- [ ] Chromium et Playwright disponibles dans le conteneur de développement ou en CI (Otto). Ils manquent aujourd'hui.

**Avant de proposer l'acceptation de la story**
- [ ] Tous les tests P1 et P2 réussis sur le même commit, sans nouvelle tentative automatique.
- [ ] Aucune anomalie ouverte sur un critère de la story.
- [ ] Rapport de Tess écrit, avec les limites de la validation.
- [ ] Contrôle visuel du sponsor sur son Mac.

## Test Coverage Plan

P0 à P3 indiquent une priorité, pas un moment d'exécution. Les priorités suivent la conséquence d'un échec. SDR Lab est un outil personnel, sans donnée sensible ni service vital.

### P0 (Critical)

**Criteria :** impact critique, sans contournement sûr. Aucun test : dans la story 1, un échec prive le sponsor d'un affichage simulé, sans perte de données.

### P1 (High)

**Criteria :** comportement central ou complexe, contournement limité. Sans ces tests, le spectre affiché n'est pas digne de confiance.

| Requirement | Test Level | Risk Link | Test Count | Owner | Notes |
|---|---|---|---|---|---|
| E01-REQ-02, 03 : calcul du spectre | Unit | R-001 | 3 | Amelia | Mécanisme : calcul pur, sans frontière. `1.1-UNIT-001` porteuse sur un point : ± 2 dB. `1.1-UNIT-002` porteuse entre deux points : ± 2 dB. `1.1-UNIT-003` porteuses asymétriques : fréquences croissantes, spectre non inversé. |
| E01-REQ-03 : codage d'une ligne | Unit | - | 1 | Amelia | `1.1-UNIT-004` 2 048 octets, `dBFS = -octet / 2`, valeurs bornées à 0 et -127,5 dBFS. |
| E01-REQ-02, 03 : signal de référence | API | - | 2 | Tess | Sur 200 lignes reçues par WebSocket. `1.1-API-001` pics à 99,700 et 100,600 MHz à un point près, à -60 et -40 dBFS ± 2 dB. `1.1-API-002` rien au-dessus de -80 dBFS à plus de 5 points d'une porteuse. |
| E01-REQ-01 : cadence | API | - | 1 | Tess | `1.1-API-003` 200 lignes en 10 s, à 10 % près, numéros consécutifs. |
| E01-REQ-08 : origine contrôlée | API | R-002 | 7 | Tess | Mécanisme : contrôle des en-têtes, à la frontière HTTP. `1.1-API-004` à `007` `Host` puis `Origin` inconnus, en HTTP et en WebSocket : quatre refus, aucune ligne envoyée. `1.1-API-008` valeurs configurées acceptées. `1.1-API-009` `Origin` absent en HTTP : acceptée. `1.1-API-010` `Origin` absent en WebSocket : refusé. |
| E01-REQ-07 : navigateur lent | API | - | 3 | Tess | Un client bloqué 30 s, un client actif. `1.1-API-011` aucune perte au journal. `1.1-API-012` client actif sans trou. `1.1-API-013` au retour, après les 10 anciennes lignes au plus déjà parties, lignes de moins d'une seconde. Vérifier que des lignes ont été jetées ; sinon le test n'a rien prouvé (T-1). |
| E01-REQ-09 : coupures au journal | API | - | 3 | Tess | Sortie standard, en JSON et en UTC. `1.1-API-014` début après 3 s de suspension. `1.1-API-015` reprise. `1.1-API-016` fermeture de la page, distincte d'une coupure. |
| E01-REQ-10 : pertes au journal | API | - | 1 | Tess | `1.1-API-017` une source de test déclare 1 000 échantillons perdus : 1 000 au journal, avec l'heure UTC. |
| E01-REQ-01, 03, 05 : dessin de l'écran | Component | - | 4 | Tess | Navigateur réel, WebSocket simulé avec des lignes choisies. `1.1-COMP-001` ligne la plus récente en haut. `1.1-COMP-002` axe de 98,8 à 101,2 MHz, porteuses au bon endroit. `1.1-COMP-003` couleurs Inferno à -100, -55 et -10 dBFS, et légende avec ses bornes. `1.1-COMP-004` « Connexion au Raspberry Pi… » avant la première connexion. |
| E01-REQ-01, 04 : chaîne complète | E2E | - | 1 | Tess | `1.1-E2E-001` ouverture sans réglage : deux traces, courbe, « Source simulée ». |
| E01-REQ-06 : liaison perdue | E2E | - | 2 | Tess | `1.1-E2E-002` backend arrêté 10 s puis relancé : message en moins de 5 s, reprise en moins de 5 s sans recharger. `1.1-E2E-003` liaison gelée sans fermeture, comme un Wi-Fi coupé : mêmes délais. Ce second cas complète la story. |
| INV-4, AD-1 : image livrée | E2E | R-003 | 2 | Otto | Mécanisme : assemblage du backend, du frontend et du système dans l'image livrée. `1.1-E2E-004` image ARM64 construite. `1.1-E2E-005` image démarrée sans SDR : la page répond et une ligne arrive. |
| Contrôle du sponsor | E2E | - | 1 | Sponsor | `1.1-E2E-006` manuel, sur le Mac : étapes « Verify » de la story. |

**Total P1 :** 31 tests

### P2 (Medium)

**Criteria :** comportement secondaire, contournement acceptable.

| Requirement | Test Level | Risk Link | Test Count | Owner | Notes |
|---|---|---|---|---|---|
| AD-2 : dépendances du cœur | Integration | - | 1 | Amelia | `1.1-INT-001` un import interdit ajouté dans une copie de `core` fait échouer `import-linter`. |
| Limites de la story | Component | - | 2 | Tess | `1.1-COMP-005` seul l'onglet Spectre est visible. `1.1-COMP-006` fréquence et gain affichés mais désactivés, REC absent ou inactif. |

**Total P2 :** 3 tests

### P3 (Low)

**Criteria :** comportement rare ou cosmétique. Aucun test prévu.

## Execution Strategy

- **Pull request :** tous les tests automatisés, sans SDR ni pilote (INV-4). Objectif : moins de 15 minutes, construction de l'image comprise. Playwright tourne en parallèle ; les tests de durée tournent seuls pour ne pas fausser les délais.
- **Nightly / Weekly :** rien pour la story 1. L'essai d'une heure appartient à la story 5.
- **Test instable :** il compte comme un échec. Tess cherche la cause ; aucune nouvelle tentative automatique ne la masque.

## Données et outils

- **Signal de référence :** porteuses à 100,600 MHz (-40 dBFS) et 99,700 MHz (-60 dBFS), graine aléatoire fixe.
- **Résultats attendus :** calculés depuis la story, jamais recopiés du produit.
- **Position des points :** le point 1 024 est la fréquence centrale. Les porteuses sont donc attendues aux points 768 et 1 536.
- **Outils :** pytest pour le backend, Vitest pour les tests unitaires du frontend, Playwright pour le navigateur, un petit relais TCP en Python pour geler la liaison.
- **Emplacement proposé :** `backend/tests/acceptance/` et `frontend/tests/acceptance/` pour Tess ; les tests unitaires d'Amelia restent à part.

## Effort

Estimation, sans mesure à l'appui.

| Priority | Count | Effort |
|---|---|---|
| P1 | 31 | ~15 à 40 minutes de travail d'agent, exécutions comprises ; ~10 minutes pour le contrôle du sponsor |
| P2 | 3 | ~2 à 5 minutes de travail d'agent |

## Quality Gate Criteria

- P1 et P2 : 100 % de réussite. Le seuil habituel de 95 % en P1 ne convient pas : chaque test porte un critère d'acceptation.
- R-001 réduit : `1.1-UNIT-002` réussi avec la fenêtre retenue.
- Couverture de `backend/src/sdrlab/core` ≥ 80 %. Ce seuil signale un oubli ; il ne prouve pas la qualité des tests.
- L'avis qualité se rend après le rapport de Tess, à partir de preuves d'exécution.

## Plan de réduction de R-001

**Mitigation Strategy :** Amelia propose la fenêtre dans son plan et le sponsor la valide. Hann suffit d'après la mesure, avec 0,3 dB de marge ; Blackman-Harris laisse 1,0 dB de marge mais élargit les traces.
**Owner :** Amelia
**Timeline :** avant le code de la FFT
**Status :** Planned
**Verification :** `1.1-UNIT-001` à `003`, puis `1.1-API-001`

## Hypothèses et limites

1. Les mesures du client lent viennent du conteneur Linux des agents. Les valeurs changent sur le Pi et sur macOS, mais le mécanisme reste le même.
2. La marge de 5 points autour d'une porteuse convient à une fenêtre de Hann. À revoir si Amelia choisit une fenêtre plus large.
3. Le simulateur ne valide ni la réception réelle, ni les performances du Pi 3.
4. Murat, Tess et Amelia peuvent reposer sur le même modèle d'IA et partager des angles morts. Le contrôle du sponsor et des résultats calculés hors du produit limitent ce risque.

## Suite

1. **Le sponsor** a validé les choix de Winston le 2026-12-25.
2. **Otto** ajoute Chromium à l'environnement et prépare la CI. Ce travail peut avancer en parallèle.
3. **Tess** écrit les tests d'acceptation.
4. **Amelia** code, puis **Tess** valide dans une session séparée.

## Story 2 : bande, gain et saturation

**Statut :** Proposed, 2026-12-27. Tests écrits avant le code, dans la même conversation que lui, à la demande du sponsor. Tess doit donc valider dans une session séparée.

Risque principal : **un réglage affiché qui n'est pas celui de la source** (AD-6), ou un historique mal aligné. Le sponsor lirait alors une fausse fréquence.

| Exigence | Tests |
|---|---|
| E01-REQ-11, saisie | `1.2-API-001`, `1.2-COMP-001`, `1.2-COMP-002`, `1.2-E2E-001` |
| E01-REQ-12, glissement | `1.2-COMP-003`, sur la courbe et le spectrogramme |
| E01-REQ-13, historique et bande sans porteuse | `1.2-API-002`, `1.2-COMP-004`, `1.2-E2E-001` |
| E01-REQ-14, limites | `1.2-API-003`, `1.2-COMP-005`, `1.2-COMP-010`, `1.2-COMP-011`, `1.2-E2E-001` |
| E01-REQ-15, gain | `1.2-API-004`, `1.2-API-005`, `1.2-COMP-006`, `1.2-E2E-001` |
| E01-REQ-16, 17, saturation | `1.2-API-006` à `008`, `1.2-COMP-007`, `1.2-E2E-001` |
| E01-REQ-05, 06, commandes désactivées | `1.2-COMP-008`, `1.2-COMP-009` |
| E01-REQ-08, commande d'une origine inconnue | `1.2-API-009` |
| Journal, AD-3, AD-6 | `1.2-API-010`, `1.2-API-011`, `1.2-E2E-002`, `1.2-E2E-003` |

Tous sont en P1. `1.1-COMP-006` ne vérifie plus que les commandes sont désactivées, puisque cette story les active.

## Documents liés

- [Epic E01](../../initiative-sdr-lab/tickets/epic-spectre-sans-materiel/epic-spectre-sans-materiel.md)
- [PRD](../../prd-sdr-lab/prd-sdr-lab.md)
- [Architecture](../../arch-sdr-lab/arch-spine-sdr-lab.md)
- [Spec UX](../../ux-spectre/EXPERIENCE.md)
