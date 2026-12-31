# SDR Lab

Application web personnelle pour observer la radio, servie par un Raspberry Pi 3.

## Environnement de développement

```bash
docker compose up -d --build
docker compose exec claude-rf bash
claude   # tu es déjà authentifié
```

## Installer les images sur le Raspberry Pi

L'application se construit sur le Pi, dans une copie du dépôt. Le test de la clé se construit sur le Mac, puis s'envoie au Pi par SSH : remplacer `pi@raspberrypi.local` par l'utilisateur et l'adresse du Pi.

**Prérequis :** Docker sur le Mac et sur le Pi, et un système 64 bits sur le Pi. `ssh pi@raspberrypi.local uname -m` doit répondre `aarch64`.

### Test de la clé SDR (`pi-check`)

Sur le Mac, à la racine du dépôt :

```bash
docker build --platform linux/arm64 -t sdrlab-pi-check deploy/pi-check
docker save sdrlab-pi-check | gzip | ssh pi@raspberrypi.local docker load
```

Sur le Pi, clé et antenne branchées :

```bash
docker run --rm --device /dev/bus/usb sdrlab-pi-check | tee pi-check.txt
```

Options et contenu du test : [deploy/pi-check](deploy/pi-check/README.md).

### Application SDR Lab

Sur le Pi, l'application reçoit la clé RTL-SDR. Sans `SDRLAB_SOURCE=rtlsdr`, elle affiche un signal simulé.

Toutes les commandes se lancent sur le Pi, à la racine du dépôt.

**La première fois seulement**, donner au groupe `plugdev` le droit d'ouvrir la clé, puis la débrancher et la rebrancher :

```bash
sudo install -o root -g root -m 644 deploy/60-sdrlab-rtlsdr.rules /etc/udev/rules.d/
sudo udevadm control --reload
```

Pour installer l'application, et pour chaque mise à jour, clé et antenne branchées :

```bash
docker compose -f deploy/compose.pi.yml up -d --build
```

Le conteneur est remplacé tout seul. Si la construction échoue, la version en cours continue de tourner. La fréquence et le gain reviennent à leur valeur de départ.

| Besoin | Commande |
|---|---|
| Redémarrer sans mettre à jour | `docker compose -f deploy/compose.pi.yml restart` |
| Lire le journal | `docker compose -f deploy/compose.pi.yml logs --follow` |
| Arrêter | `docker compose -f deploy/compose.pi.yml stop` |

Si un conteneur `sdrlab` a été créé avec `docker run`, le supprimer une fois avant : `docker rm -f sdrlab`.

Les valeurs par défaut de [compose.pi.yml](deploy/compose.pi.yml) sont celles du Pi du projet. Pour un autre Pi, créer un fichier `deploy/.env` :

```bash
echo "PLUGDEV_GID=$(getent group plugdev | cut -d: -f3)" > deploy/.env
echo "SDRLAB_ALLOWED_HOSTS=$(hostname).local:8000,$(hostname):8000,$(hostname -I | awk '{print $1}'):8000" >> deploy/.env
```

Puis ouvrir <http://pi5-rf.local:8000> depuis le Mac, avec le nom du Pi.

La clé peut être débranchée et rebranchée sans toucher au conteneur. Avec `devices` au lieu de `device_cgroup_rules`, le conteneur ne verrait que la clé présente à son démarrage. `189` est le numéro des périphériques USB sous Linux.

`SDRLAB_ALLOWED_HOSTS` liste les adresses du Pi telles qu'elles sont tapées dans le navigateur, port compris, séparées par des virgules. Les jokers (`*`) ne sont pas acceptés. Si l'IP du Pi change, la corriger dans `compose.pi.yml` ou dans `deploy/.env`, puis relancer la commande d'installation.

Pour lancer l'application sur le Mac : [deploy](deploy/README.md).

### En cas de problème

| Symptôme | Solution |
|---|---|
| Erreur 403 dans le navigateur | Ajouter l'adresse tapée à `SDRLAB_ALLOWED_HOSTS`, puis relancer la commande d'installation |
| `permission denied` avec Docker sur le Pi | `sudo usermod -aG docker $USER`, puis se reconnecter |
| `LIBUSB_ERROR_ACCESS` | Installer la règle `60-sdrlab-rtlsdr.rules`, rebrancher la clé, puis redémarrer le conteneur |
| `usb_claim_interface error -6` | Le pilote TV du Pi occupe la clé : `sudo modprobe -r dvb_usb_rtl28xxu` |
| `SDR not found` dans l'interface | Vérifier que `lsusb` montre la clé sur le Pi |
| L'interface affiche une erreur après un rebranchement | Vérifier que le conteneur a été créé avec `compose.pi.yml` |
| `No supported devices found` | Vérifier que `lsusb` montre la clé sur le Pi |
