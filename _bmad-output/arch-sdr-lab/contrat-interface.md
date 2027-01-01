---
title: "Contrat d'interface de SDR Lab"
status: final
created: "2026-12-25"
updated: "2027-01-01"
---

# Contrat d'interface de SDR Lab

Ce contrat permet d'écrire les tests, le backend et le frontend séparément. Il couvre les stories 1, 2 et 4 de E01, les stories 1 et 2 de E02, et les stories 2 à 5 de E08 (radio FM). Les stories suivantes ajoutent leurs champs ici ; un lecteur ignore les champs qu'il ne connaît pas. Les règles viennent de l'[architecture](arch-spine-sdr-lab.md).

## Configuration

`bootstrap` lit ces variables d'environnement.

| Variable | Défaut | Rôle |
|---|---|---|
| `SDRLAB_SOURCE` | `simulated` | Source active : `simulated` ou `rtlsdr` |
| `SDRLAB_SAMPLE_RATE_HZ` | `2400000` | Débit demandé à la SDR, en échantillons par seconde. Sans effet sur la source simulée. La radio FM demande un multiple de 240 000, au moins 1 200 000 (AD-15). |
| `SDRLAB_BIND_ADDRESS` | `0.0.0.0` | Adresse d'écoute |
| `SDRLAB_PORT` | `8000` | Port d'écoute |
| `SDRLAB_ALLOWED_HOSTS` | `localhost:8000,127.0.0.1:8000` | Valeurs acceptées dans `Host`. Les origines acceptées sont ces valeurs précédées de `http://`. |
| `SDRLAB_FFTS_PER_LINE` | `59` | FFT par ligne (AD-11) ; 59 couvre tout le signal à 2,4 Méch/s |
| `SDRLAB_STATIC_DIR` | `frontend/dist` | Dossier de l'interface construite, servi par `GET /` ; `/app/static` dans l'image |

Sur le Pi, `SDRLAB_ALLOWED_HOSTS` contient le nom ou l'adresse que le sponsor tape dans son navigateur.

## HTTP

| Requête | Réponse |
|---|---|
| `GET /` | La page de l'interface |
| `Host` inconnu | 403, `{"code": "host_not_allowed", "message": "…"}` |
| `Origin` présent et inconnu | 403, `{"code": "origin_not_allowed", "message": "…"}` |
| `Origin` absent | Acceptée |

### Réglage du récepteur

`PATCH /api/receiver`, corps JSON avec un champ ou les deux. Les autres champs sont refusés.

```json
{"center_frequency_hz": 100300000, "gain_db": 40.0}
```

| Cas | Réponse |
|---|---|
| Accepté | 200, avec les deux réglages demandés à la source : `{"center_frequency_hz": …, "gain_db": …}` |
| Fréquence hors des limites de la source | 422, `frequency_out_of_range`, message « Hors limites : la SDR couvre `{min}` à `{max}` MHz. » |
| Gain absent de la liste de la source | 422, `gain_not_supported` |
| Réglage refusé par la SDR | 422, `setting_refused` ; `message` est le message du pilote, tel quel |
| Source absente ou en erreur | 503, `source_unavailable` |
| Corps illisible, vide, champ inconnu ou mauvais type | 422, `invalid_command` |

- `center_frequency_hz` est un entier JSON ; `gain_db` est un nombre JSON.
- Un refus ne change aucun réglage, même si l'autre champ est valable. Après `setting_refused`, la source remet la SDR sur les réglages précédents.
- La réponse dit que la demande est acceptée. Seul l'état dit ce qui est actif (AD-6).
- Les bornes du message sont en MHz, sans zéro inutile : `24`, `1766`.

### Mode

`PUT /api/mode`, corps `{"mode": "spectrum"}` ou `{"mode": "fm_radio"}` (AD-16). L'application démarre en mode `spectrum`.

