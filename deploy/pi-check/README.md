# Test de la SDR sur le Raspberry Pi

Cette image vérifie que le Pi reçoit les échantillons de la clé RTL-SDR sans trop de pertes.

## Lancer le test

Sur le Pi, clé et antenne branchées, dans ce dossier :

```bash
docker build -t sdrlab-pi-check .
docker run --rm --device /dev/bus/usb sdrlab-pi-check               # environ 2 minutes
docker run --rm --device /dev/bus/usb sdrlab-pi-check --minutes 60  # test d'une heure
```

Options : `--rate 1000000` réduit la largeur de bande, `--frequency 100000000` change la fréquence en Hz.

## Ce qui est vérifié

| Test | Question |
|---|---|
| Compteur USB | Des échantillons se perdent-ils entre la clé et le Pi ? |
| Capture | Des données arrivent-elles vraiment ? |
| Réception continue | Le Pi suit-il avec pyrtlsdr et une FFT en Python ? |

Seuils du PRD (OKR-4), définis sur une heure : 1 % de pertes au plus pour réussir, 0,1 % pour le niveau « good ».

## Limites

- Le test n'inclut ni serveur web ni navigateur. L'essai complet se fera avec E01.
- Les pertes de la réception continue sont estimées avec l'horloge du Pi. Sur une minute, un seul bloc en retard compte pour environ 0,05 %.

## En cas de problème

- **`No supported devices found` :** vérifier que `lsusb` montre la clé sur le Pi.
- **`usb_claim_interface error -6` :** un autre programme ou le pilote TV du noyau occupe la clé. Essayer `sudo modprobe -r dvb_usb_rtl28xxu`.
