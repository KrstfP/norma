# Rapport de test : story 1, commit 28434bc

**Auteur :** Tess, 2026-12-27. **Statut :** `Proposed`. L'avis qualité revient à Murat, l'acceptation au sponsor.

## Conclusion

- **Prouvé :** les 26 tests d'acceptation réussissent sur le code final, ainsi que le contrôle négatif d'AD-2. `API-012`, qui échouait le 26 à cause des sauts d'horloge, réussit sans modification.
- **Échoué :** rien. Aucune anomalie ouverte.
- **Non vérifié :** l'image Docker, la CI et le contrôle visuel du sponsor sur son Mac. INV-4 n'est donc pas entièrement prouvé.

## Exécution

| Élément | Valeur |
|---|---|
| Commit | `28434bc`, branche `chore/bmad-setup` |
| Changements non commités | Tests seulement : retrait des marqueurs `skip`, de leurs commentaires et d'un `import pytest` devenu inutile. Code produit inchangé |
| Date | 2026-12-27, de 11:26 à 11:31 UTC |
| Environnement | Conteneur de développement, Linux 6.10.14 ARM64, Python 3.14.11, Playwright 1.66.1, Chromium sans fenêtre |
| Source | Simulateur de SDR Lab ; source de test scriptée pour les coupures et les pertes. Aucune SDR |
| Horloge | Surveillée pendant 200 s, tests d'acceptation compris : [aucun saut](raw/clock.txt) |

```bash
cd backend && uv run pytest tests/acceptance -v
cd frontend && npm run build && npx playwright test --retries=0
cd backend && uv run lint-imports && uv run pytest --ignore=tests/acceptance --cov=sdrlab.core --cov-fail-under=80
cd frontend && npm test
```

Sorties brutes : [API](raw/api.txt), [navigateur](raw/browser.txt), [mesures](raw/measure.txt) et [leur script](raw/measure.py), [unitaires backend](raw/unit-backend.txt), [unitaires frontend](raw/unit-frontend.txt), [AD-2](raw/ad2-negative.txt), [capture d'écran](raw/screen.png).

## Résultats

Les mesures chiffrées viennent d'un passage séparé, juste après les tests. « Test réussi » signifie que le test ne publie pas de valeur.

| Critère | Tests | Attendu | Mesuré | Statut |
|---|---|---|---|---|
| E01-REQ-01, ouverture et défilement | API-003, COMP-001, COMP-002, E2E-001 | 200 lignes en 10 s, à 10 % près ; la plus récente en haut | 200 lignes ; test réussi | réussi |
| E01-REQ-02, fréquence | API-001, COMP-002 | À un point près, environ 1,2 kHz | Écart de 0 Hz pour les deux porteuses | réussi |
| E01-REQ-03, niveau | API-001, API-002 | -40 et -60 dBFS, à 2 dB près ; le reste sous -80 dBFS | -40,0 et -60,0 dBFS ; reste à -86,5 dBFS au plus, à plus de 10 kHz des porteuses | réussi |
| E01-REQ-03, couleurs et légende | COMP-003, E2E-001 | Inferno, de -100 à -10 dBFS | Test réussi, visible sur la capture | réussi |
| E01-REQ-04 | E2E-001 | « Source simulée » | Test réussi, visible sur la capture | réussi |
| E01-REQ-05 | COMP-004 | « Connexion au Raspberry Pi… » | Test réussi | réussi |
| E01-REQ-06 | E2E-002, E2E-003 | Message, puis reprise, en moins de 5 s chacun | Test réussi | réussi |
| E01-REQ-07, acquisition et second navigateur | API-011, API-012 | Aucune perte ; aucun trou d'une seconde | 0 perte ; 700 lignes en 35 s ; plus long écart : 71 ms | réussi |
| E01-REQ-07, retour au direct | API-013 | Lignes de moins d'une seconde | 31 ms au plus, après les 10 premières lignes tolérées par le test | réussi |
| E01-REQ-08 | API-004 à API-010 | Cinq refus ; HTTP sans `Origin` accepté | Test réussi | réussi |
| E01-REQ-09 | API-014 à API-016 | Coupure, reprise et fermeture distinctes, en UTC | Test réussi | réussi |
| E01-REQ-10 | API-017 | 1 000 échantillons perdus au journal | Test réussi | réussi |
| Limites de la story | COMP-005, COMP-006 | Un seul onglet ; fréquence et gain désactivés | Test réussi, visible sur la capture | réussi |
| AD-2 | INT-001 | Un import interdit dans `core` fait échouer le contrôle | Code de sortie 1 sur la copie modifiée ; contrat respecté sur le vrai code | réussi |
| INV-4, tests sans SDR | Tous | Réussite en CI, sans SDR ni pilote | Réussite dans le conteneur ; CI jamais lancée | non exécuté (demande un push) |
| INV-4, image ARM64 | E2E-004, E2E-005 | Image construite, page servie | – | bloqué (pas d'accès à Docker) |
| Contrôle du sponsor | E2E-006 | Étapes « Verify » de la story | – | non exécuté (manuel) |

Tests unitaires : 36 sur 36 pour le backend, 9 sur 9 pour le frontend. Couverture de `core` : 98,67 %.

## Anomalies

Aucune.

## Limites

- Le simulateur ne prouve rien sur la vraie SDR ni sur la tenue du Pi 3 ; c'est l'objet de l'essai d'une heure (ticket 5).
- `API-012` mesure les écarts avec l'horloge murale. Il échouera à tort si l'horloge saute pendant le test, comme le 26. Proposition pour Murat : mesurer ces écarts avec une horloge monotone, sans changer la tolérance.
- Une seule exécution complète des tests d'acceptation. Seul le scénario du navigateur bloqué a été rejoué, par le script de mesure.
- Les dernières corrections d'Amelia n'ont pas eu de seconde revue de code.
- L'auteur du code et la testeuse sont des modèles d'IA qui peuvent partager des angles morts. Le contrôle du sponsor est la seule vérification humaine.
