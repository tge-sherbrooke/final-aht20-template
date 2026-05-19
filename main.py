"""
Examen FINAL-AHT20 - Capteur AHT20 + decision REST
Cours 243-413-SH

Architecture generale
---------------------
Le programme lit cycliquement la temperature et l'humidite du
capteur AHT20 (I2C, via la pile Blinka/CircuitPython). La boucle
principale est **non-bloquante** : elle utilise `time.monotonic()`
pour cadencer les lectures sans utiliser de `time.sleep(...)` long.

Quand la temperature reste stable pendant une fenetre suffisante
(amplitude max-min <= DELTA_STABILITE pendant DUREE_STABLE_REQUISE
secondes), le programme envoie une requete `POST /decider` au
serveur de decision (fourni par l'instructeur). Le serveur applique
des seuils et retourne une categorie (`chaud`, `normal`, `froid`)
que l'on affiche en console.

Interaction physique
--------------------
Pour declencher le cycle : posez votre doigt sur le AHT20. La
temperature monte vers la temperature corporelle. Apres
stabilisation (~3 secondes dans une fenetre de 0.3 C), un POST
est envoye et la decision `chaud` doit revenir. Retirez votre doigt
pour observer la redescente puis une nouvelle decision.

Contrat REST (resume)
---------------------
* GET  `<BASE_URL>/sante`    -> `{"ok": true, ...}` (sanity check)
* POST `<BASE_URL>/decider`  -> payload :
    `{"valeur": float, "duree_stable": float, "humidite": float,
      "student_id": str}`
  reponse :
    `{"decision": "chaud"|"normal"|"froid", ...}`

Voir `README.md` pour les exemples complets.

Contraintes importantes
-----------------------
* **Aucun `time.sleep` superieur a 50 ms** dans `boucle_principale`.
  Un `time.sleep(0.01)` pour liberer le CPU est tolere.
* **Timeout obligatoire** sur chaque appel `requests` (typ. 2.0 s).
* **Gestion des erreurs reseau** : un POST qui echoue ne doit pas
  faire planter la boucle. On log et on poursuit.
* **Anti-rebond** : pas plus d'un POST tous les
  `PERIODE_MIN_ENTRE_POSTS` secondes.

Aide disponible (`aide.pyc`)
----------------------------
Un module `aide` (compile en bytecode Python 3.11, `aide.pyc`)
accompagne le squelette. Il fournit des implementations de
reference pour chaque sous-fonctionnalite. Le code source n'est
pas distribue. Importer une fonction de `aide` retire les points
associes a cette fonctionnalite (voir la grille d'evaluation
fournie par votre instructeur).

Version Python requise : 3.11 EXACTEMENT (le .pyc ne se charge
pas sous une autre version mineure).
"""

import time

import board
import adafruit_ahtx0
import requests


# =============================================================================
# CONFIGURATION (a ajuster selon les valeurs fournies le jour J)
# =============================================================================

BASE_URL = "http://10.240.7.107:8000"    # IP et port du serveur de decision
STUDENT_ID = "1234567"                    # Votre numero d'etudiant (7 chiffres)
TIMEOUT_HTTP = 2.0                        # secondes

# Parametres de la boucle non-bloquante
PERIODE_LECTURE = 0.5            # secondes entre deux lectures du capteur
DUREE_STABLE_REQUISE = 3.0       # secondes de stabilite avant POST
DELTA_STABILITE = 0.3            # amplitude T max-min toleree (Celsius)
PERIODE_MIN_ENTRE_POSTS = 5.0    # intervalle minimum entre 2 POST
TAILLE_HISTORIQUE = 16           # nombre max de lectures conservees


# =============================================================================
# PHASE 1 : Acquisition I2C (25 pts)
# =============================================================================
# Le capteur AHT20 communique en I2C. La bibliotheque
# `adafruit-circuitpython-ahtx0` gere la trame ; il suffit
# d'instancier `AHTx0(i2c)` puis de lire `.temperature` et
# `.relative_humidity`.


def initialiser_capteur():
    """Initialise le bus I2C et le capteur AHT20.

    Returns:
        adafruit_ahtx0.AHTx0: instance du capteur prete a l'emploi.
    """
    pass


def lire_capteur(capteur):
    """Lit une mesure (temperature, humidite) du capteur AHT20.

    Args:
        capteur: instance `adafruit_ahtx0.AHTx0` initialisee.

    Returns:
        tuple[float, float]: (temperature en C, humidite en %).
    """
    pass


