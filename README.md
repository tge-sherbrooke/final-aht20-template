# Examen FINAL-AHT20 -- Capteur AHT20 + decision REST

Cours 243-413-SH -- Objets connectes et mobilite
Duree: 2 heures | Ponderation: 35%

---

## Votre configuration

- **Numero d'etudiant:** `1234567` (remplacez par votre numero d'etudiant a 7 chiffres dans `STUDENT_ID`)
- **Serveur de decision:** `http://10.240.7.107:8000` (URL fournie le jour J)
- **Pas d'authentification**

Modifiez `BASE_URL` (URL fournie par l'instructeur) et `STUDENT_ID` (votre numero d'etudiant a 7 chiffres) dans `main.py`.

---

## Scenario

Vous developpez un **client de mesure ambiante** qui interroge un
**serveur de decision** distant via HTTP. Votre Raspberry Pi lit
cycliquement la temperature et l'humidite du capteur AHT20. Quand
la temperature reste stable suffisamment longtemps, vous envoyez
la mesure au serveur, qui retourne une categorie (`chaud`,
`normal`, `froid`) que vous affichez en console.

```
   +-----------+   lecture I2C 2 Hz   +-----------+
   |  AHT20    | -------------------> |  Pi       |
   +-----------+                      |  client   |
                                      +-----------+
                                          |  POST /decider
                                          |  {valeur, duree_stable, humidite}
                                          v
                                      +-----------+
                                      |  Serveur  |
                                      |  Flask    |
                                      +-----------+
                                          |  {"decision": "chaud"}
                                          v
                                      [affichage console]
```

**Interaction physique** : posez votre doigt sur le AHT20 pour
faire monter la temperature. Apres ~3 secondes de stabilite dans
la nouvelle plage, la decision `chaud` doit revenir. Retirez le
doigt pour observer la redescente et une nouvelle decision.

---

## Endpoints disponibles sur le serveur API REST

### GET `/sante`

Permet de vérifier que le serveur est en ligne. Si 'service' n'est pas 'decider-aht20', vous devez arreter votre programme car il y a un problème.

Reponse : `200 OK` avec `{"ok": true, "service": "decider-aht20"}`.

### GET `/config` (optionnel)

Permet de récupérer les seuils et l'unité du serveur (purement informatif).

Reponse : `{"seuil_chaud": 26.0, "seuil_froid": 22.0, "unite": "celsius"}`.

### POST `/decider`

Envoie une mesure stable et recoit la decision.

| Champ | Type | Obligatoire | Description |
|-------|------|-------------|-------------|
| `valeur` | float | oui | Temperature stable mesuree (Celsius) |
| `duree_stable` | float | oui | Duree de stabilite effective (secondes) |
| `humidite` | float | oui | Humidite courante (%) |
| `student_id` | str | recommande | Votre identifiant |

Exemple de payload :

```json
{
  "valeur": 27.3,
  "duree_stable": 3.2,
  "humidite": 48.5,
  "student_id": "1234567"
}
```

Exemple de reponse :

```json
{
  "decision": "chaud",
  "valeur_recue": 27.3,
  "seuil_chaud": 26.0,
  "seuil_froid": 22.0
}
```

Codes possibles : `200` (OK), `400` (JSON invalide ou champ manquant),
`415` (Content-Type non JSON).


---

## Branchement des composants

| Composant | Pin RPi (Board) | GPIO (BCM) | Fonction |
|-----------|-----------------|------------|----------|
| AHT20 VCC | Pin 1 | 3.3V | Alimentation capteur |
| AHT20 GND | Pin 9 | GND | Masse capteur |
| AHT20 SDA | Pin 3 | GPIO 2 (SDA1) | Donnees I2C |
| AHT20 SCL | Pin 5 | GPIO 3 (SCL1) | Horloge I2C |

Aucun actionneur. La "decision" est purement logicielle.

---

## Phases de l'examen

### Phase 1 - Acquisition I2C (25 pts)

- Capteur AHT20 via `adafruit_ahtx0.AHTx0(board.I2C())`.
- Lecture de `.temperature` (float en Celsius) et
  `.relative_humidity` (float en %).
- Pas de conversion manuelle : la bibliotheque gere tout.

### Phase 2 - Client REST (35 pts)

- Module `requests` (synchronisme classique).
- `GET /sante` au demarrage avec **timeout obligatoire** (typ. 2 s).
- `POST /decider` avec payload JSON conforme.
- Parsing de la reponse via `.json()`.
- Verification du code HTTP (`.raise_for_status()` ou
  `.status_code`).
- **Tous les appels** doivent etre dans un bloc `try/except` pour
  attraper `requests.RequestException` (timeout, ConnectionError).

### Phase 3 - Minuteur + stabilite (40 pts)

- Boucle non-bloquante : **aucun `time.sleep(...)` superieur a
  50 ms**. Un `time.sleep(0.01)` pour ne pas surcharger le CPU est
  tolere.
- Cadence des lectures via `time.monotonic()` :
  - Lecture toutes les `PERIODE_LECTURE` secondes.
- Historique glissant des dernieres lectures (timestamp + valeur).
- **Detection de stabilite** : la fenetre est stable si
  `max(T) - min(T) <= DELTA_STABILITE` sur >= `DUREE_STABLE_REQUISE`
  secondes.
- **Anti-rebond** : pas plus d'un `POST /decider` toutes les
  `PERIODE_MIN_ENTRE_POSTS` secondes.