| Cas | Réponse |
|---|---|
| Accepté, ou mode déjà actif | 200, avec le mode demandé : `{"mode": …}` |
| Corps illisible, champ inconnu ou autre valeur | 422, `invalid_command` |
| Vers `fm_radio`, source absente ou en erreur, ou aucun bloc encore reçu | 503, `source_unavailable` |
| Vers `fm_radio`, débit de la source non accepté | 409, `sample_rate_not_supported`, message « La radio FM demande un débit multiple de 240 000 échantillons par seconde, au moins 1 200 000. » |
| Vers `fm_radio`, fréquence centrale refusée par la SDR | 422, `setting_refused` ; `message` est celui du pilote, tel quel |

- Le mode vaut pour toutes les pages. Un refus ne change ni le mode, ni la station, ni la bande.
- Demander le mode déjà actif n'a aucun effet, même sans source.
- À l'entrée en `fm_radio`, la station est la dernière choisie depuis le démarrage du backend, ou 100 MHz. Le backend place la bande selon AD-17.
- Le passage à `spectrum` est toujours accepté, même sans source. La bande et le gain restent ceux de la radio.
- Une absence ou une erreur de la source ne change pas le mode.

### Station FM

`PUT /api/radio/station`, corps `{"frequency_hz": 105500000}`. `frequency_hz` est un entier JSON, de 87 500 000 à 108 000 000 compris. L'arrondi au 0,1 MHz revient à l'interface.

| Cas, dans l'ordre de contrôle | Réponse |
|---|---|
| Accepté | 200, avec la station demandée : `{"frequency_hz": …}` |
| Corps illisible, champ inconnu ou mauvais type | 422, `invalid_command` |
| Mode `spectrum` | 409, `wrong_mode`, message « Ouvre l'onglet Radio pour choisir une station. » |
| Hors de la bande FM | 422, `frequency_out_of_range`, message « Une station FM va de 87,5 à 108 MHz. » |
| Source absente ou en erreur | 503, `source_unavailable` |
| Fréquence centrale refusée par la SDR | 422, `setting_refused` ; `message` est celui du pilote, tel quel |

- Un refus garde la station et la bande en cours.
- **Bande (AD-17) :** la fréquence centrale ne change pas si la station en est à 150 kHz au moins et reste à 200 kHz au moins du bord de la bande, bornes comprises. Sinon, elle passe 300 kHz sous la station.
- En mode `fm_radio`, `PATCH /api/receiver` accepte `gain_db` seul. Un corps valable qui contient `center_frequency_hz` est refusé avec 409, `wrong_mode`, message « En mode radio, choisis une station. » Le gain ne change pas non plus.

## WebSocket

Adresse : `/ws?page={page}&attempt={attempt}`. `page` est un identifiant tiré au hasard au chargement de la page. `attempt` vaut 0 à la première connexion réussie, puis augmente à chaque reconnexion.

Un `Host` inconnu, un `Origin` inconnu ou un `Origin` absent donnent un refus 403 avant l'ouverture.

### Ligne de spectre (binaire, backend vers navigateur)

2 080 octets, petit-boutiste.

| Position | Type | Champ |
|---|---|---|
| 0 | uint8 | Version du format : 1 |
| 1 | uint8 | Type de message : 1 |
| 2 | uint16 | Nombre de points : 2 048 |
| 4 | uint32 | `line_number`, croissant de 1 en 1 depuis le démarrage du backend |
| 8 | float64 | Heure UTC du dernier échantillon de la ligne, en ms depuis 1970 |
| 16 | float64 | `center_frequency_hz`, valeur entière |
| 24 | uint32 | `sample_rate_hz` |
| 28 | float32 | `gain_db` |
| 32 | uint8 × 2 048 | Niveaux : `dBFS = -octet / 2` |

- Fréquence du point `k`, à partir de 0 : `center_frequency_hz + (k - 1024) × sample_rate_hz / 2048`.
- Un saut de `line_number` signale des lignes jetées pour ce navigateur.

