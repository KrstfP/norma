# SDR Lab

Application web personnelle pour observer la radio, servie par un Raspberry Pi 3.

## Environnement de développement

```bash
docker compose up -d --build
docker compose exec claude-rf bash
claude   # tu es déjà authentifié
```

## Installer les images sur le Raspberry Pi

Les images se construisent sur le Mac, puis s'envoient au Pi par SSH. Remplacer `pi@raspberrypi.local` par l'utilisateur et l'adresse du Pi.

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

Sur le Mac, à la racine du dépôt :

```bash
DOCKER_DEFAULT_PLATFORM=linux/arm64 docker compose -f deploy/compose.yml build
docker save sdrlab:local | gzip | ssh pi@raspberrypi.local docker load
```

**La première fois seulement**, donner au groupe `plugdev` le droit d'ouvrir la clé. Sur le Mac :

```bash
scp deploy/60-sdrlab-rtlsdr.rules pi@raspberrypi.local:/tmp/
```

Puis sur le Pi, avant de débrancher et rebrancher la clé :

```bash
sudo install -o root -g root -m 644 /tmp/60-sdrlab-rtlsdr.rules /etc/udev/rules.d/
sudo udevadm control --reload
```

Sur le Pi, clé et antenne branchées :

```bash
docker rm -f sdrlab   # seulement pour remplacer une version déjà installée
docker run -d --name sdrlab --restart unless-stopped -p 8000:8000 \
  -v /dev/bus/usb:/dev/bus/usb --device-cgroup-rule 'c 189:* rmw' \
  --group-add "$(getent group plugdev | cut -d: -f3)" \
  -e SDRLAB_SOURCE=rtlsdr \
  -e SDRLAB_ALLOWED_HOSTS="$(hostname).local:8000,$(hostname):8000,$(hostname -I | awk '{print $1}'):8000" \
  sdrlab:local
```

Puis ouvrir <http://raspberrypi.local:8000> depuis le Mac.

La clé peut être débranchée et rebranchée sans toucher au conteneur. Un conteneur créé avec `--device /dev/bus/usb` ne voit que la clé présente à son démarrage : le recréer avec la commande ci-dessus. `189` est le numéro des périphériques USB sous Linux.

`SDRLAB_ALLOWED_HOSTS` liste les adresses du Pi telles qu'elles sont tapées dans le navigateur, port compris, séparées par des virgules. La commande y met le nom et l'IP du Pi. Les jokers (`*`) ne sont pas acceptés. Si l'IP du Pi change, recréer le conteneur.

Pour lancer l'application sur le Mac : [deploy](deploy/README.md).

### En cas de problème

| Symptôme | Solution |
|---|---|
| Erreur 403 dans le navigateur | Ajouter l'adresse tapée à `SDRLAB_ALLOWED_HOSTS`, puis recréer le conteneur |
| `permission denied` avec Docker sur le Pi | `sudo usermod -aG docker $USER`, puis se reconnecter |
| `LIBUSB_ERROR_ACCESS` | Installer la règle `60-sdrlab-rtlsdr.rules`, rebrancher la clé, puis recréer le conteneur |
| `usb_claim_interface error -6` | Le pilote TV du Pi occupe la clé : `sudo modprobe -r dvb_usb_rtl28xxu` |
| `SDR not found` dans l'interface | Vérifier que `lsusb` montre la clé sur le Pi |
| L'interface affiche une erreur après un rebranchement | Vérifier que le conteneur a été créé avec la commande ci-dessus |
| `No supported devices found` | Vérifier que `lsusb` montre la clé sur le Pi |