- Affichage temps reel sur une ligne :

      T= 24.8 C | H= 48.5 % | stable= 1.5 s | decision= chaud

---

## Contraintes importantes

* **Timeout obligatoire** sur chaque appel `requests` (lever
  rapidement si le serveur ne repond pas).
* **Aucun `time.sleep` superieur a 50 ms** dans `boucle_principale`.
* **Gestion d'erreurs reseau** : un POST qui echoue ne doit pas
  faire planter la boucle.
* `time.monotonic()` obligatoire pour la cadence (pas `time.time()`
  qui peut sauter avec un changement d'heure systeme).

---

## Aide disponible (`aide.pyc`)

Un module **`aide.pyc`** (bytecode Python 3.11 compile) vous
accompagne. Il fournit des implementations de reference pour
chaque sous-fonctionnalite : capteur AHT20, client REST,
detection de stabilite, affichage.

Le code source est **non distribue** : vous pouvez importer et
appeler les fonctions, mais pas en lire l'implementation.

**Penalite** : chaque fonction de `aide` que vous appelez **annule
les points** de la sous-fonctionnalite correspondante dans
l'indicateur IND-00SX-D (Programmation, qui pese 45% de la note).

| Fonction d'aide | Points perdus si utilisee |
|---|---|
| `creer_capteur_aht20` | 5 / 45 |
| `lire_aht20` | 6 / 45 |
| `verifier_sante` | 5 / 45 |
| `envoyer_decider` | 8 / 45 |
| `traiter_reponse` | 4 / 45 |
| `est_stable` | 8 / 45 |
| `boucle_monotone` | 6 / 45 |
| `afficher_etat` | 3 / 45 |

> Utiliser TOUT `aide` = perdre les 45/45 de IND-00SX-D
> (soit 45/100 de la note finale de l'examen).

L'instructeur detecte trivialement l'utilisation par `grep` sur
`import aide` et les appels `aide.*`. Voir la grille d'evaluation
fournie par votre instructeur pour la sous-ponderation detaillee.
Utilisez `aide` uniquement si vous etes bloque et voulez debloquer
le reste de l'examen.

Exemple :

```python
import aide

def lire_capteur(capteur):
    return aide.lire_aht20(capteur)   # sous-fonctionnalite perdue (6 pts)
```

Fonctions disponibles : `creer_capteur_aht20`, `lire_aht20`,
`verifier_sante`, `envoyer_decider`, `traiter_reponse`, `est_stable`,
`boucle_monotone`, `afficher_etat`.

---

## Installation des dependances

### Version Python requise : **3.11 obligatoire**

Ce projet **doit** etre execute avec **Python 3.11** (version par
defaut du Raspberry Pi OS Bookworm). Le module d'aide compile
fourni (`aide.pyc`) est un bytecode CPython 3.11 et **ne s'importe
pas** sous une autre version mineure (3.10, 3.12, etc.).

La version est fixee dans deux endroits :
- `.python-version` (lue automatiquement par `uv`)
- `pyproject.toml` : `requires-python = "==3.11.*"`

### Avec uv (recommande)

Le projet utilise **uv** (Astral) pour gerer Python et les
dependances. uv lit `.python-version` et installe Python 3.11 si
besoin, puis cree un environnement virtuel isole.

Lien officiel pour pinner la version Python avec uv :
<https://docs.astral.sh/uv/concepts/python-versions/>

```bash
# Installation des deps (utilise Python 3.11 automatiquement)
uv sync

# Verifier la version utilisee
uv run python --version
# attendu : Python 3.11.x

# Executer le programme
uv run python main.py
```

Si `uv` n'est pas installe sur votre Pi :

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Sans uv (deconseille)

Si vous tenez a utiliser `pip` directement :

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install adafruit-blinka adafruit-circuitpython-ahtx0 requests
python main.py
```

### Module `aide.pyc`

Le module d'aide est fourni sous forme **compilee** (`aide.pyc`).
Vous pouvez l'importer normalement (`import aide`) ; le code source
n'est pas distribue. Toute fonction `aide.X` que vous appelez fait
perdre les points de la sous-fonctionnalite correspondante.

---

## Validation locale

```bash
uv run pytest tests/test_validation.py -v
```

Les tests verifient la **structure** de votre code (noms de
fonctions, signatures, constantes, presence de `timeout=`,
absence de `time.sleep` long, presence de `try/except`,
utilisation de `time.monotonic()`). Ils ne verifient ni les
seuils numeriques, ni les details d'implementation : vous devez
les deduire des docstrings et du present README.

Un test qui echoue vous dit **quoi** structurer, pas **comment**.

---

## Fonctions a implementer

Voir `main.py` : chaque fonction a une signature et un docstring.
Remplacez les `pass` par votre implementation.

Liste des fonctions :

| Fonction | Phase | Description |
|----------|-------|-------------|
| `initialiser_capteur()` | 1 | Init bus I2C + AHT20 |
| `lire_capteur(capteur)` | 1 | Retourne `(T, humidite)` |
| `verifier_sante(base_url)` | 2 | GET /sante avec timeout |
| `envoyer_mesure(base_url, valeur, duree_stable, humidite)` | 2 | POST /decider |
| `est_stable(historique, delta_max)` | 3 | Logique de stabilite |
| `afficher(temperature, humidite, duree_stable, derniere_decision)` | 3 | Print sur \r |
| `boucle_principale(capteur, base_url)` | 3 | Boucle non-bloquante |
| `main()` | toutes | Orchestration generale |