### État (JSON, backend vers navigateur)

Le backend l'envoie à l'ouverture, à chaque changement et au moins une fois par seconde.

```json
{"type": "state", "source": {"kind": "simulated", "error": null}, "reception": 0,
 "center_frequency_hz": 100000000, "sample_rate_hz": 2400000, "gain_db": 28.0,
 "limits": {"min_center_frequency_hz": 24000000, "max_center_frequency_hz": 1766000000,
            "gains_db": [0.0, 2.0, 4.0]},
 "saturated": false, "lost_samples": 0,
 "mode": "spectrum", "radio": null}
```

- `source.error` vaut `null` quand la source fonctionne. Sinon, c'est un objet :
  - `{"code": "absent", "message": "SDR not found"}` : aucune SDR n'est détectée ;
  - `{"code": "failed", "message": "…"}` : la SDR est présente mais ne fonctionne pas ; `message` est celui du pilote, tel quel.
- Pendant une absence ou une erreur, l'état continue d'arriver et `saturated` est faux. La fréquence, le débit, le gain et `limits` gardent leurs dernières valeurs. Ils valent tous les quatre `null` si aucune ligne n'a été calculée depuis le démarrage.
- `source.error` redevient `null` avec la première ligne qui suit le retour de la source.
- `reception` augmente à chaque nouvelle absence ou erreur. Quand il change, ou quand `source.error` n'est pas `null`, le navigateur efface la courbe et le spectrogramme. Il repart de 0 avec l'application. Le backend n'envoie aucune ligne d'avant la panne après l'état qui l'annonce.
- `limits` vient de la source. `gains_db` est croissant et ses pas peuvent être inégaux.
- `saturated` est vrai quand au moins 1 % des échantillons bruts reçus depuis une seconde sont en butée, sur I ou sur Q. La mesure repart de zéro à chaque réglage.
- `lost_samples` est le total des échantillons perdus depuis le démarrage de l'application, à la source et dans les files. Il est égal à la somme des `count` de `samples_lost`, à une seconde près. Les échantillons écartés après un réglage n'y comptent pas.
- `mode` vaut `spectrum` ou `fm_radio`. Il est toujours présent, même sans source.
- `radio` vaut `null` en mode `spectrum`. En mode `fm_radio`, c'est un objet :

  ```json
  {"station_frequency_hz": 105500000, "stereo_pilot": true,
   "rds": {"name": "SDR LAB", "text": "Un texte de la station"}}
  ```

  - `station_frequency_hz` est la station active. Elle reste la même pendant une absence ou une erreur, et la radio y reprend seule.
  - `stereo_pilot` est vrai quand la station diffuse en stéréo. Il est faux après chaque changement de station jusqu'à la détection du signal stéréo, et pendant une absence ou une erreur.
  - `rds.name` est le nom RDS de la station, de 8 caractères au plus. `rds.text` est son texte, de 64 caractères au plus. Les espaces du début et de la fin sont retirées ; un contenu vide vaut `null`.
  - Le backend publie seulement un nom entier ou un texte entier, dont chaque partie a été reçue deux fois à l'identique. Le nom et le texte sont indépendants. Chacun garde sa valeur jusqu'à ce que la suivante soit entière.
  - `rds.name` et `rds.text` valent `null` tant que rien n'est reçu, après un changement de station ou de mode, et pendant une absence ou une erreur de la source. Redemander la station en cours ne les efface pas.
  - Une mauvaise réception ne les efface jamais : ni les erreurs RDS, ni les échantillons perdus, ni l'arrêt du RDS sur la même station.
  - Le texte finit au caractère `0x0D`, ou à 64 caractères. Les caractères suivent la table latine du RDS (« é » vaut `0x82`). Un code inconnu devient une espace.
- Butée : 0 et 255 en `cu8` ; -32 768 et 32 767 en `ci16_le` ; ±1,0 et au-delà en `cf32_le`.

