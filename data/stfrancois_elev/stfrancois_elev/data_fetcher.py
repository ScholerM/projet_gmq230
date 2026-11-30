import csv
import os
import urllib.request
from urllib.error import HTTPError, URLError

# 1. Liste de vos stations
STATIONS = [
    "030208",
    "030206",
    "030234"
]

DOSSIER_SCRIPT = os.path.dirname(os.path.abspath(__file__))


def lire_fichier_en_ligne(url):
    """Télécharge le fichier et retourne un dictionnaire : {date: [valeur, remarque]}."""
    try:
        with urllib.request.urlopen(url, timeout=20) as reponse:
            donnees_brutes = reponse.read()
            try:
                texte = donnees_brutes.decode("utf-8")
            except UnicodeDecodeError:
                texte = donnees_brutes.decode("latin-1")
    except (HTTPError, URLError):
        return {}

    resultats = {}
    debut_tableau = False

    for ligne in texte.splitlines():
        ligne = ligne.strip()
        if ligne == "":
            continue

        # On attend de croiser la ligne "Station Date..." avant de lire les chiffres
        if ligne.startswith("Station") and "Date" in ligne:
            debut_tableau = True
            continue

        if debut_tableau:
            morceaux = ligne.split()
            date = morceaux [1]
            valeur = morceaux [2] if len(morceaux) >= 3 else ""
            remarque = morceaux [3] if len(morceaux) >= 4 else ""

            resultats[date] = [valeur, remarque]

    return resultats


def traiter_station(station):
    print(f"Mise à jour de la station {station}...")

    # Télécharge les débits et les niveaux (attention : _N.txt en majuscule)
    url_q = f"https://www.cehq.gouv.qc.ca/depot/historique_donnees/fichier/{station}_Q.txt"
    url_n = f"https://www.cehq.gouv.qc.ca/depot/historique_donnees/fichier/{station}_N.txt"

    debits = lire_fichier_en_ligne(url_q)
    niveaux = lire_fichier_en_ligne(url_n)

    if len(debits) == 0 and len(niveaux) == 0:
        print(f"  Aucune donnée trouvée pour {station}.")
        return

    # Crée le dossier de la station
    dossier_station = os.path.join(DOSSIER_SCRIPT, station)
    os.makedirs(dossier_station, exist_ok=True)

    avec_niveau = len(niveaux) > 0

    # Définition des en-têtes
    if avec_niveau:
        entetes = ["Station", "Date", "Débit (m³/s)", "Remarque_Q", "Niveau (m)", "Remarque_N"]
    else:
        entetes = ["Station", "Date", "Débit (m³/s)", "Remarque_Q"]

    # --- ÉCRITURE DU CSV HISTORIQUE ---
    chemin_csv_historique = os.path.join(dossier_station, f"{station}_historique.csv")
    derniere_ligne_valide = None

    with open(chemin_csv_historique, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(entetes)

        # Remplissage ligne par ligne et repérage de la dernière mesure valide
        for date in debits:
            val_q, rem_q = debits[date]
            if avec_niveau:
                val_n, rem_n = niveaux.get(date, ["", ""])
                ligne_actuelle = [station, date, val_q, rem_q, val_n, rem_n]
                if val_q != "" or val_n != "":
                    derniere_ligne_valide = ligne_actuelle
            else:
                ligne_actuelle = [station, date, val_q, rem_q]
                if val_q != "":
                    derniere_ligne_valide = ligne_actuelle

            writer.writerow(ligne_actuelle)

    # --- ÉCRITURE DU CSV DERNIÈRE MESURE ---
    chemin_csv_dernier = os.path.join(dossier_station, f"{station}_derniere_mesure.csv")

    if derniere_ligne_valide is not None:
        with open(chemin_csv_dernier, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(entetes)
            writer.writerow(derniere_ligne_valide)

    print(f"  Terminé pour {station} !")


# Lancement du script
for code_station in STATIONS:
    traiter_station(code_station)
