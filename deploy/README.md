# Image de SDR Lab

État : `non vérifié`. L'image se construira quand le backend et le frontend de la story 1 existeront.

## Lancer sur le Mac

À la racine du dépôt :

```bash
docker compose -f deploy/compose.yml up --build --detach
python3 deploy/smoke_test.py
```

Le second script doit répondre `OK: page served and one 2080-byte spectrum line received from localhost:8000`. L'interface est sur <http://localhost:8000>.

- Arrêter puis relancer : `docker compose -f deploy/compose.yml stop`, puis `start`.
- Lire le journal : `docker compose -f deploy/compose.yml logs --follow`
- Ouvrir l'interface sous un autre nom : lancer avec `SDRLAB_ALLOWED_HOSTS=nom:8000`.

## Ce que l'image et la CI attendent du code

| Partie | Attendu |
|---|---|
| Backend | `backend/pyproject.toml` et `uv.lock` ; paquet `sdrlab` lancé par `python -m sdrlab` ; code de sortie 0 à l'arrêt |
| Outils du backend | Groupe `dev` avec pytest, pytest-cov, Ruff et import-linter |
| Fichiers de l'interface | Servis depuis le dossier `SDRLAB_STATIC_DIR` |
| Frontend | `package-lock.json` et les scripts `build` (vers `dist`), `lint`, `typecheck` et `test` ; `test` ne reste pas en mode surveillance |
| Tests d'acceptation | `backend/tests/acceptance/` avec pytest ; `frontend/playwright.config.ts` avec `@playwright/test` 1.66.1, la version de Chromium du conteneur |

La CI tourne sur chaque pull request vers GitHub, en ARM64 et sans SDR. Elle échouera tant que ce code n'existe pas.
