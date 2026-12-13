"""Fonctions utiles partout : vérification de la saisie, formats, export CSV."""

import csv
import unicodedata
from datetime import datetime, timedelta


def cle_tri(texte):
    """Clé de tri et de recherche sans majuscules ni accents (« Écran » ~ « ecran »)."""
    decompose = unicodedata.normalize("NFD", (texte or "").casefold())
    return "".join(c for c in decompose if not unicodedata.combining(c))


# --------- Vérification de la saisie ---------
def lire_montant(texte, nom_champ="Le prix", obligatoire=True):
    """« 1 500 », « 1500,5 » ou « 1500.5 » -> nombre. Lève ValueError si incorrect."""
    texte = "".join((texte or "").split()).replace(",", ".")  # enlève tous les espaces
    if not texte:
        if obligatoire:
            raise ValueError(f"{nom_champ} est obligatoire.")
        return 0.0
    try:
        valeur = float(texte)
    except ValueError:
        raise ValueError(f"{nom_champ} doit être un nombre, par exemple 1500.") from None
    if valeur < 0:
        raise ValueError(f"{nom_champ} ne peut pas être négatif.")
    return valeur


def lire_entier(texte, nom_champ="La quantité", minimum=0, defaut=0):
    texte = "".join((texte or "").split())
    if not texte:
        return defaut
    try:
        valeur = int(texte)
    except ValueError:
        raise ValueError(f"{nom_champ} doit être un nombre entier, par exemple 10.") from None
    if valeur < minimum:
        if minimum == 0:
            raise ValueError(f"{nom_champ} ne peut pas être négative.")
        raise ValueError(f"{nom_champ} doit être d'au moins {minimum}.")
    return valeur


def valider(nom, prix, quantite, prix_achat=""):
    """Vérifie la fiche d'un produit et renvoie (nom, prix, quantite, prix_achat)."""
    nom = (nom or "").strip()
    if not nom:
        raise ValueError("Le nom du produit est obligatoire.")
    prix = lire_montant(prix, "Le prix de vente")
    quantite = lire_entier(quantite, "La quantité")
    prix_achat = lire_montant(prix_achat, "Le prix d'achat", obligatoire=False)
    return nom, prix, quantite, prix_achat


# --------- Formats d'affichage ---------
def formater_prix(prix):
    """1500.0 -> « 1 500 », 1500.5 -> « 1 500,50 »."""
    prix = prix or 0
    if prix == int(prix):
        texte = f"{int(prix):,}"
    else:
        texte = f"{prix:,.2f}".replace(".", "#")
    return texte.replace(",", " ").replace("#", ",")


def fcfa(prix):
    return f"{formater_prix(prix)} FCFA"


def formater_nombre(valeur):
    """Écrit un nombre sans « .0 » inutile, pour pré-remplir un champ."""
    valeur = valeur or 0
    return str(int(valeur)) if valeur == int(valeur) else str(valeur)


def formater_date(date_iso):
    """« 2026-12-13 09:05:00 » -> « 13/12/2026 09:05 »."""
    try:
        return datetime.strptime(date_iso, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return date_iso or ""


def maintenant():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def statut_stock(quantite, seuil):
    """« Rupture » à 0, « Stock bas » jusqu'au seuil compris, sinon « OK »."""
    if quantite <= 0:
        return "Rupture"
    if quantite <= seuil:
        return "Stock bas"
    return "OK"


# --------- Périodes pour l'historique et les rapports ---------
PERIODES = ["Aujourd'hui", "Cette semaine", "Ce mois", "Cette année", "Tout"]


def debut_periode(periode, aujourdhui=None):
    """Renvoie la date de début (texte « AAAA-MM-JJ 00:00:00 ») ou None pour « Tout »."""
    jour = (aujourdhui or datetime.now()).date()
    if periode == "Aujourd'hui":
        debut = jour
    elif periode == "Cette semaine":
        debut = jour - timedelta(days=jour.weekday())  # depuis lundi
    elif periode == "Ce mois":
        debut = jour.replace(day=1)
    elif periode == "Cette année":
        debut = jour.replace(month=1, day=1)
    else:
        return None
    return f"{debut:%Y-%m-%d} 00:00:00"


# --------- Export CSV ---------
def nombre_pour_excel(valeur):
    """Nombre sans séparateur de milliers, avec une virgule décimale."""
    valeur = valeur or 0
    if valeur == int(valeur):
        return str(int(valeur))
    return f"{valeur:.2f}".replace(".", ",")


def ecrire_csv(chemin, entetes, lignes):
    """CSV lisible par Excel en français : séparateur « ; » et UTF-8 avec BOM."""
    with open(chemin, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.writer(fichier, delimiter=";")
        ecrivain.writerow(entetes)
        ecrivain.writerows(lignes)
    return len(lignes)


def exporter_csv(chemin, produits, seuil):
    """Exporte une liste de produits."""
    return ecrire_csv(
        chemin,
        ["Nom", "Prix de vente (FCFA)", "Prix d'achat (FCFA)", "Quantité",
         "Valeur du stock (FCFA)", "Statut"],
        [[p["nom"], nombre_pour_excel(p["prix"]), nombre_pour_excel(p["prix_achat"]),
          p["quantite"], nombre_pour_excel(p["prix"] * p["quantite"]),
          statut_stock(p["quantite"], seuil)] for p in produits],
    )


def exporter_ventes_csv(chemin, ventes):
    """Exporte une liste de ventes (lignes de BaseProduits.lister_ventes)."""
    return ecrire_csv(
        chemin,
        ["N°", "Date", "Client", "Paiement", "Total (FCFA)", "Payé (FCFA)",
         "Reste à crédit (FCFA)", "Bénéfice (FCFA)"],
        [[v["id"], formater_date(v["date"]), v["client"] or "Client de passage",
          v["mode_paiement"], nombre_pour_excel(v["total"]),
          nombre_pour_excel(v["montant_paye"]),
          nombre_pour_excel(v["total"] - v["montant_paye"]),
          nombre_pour_excel(v["benefice"])] for v in ventes],
    )