# =============================================================================
# PHASE 2 : Client REST (35 pts)
# =============================================================================
# Le client doit :
#   * verifier la disponibilite du serveur au demarrage (GET /sante),
#   * envoyer une mesure stable via POST /decider avec un payload JSON,
#   * extraire la decision (`chaud`/`normal`/`froid`) de la reponse JSON,
#   * gerer les erreurs reseau (timeout, ConnectionError) et HTTP (>=400).
#
# Tous les appels `requests` doivent avoir un `timeout=...` explicite.


def verifier_sante(base_url):
    """Verifie la disponibilite du serveur via `GET /sante`.

    Args:
        base_url (str): URL racine du serveur (ex: "http://10.240.7.107:8000").

    Returns:
        bool: True si le serveur repond avec `{"ok": true}`, False sinon.
    """
    pass


def envoyer_mesure(base_url, valeur, duree_stable, humidite):
    """Envoie une mesure au serveur et retourne la decision.

    Construit le payload JSON :
        {"valeur": float, "duree_stable": float, "humidite": float,
         "student_id": STUDENT_ID}
    Envoie en POST sur `<base_url>/decider` avec `timeout=TIMEOUT_HTTP`.
    Verifie le code HTTP, parse la reponse JSON et retourne la
    valeur du champ `decision`.

    Args:
        base_url (str): URL racine du serveur.
        valeur (float): temperature stable mesuree (Celsius).
        duree_stable (float): duree de stabilite effective (secondes).
        humidite (float): humidite courante (%).

    Returns:
        str | None: la decision ("chaud"/"normal"/"froid"), ou None
        en cas d'erreur reseau ou HTTP.
    """
    pass


# =============================================================================
# PHASE 3 : Minuteur + detection de stabilite (40 pts)
# =============================================================================
# La boucle principale doit etre non-bloquante : on utilise
# `time.monotonic()` pour planifier les actions, et on evite les
# `time.sleep` longs. Un petit `time.sleep(0.01)` pour ne pas
# surcharger le CPU est tolere.


def est_stable(historique, delta_max):
    """Retourne True si l'historique est dans une fenetre stable.

    Une fenetre est consideree stable si `max(temps) - min(temps)`
    sur les valeurs de l'historique est inferieur ou egal a
    `delta_max`.

    Args:
        historique: liste/sequence de valeurs (temperatures) recentes.
        delta_max (float): amplitude maximale toleree.

    Returns:
        bool: True si stable, False sinon. Pour un historique vide
        ou de taille < 2, retourner False.
    """
    pass


def afficher(temperature, humidite, duree_stable, derniere_decision):
    """Affiche sur stdout l'etat courant.

    Format suggere (une seule ligne, reecrite a chaque iteration) :

        T= 24.8 C | H= 48.5 % | stable= 1.5 s | decision= chaud

    Utilisez `print(..., end="\\r", flush=True)` pour rafraichir
    sans empiler les lignes.
    """
    pass


def boucle_principale(capteur, base_url):
    """Boucle principale non-bloquante.

    Logique :
      1. Maintenir un historique glissant (timestamp monotone +
         valeur de temperature) de taille max `TAILLE_HISTORIQUE`.
      2. Toutes les `PERIODE_LECTURE` secondes (cadence via
         `time.monotonic()`), lire le capteur et ajouter a
         l'historique. Mettre a jour la derniere humidite lue.
      3. Calculer la duree couverte par l'historique. Si elle est
         >= `DUREE_STABLE_REQUISE` et que `est_stable(...)` est vrai
         et qu'aucun POST n'a ete envoye depuis
         `PERIODE_MIN_ENTRE_POSTS` secondes :
            * appeler `envoyer_mesure(...)` ;
            * memoriser la decision et le timestamp du POST.
      4. Appeler `afficher(...)` a chaque iteration.
      5. Sortir proprement sur `KeyboardInterrupt`.

    Aucun `time.sleep(...)` superieur a 50 ms n'est autorise.
    """
    pass


# =============================================================================
# POINT D'ENTREE
# =============================================================================


def main():
    """Initialise les ressources, verifie le serveur, lance la boucle.

    Etapes :
      1. `verifier_sante(BASE_URL)` ; afficher un avertissement si KO
         mais poursuivre quand meme.
      2. `initialiser_capteur()` ; afficher une erreur claire et
         sortir si l'init echoue.
      3. `boucle_principale(capteur, BASE_URL)`.
      4. Sur KeyboardInterrupt, afficher un message d'arret propre.
    """
    pass


if __name__ == "__main__":
    main()