### Confirmation (JSON, navigateur vers backend)

Le navigateur l'envoie dès la réception de chaque ligne. Elle vaut pour toutes les lignes précédentes.

```json
{"type": "ack", "line_number": 1234}
```

### Son (binaire, backend vers navigateur)

Adresse : `/ws/audio`, sans paramètre. Les contrôles de `Host` et d'`Origin` sont ceux de `/ws`. La connexion est acceptée dans tous les modes ; le son n'arrive qu'en mode `fm_radio`, quand la source fonctionne (AD-18).

Un paquet fait 9 608 octets, petit-boutiste, et dure 50 ms.

| Position | Type | Champ |
|---|---|---|
| 0 | uint8 | Version du format : 1 |
| 1 | uint8 | Type de message : 2 |
| 2 | uint16 | Nombre d'instants `n` : 2 400 |
| 4 | uint32 | `packet_number`, croissant de 1 en 1 depuis le démarrage du backend |
| 8 | int16 × 2 × `n` | Gauche et droite entrelacées, à 48 kHz |

- Le backend envoie toujours les deux voies. Elles sont identiques pour une station mono.
- Un son trop fort est écrêté ; il ne change jamais de signe par débordement.
- Un saut de `packet_number` signale du son jeté pour ce navigateur.
- Le navigateur confirme chaque paquet dès sa réception. La confirmation vaut pour tous les paquets précédents :

  ```json
  {"type": "ack", "packet_number": 1234}
  ```

- Par navigateur, le backend garde au plus 10 paquets envoyés non confirmés, puis 10 paquets en attente, soit 1 s en tout. Au-delà, il jette le plus ancien des paquets en attente.
- Un changement de station ou de mode, une absence ou une erreur vident les paquets en attente. Le navigateur peut encore recevoir les paquets déjà envoyés.

### Délais

| Règle | Valeur |
|---|---|
| Lignes non confirmées, au plus | 10, soit 0,5 s |
| Coupure notée au journal | Aucune nouvelle confirmation depuis plus de 1 s |
| Liaison déclarée perdue par le navigateur | Aucun message depuis 3 s, ou connexion fermée |
| Essai de reconnexion, de `/ws` et de `/ws/audio` | Toutes les secondes, abandonné après 2 s |
| Avance du son dans le navigateur | Environ 300 ms ; recalage hors de 100 à 600 ms |
| Délai de réponse au ping WebSocket d'Uvicorn | 60 s, au lieu de 20 s, pour garder un navigateur bloqué 30 s |

Après un blocage, le navigateur lit d'abord les 10 anciennes lignes au plus déjà parties. Les suivantes datent de moins d'une seconde.

## Journal

Un objet JSON par ligne sur la sortie standard, avec `time` (UTC, ISO 8601, suffixe `Z`) et `event`.

| `event` | Autres champs | Quand |
|---|---|---|
| `app_started` | `source` | Démarrage |
| `display_opened` | `page` | Première ligne confirmée, `attempt` à 0 |
| `display_interrupted` | `page`, `since` | Coupure ; `since` est l'heure de la dernière confirmation |
| `display_resumed` | `page` | Première confirmation après une coupure, ou après une reconnexion (`attempt` supérieur à 0) |
| `display_closed` | `page` | Le navigateur ferme la page (code WebSocket 1001 ou 1000) |
| `source_absent` | `message` | Aucune SDR n'est détectée |
| `source_failed` | `message` | La SDR est présente mais ne fonctionne pas |
| `source_available` | – | Premiers échantillons reçus après une absence ou une erreur ; pas au premier démarrage réussi |
| `samples_lost` | `count`, `stage` (`source` ou `queue`) | Pertes, regroupées au plus une fois par seconde |

Les événements de la source s'écrivent à chaque changement d'état ou de cause, jamais à chaque nouvel essai. Une absence ou une erreur coupe aussi l'affichage : une page ouverte donne un `display_interrupted`, puis un `display_resumed`.

Une connexion rompue sans code de fermeture donne `display_interrupted`, jamais `display_closed`.

## Source IQ et assemblage

```python
# sdrlab.core.domain
@dataclass(frozen=True)
class IqBlock:
    samples: np.ndarray        # interleaved I, Q in the native sample format
    sample_format: str         # "cu8", "ci16_le" or "cf32_le" (SigMF names)
    center_frequency_hz: int
    sample_rate_hz: int
    gain_db: float
    lost_samples: int          # samples lost just before this block
    restarted: bool = False    # does not follow the previous block, without any loss

@dataclass(frozen=True)
class ReceiverSettings:
    center_frequency_hz: int
    gain_db: float

@dataclass(frozen=True)
class ReceiverLimits:
    min_center_frequency_hz: int
    max_center_frequency_hz: int
    gains_db: tuple[float, ...]          # ascending

# sdrlab.core.ports
class IqSource(Protocol):
    kind: str                            # "simulated" or "rtlsdr"
    limits: ReceiverLimits               # may be missing until open() returns
    settings: ReceiverSettings           # last settings applied, same remark
    def open(self) -> None: ...
    # Within the limits; from any thread. Raises sdrlab.core.ports.SettingRefused(message),
    # or SourceUnavailable when the source is closed.
    def apply(self, settings: ReceiverSettings) -> None: ...
    def read_block(self) -> IqBlock: ... # blocks until ready, called from the acquisition thread
    def close(self) -> None: ...

# sdrlab.bootstrap
def create_app(settings: Settings, source: IqSource | None = None) -> FastAPI: ...
```

- `Settings.from_env()` lit la configuration. Sans `source`, `create_app` crée celle que nomme `SDRLAB_SOURCE`.
- La source livre ses blocs au rythme réel.
- `open` et `read_block` lèvent `sdrlab.core.ports.SourceAbsent(message)`, une `OSError`, quand il n'y a pas de SDR, et une autre `OSError` quand elle ne fonctionne pas. L'application ferme alors la source, puis la rouvre toutes les secondes jusqu'à son retour. `close` peut être appelé plusieurs fois.
- Toute autre exception est un défaut du programme : l'application s'arrête et le conteneur la relance.
- Pleine échelle : 127,5 autour de 127,5 en `cu8` ; 32 768 en `ci16_le` ; 1,0 en `cf32_le`.
- Après `apply`, les blocs suivants portent les nouveaux réglages. Un bloc ne mélange jamais deux réglages.

### Source RTL-SDR

`RtlSdrSource` atteint la clé par un `Dongle`. Un test le remplace par un pilote simulé : `create_app(settings, RtlSdrSource(2_400_000, open_dongle))`.

```python
# sdrlab.adapters.outbound.rtlsdr
class RtlSdrSource:                      # an IqSource, kind "rtlsdr"
    def __init__(self, sample_rate_hz: int, open_dongle: Callable[[int], Dongle] = ...) -> None: ...

# Any failure of open_dongle or of a Dongle is an OSError with the message of the driver,
# or sdrlab.core.ports.SourceAbsent("SDR not found") when there is no dongle any more.
class Dongle(Protocol):
    limits: ReceiverLimits
    sample_rate_hz: int
    def set_center_frequency(self, frequency_hz: int) -> int: ...  # returns the active frequency
    def set_gain(self, gain_db: float) -> float: ...               # returns the active gain
    def read(self, on_samples: Callable[[bytes], None], size: int) -> None: ...  # until cancel()
    def cancel(self) -> None: ...        # called again until read() returns, and before close()
    def close(self) -> None: ...
```

- La source démarre à 100 MHz, avec le plus bas des gains de `limits`. À chaque réouverture, elle appelle `open_dongle` et applique les derniers réglages actifs, ou les plus proches que la nouvelle clé accepte.
- Le temps passé sans SDR ne compte pas comme une perte.
- `read` livre des tampons de `size` octets `cu8` au rythme réel. Un tampon livré en retard est rattrapé ensuite, comme le fait le pilote.
- **Pertes :** un retard rattrapé en moins de 2 s n'est pas une perte. Un retard qui reste compte comme perte, au plus 4 s après, à partir de 5 ms cumulées. Un écart d'horloge de 100 ppm au plus est ignoré.
- **Réglage :** la source écarte les échantillons pris avant la fin du réglage et pendant les 20 ms suivantes, même livrés en retard. Elle fait de même à chaque ouverture.
- Sans donnée pendant 3 s, la source est en erreur avec le message `the RTL-SDR sent nothing for 3 s`. Si `read` se termine sans exception, le message est `the RTL-SDR stopped sending samples`.

## Écran

- La courbe et le spectrogramme sont deux `canvas` nommés « Courbe de spectre » et « Spectrogramme » (`aria-label`).
- Dans le `canvas` du spectrogramme, un point du spectre occupe un pixel de large et une ligne un pixel de haut. Le CSS l'étire à la taille de l'écran.
- L'axe affiche ses fréquences en MHz sous forme de texte HTML, entre les deux `canvas`.
- La légende affiche ses bornes et l'unité (`-100`, `-10`, `dBFS`) sous forme de texte HTML, au-dessus de la courbe.
- Chaque onglet a le rôle `tab`.
- La fréquence centrale est un champ de texte dont le nom accessible contient « Fréquence », en MHz avec trois décimales.
- Le gain est un curseur (rôle `slider`) dont le nom accessible contient « Gain ». Le gain actif s'affiche en dB avec une décimale. Une flèche du clavier passe à la valeur acceptée voisine.
- La fréquence, le gain, la palette et le glissement sont actifs seulement quand la liaison est établie et que la source fonctionne.
- Quand la source est absente ou en erreur, la cause remplace la courbe, l'axe et le spectrogramme, qui sont invisibles. Une liaison perdue passe avant : son message s'affiche à la place.
- L'interface affiche tel quel le `message` d'un refus `frequency_out_of_range` ou `setting_refused`, jusqu'au prochain réglage accepté ou changement de bande.
- L'état de la source est « Source simulée » pour `simulated` et « SDR détectée » pour `rtlsdr`.
- Les pertes s'affichent sous la forme « Échantillons perdus : 1 410 510 », avec une espace fine insécable (U+202F) entre les milliers.
- Dans le `canvas` du spectrogramme, une fréquence inconnue est un pixel noir (0, 0, 0) ou transparent. Toutes les lignes sont placées selon la bande de la ligne la plus récente.
- Les textes affichés viennent de la [spec UX](../ux-spectre/EXPERIENCE.md#états).

### Onglet Radio

- Les onglets s'appellent « Spectre » et « Radio ». L'onglet sélectionné suit `mode`.
- La fréquence affichée est une image (rôle `img`) dont le nom accessible a la forme `98.5 MHz`, avec un point décimal.
- La station est un champ de texte dont le nom accessible est « Fréquence de la station en MHz ». Il accepte la virgule et le point.
- Volume est un curseur (rôle `slider`) nommé « Volume », de 0 à 100. Le gain garde les règles de l'onglet Spectre.
- « Muet » est un bouton dont `aria-pressed` donne l'état. Quand le navigateur bloque le son, ce bouton s'appelle « ▶ Écouter ».
- Les témoins sont des images (rôle `img`) nommées « STEREO » et « MUET », présentes seulement quand elles sont allumées. Éteints, leurs textes restent dessinés et sont masqués aux aides techniques (`aria-hidden`).
- Le nom et le texte RDS sont deux éléments de rôle `group`, nommés « Nom de la station » et « Texte de la station ». Sans nom, le premier contient « En attente du nom de la station… » ; sans texte, le second est vide.
- Le message d'un refus de station remplace le texte RDS et laisse le nom. Une source absente ou en erreur, ou une liaison perdue, remplace les deux : ces éléments sont alors absents.
- Tout le son passe par le `destination` d'un seul `AudioContext`. Muet y met le niveau à zéro sans suspendre le contexte (AD-19).
- L'onglet Radio ouvre `/ws/audio` quand il s'affiche et le ferme quand il disparaît.
- Les textes affichés viennent de la [spec UX de la radio](../initiative-sdr-lab/tickets/epic-radio-fm/ux-epic-radio-fm/EXPERIENCE.md#états).

### Choix de la station au clic

Ces éléments sont dans l'onglet Radio. Le backend ne reçoit rien de plus que `PUT /api/radio/station`.

- Le spectrogramme est un `canvas` (rôle `img`) nommé « Spectrogramme de la radio ». Il suit les règles du spectrogramme de l'onglet Spectre : pixels, noir des fréquences inconnues, historique décalé quand la bande change, palette. Un axe en MHz, en texte HTML, l'accompagne.
- Le repère est une image (rôle `img`) nommée « Station écoutée », posée sur le spectrogramme. Elle est centrée sur la station et large de 200 kHz.
- L'échelle est un élément de rôle `group` nommé « Échelle FM ». Son bord gauche vaut 87,5 MHz et son bord droit 108 MHz ; l'échelle est linéaire.
- Dans l'échelle, l'aiguille est une image nommée « Aiguille », centrée sur la station. La zone claire est une image nommée « Bande reçue » : elle couvre la bande reçue, coupée aux bords de l'échelle.
- Le repère et l'aiguille montrent la station de l'état, jamais celle qui est seulement demandée. La zone claire montre la bande de l'état.
- **Fréquence sous le curseur :** celle du milieu du pixel CSS sous la souris, arrondie au 0,1 MHz le plus proche. Sur l'échelle, elle reste entre 87,5 et 108 MHz. Un clic demande exactement cette fréquence.
- **Lecture :** un élément de rôle `group` nommé « Fréquence sous le curseur » contient cette fréquence, sous la forme `100.6 MHz`. Il est invisible hors survol. Il ne reçoit pas la souris.
- **Clic :** un appui puis un relâchement du bouton principal, sans que la souris s'éloigne de plus de 3 pixels CSS du point d'appui. Le clic vaut au point d'appui. Tout autre geste est un glissement : il n'envoie aucune commande et ne déplace pas l'image, même s'il revient à son départ.
- Un clic sous 87,5 MHz ou au-dessus de 108 MHz sur le spectrogramme envoie la demande. Le refus du backend s'affiche comme celui d'une fréquence saisie.
- Quand la source est absente ou en erreur, ou que la liaison est perdue, un clic n'envoie rien et la lecture est invisible.

### Réglages et analyseur du son

Ces éléments sont dans l'onglet Radio. Tout se passe dans le navigateur : le backend ne change pas (AD-19).

**Réglages**

- « Graves » et « Aigus » sont deux curseurs (rôle `slider`) portant ces noms, de -10 à 10 par pas de 1. Leur valeur s'affiche à côté, avec son signe : `+4 dB`, `0 dB`, `-3 dB`. Un double-clic sur un curseur le remet à 0.
- « Mono » est un bouton dont `aria-pressed` donne l'état.
- Le témoin « MONO » suit les règles des deux autres. Mono activé l'allume et éteint « STEREO », quelle que soit la station.
- En mono, chaque haut-parleur reçoit la moyenne des deux voies.
- Les graves agissent au-dessous de 200 Hz environ et les aigus au-dessus de 3 kHz environ. Un son de 1 kHz change de 1 dB au plus.
- Ces réglages, le volume et Muet restent actifs quand la source ou la liaison manque.

**Mémoire**

- Le navigateur garde les cinq réglages dans `localStorage`, clé `sdrlab.sound`, en JSON :

  ```json
  {"volume": 60, "bass": 0, "treble": 0, "muted": false, "mono": false}
  ```

- Ces valeurs sont aussi celles de départ. Un champ absent, d'un autre type, hors de sa plage ou non entier prend la sienne ; les autres champs sont gardés. Un texte illisible donne les cinq valeurs de départ.
- Une page lit cette clé à son ouverture seulement : elle ne suit pas les réglages d'une autre page ouverte.

**Analyseur**

- L'analyseur est un `canvas` (rôle `img`) nommé « Analyseur du son ». Les repères de fréquence sont en texte HTML, hors du `canvas`.
- Il est divisé en 28 colonnes de même largeur, une par barre, et en 16 rangées de même hauteur, une par segment. Le centre de la barre `i`, de 0 à 27, vaut `40 × 375^(i / 27)` Hz, soit de 40 Hz à 15 kHz. Chaque barre couvre les fréquences plus proches de son centre que des autres, sur une échelle logarithmique.
- Une barre montre le niveau le plus haut de ses fréquences, sur 60 dB, du bas vers le haut.
- Au centre de chaque segment, hors du trait : `#5FF2D2` s'il est allumé, `#D6FFF6` pour la crête au-dessus de la barre, sombre s'il est éteint.
- La crête suit la barre vers le haut, puis redescend d'environ 27 dB par seconde.
- Sans son reçu, ou quand le navigateur bloque le son, aucun segment n'est allumé et les crêtes disparaissent, en 3 s au plus.
- Le trait est `#FFB347`, cerné de noir. À 0 dB, il est horizontal. Il monte à gauche avec les graves et à droite avec les aigus, et descend avec des valeurs négatives. Il reste visible sans son.
- Mesure : après Mono, Graves et Aigus, avant Volume et Muet.

**Écran :** à 1280 × 720, tout l'onglet tient sans défilement, avec 170 px de spectrogramme au moins.

### Palette

- La palette est une liste déroulante HTML (`select`, rôle `combobox`) dont le nom accessible est « Palette ». Ses options sont, dans cet ordre : « Inferno », « Viridis », « Classique SDR », « Gris ».
- Une palette compte 256 couleurs, réparties de -100 à -10 dBFS. Un niveau hors de l'échelle prend la couleur de la borne la plus proche.
- Inferno et Viridis sont les tables de Matplotlib. Les deux autres sont interpolées entre des couleurs à intervalles égaux, de -100 à -10 dBFS :
  - Classique SDR : `#000020`, `#0000a0`, `#00a0ff`, `#ffff00`, `#ff4000`, `#ffffff` ;
  - Gris : `#000000`, `#ffffff`.
- La barre de la légende est une image (rôle `img`) dont le nom accessible est « Échelle de couleurs ». Elle va de -100 dBFS à gauche à -10 dBFS à droite.
- Le navigateur garde le choix dans `localStorage`, clé `sdrlab.palette` : `inferno`, `viridis`, `classic` ou `grey`. Toute autre valeur donne Inferno.

### Lecture sous la souris

- Le texte de lecture est un élément de rôle `group` dont le nom accessible est « Lecture ». Son contenu a la forme `100.600 MHz · -40 dBFS`, avec un point décimal comme le champ de fréquence.
- Sans niveau connu, le contenu a la forme `100.600 MHz · – dBFS`, avec un tiret demi-cadratin.
- La fréquence est celle du milieu du pixel CSS sous la souris. Le niveau est le plus haut des points que ce pixel couvre, même en partie.
- La ligne verticale est blanche, large d'un pixel CSS, à la place du pixel sous la souris. Elle est décorative et n'a pas de nom accessible ; un test la vérifie sur les pixels de l'écran.
- Hors survol, ou sans liaison établie, la ligne et le texte sont invisibles.
