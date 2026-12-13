"""Tests de la partie données de l'application (sans ouvrir de fenêtre).

Lancer avec :  python -m unittest test_application1.py
"""

import csv
import os
import sqlite3
import tempfile
import unittest

from application1 import (BaseProduits, SEUIL_PAR_DEFAUT, exporter_csv, formater_prix,
                          statut_stock, valider)


class TestBaseProduits(unittest.TestCase):
    def setUp(self):
        self.base = BaseProduits(":memory:")

    def tearDown(self):
        self.base.fermer()

    def test_ajouter_et_lister(self):
        self.base.ajouter("Riz", 15000, 10)
        self.base.ajouter("Huile", 1200, 4)
        noms = [p["nom"] for p in self.base.lister()]
        self.assertEqual(noms, ["Huile", "Riz"])  # trié par nom
        self.assertEqual(self.base.compter(), 2)

    def test_modifier(self):
        id_riz = self.base.ajouter("Riz", 15000, 10)
        self.base.modifier(id_riz, "Riz parfumé", 17500, 8)
        produit = self.base.obtenir(id_riz)
        self.assertEqual(produit["nom"], "Riz parfumé")
        self.assertEqual(produit["prix"], 17500)
        self.assertEqual(produit["quantite"], 8)

    def test_supprimer(self):
        id_riz = self.base.ajouter("Riz", 15000, 10)
        self.base.supprimer(id_riz)
        self.assertEqual(self.base.compter(), 0)

    def test_recherche_partielle_sans_majuscules(self):
        self.base.ajouter("Sucre en poudre", 800, 3)
        self.base.ajouter("Lait", 500, 7)
        noms = [p["nom"] for p in self.base.lister("SUCRE")]
        self.assertEqual(noms, ["Sucre en poudre"])
        self.base.ajouter("Écran", 90000, 2)
        self.assertEqual([p["nom"] for p in self.base.lister("écr")], ["Écran"])

    def test_nom_en_double_refuse(self):
        self.base.ajouter("Riz", 15000, 10)
        with self.assertRaises(sqlite3.IntegrityError):
            self.base.ajouter("riz", 100, 1)


    def test_seuil_par_defaut_puis_modifie(self):
        self.assertEqual(self.base.lire_seuil(), SEUIL_PAR_DEFAUT)
        self.base.ecrire_seuil(10)
        self.base.ecrire_seuil(3)
        self.assertEqual(self.base.lire_seuil(), 3)
        with self.assertRaises(ValueError):
            self.base.ecrire_seuil(-1)

    def test_stock_bas_et_valeur(self):
        self.base.ajouter("Riz", 15000, 10)
        self.base.ajouter("Huile", 1200, 3)
        self.base.ajouter("Sucre", 800, 0)
        self.base.ecrire_seuil(5)
        self.assertEqual([p["nom"] for p in self.base.produits_stock_bas()], ["Huile", "Sucre"])
        self.assertEqual([p["nom"] for p in self.base.lister("hu", stock_bas_seulement=True)],
                         ["Huile"])
        self.assertEqual(self.base.valeur_stock(), 15000 * 10 + 1200 * 3)


class TestAlertesEtExport(unittest.TestCase):
    def test_statut_stock(self):
        self.assertEqual(statut_stock(0, 5), "Rupture")
        self.assertEqual(statut_stock(5, 5), "Stock bas")
        self.assertEqual(statut_stock(6, 5), "OK")

    def test_exporter_csv(self):
        base = BaseProduits(":memory:")
        base.ajouter("Huile", 1200.5, 3)
        base.ajouter("Écran", 90000, 10)
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "export.csv")
            self.assertEqual(exporter_csv(chemin, base.lister(), 5), 2)
            with open(chemin, encoding="utf-8-sig", newline="") as f:
                lignes = list(csv.reader(f, delimiter=";"))
        base.fermer()
        self.assertEqual(lignes[0], ["Nom", "Prix (FCFA)", "Quantité",
                                     "Valeur du stock (FCFA)", "Statut"])
        self.assertEqual(lignes[1], ["Écran", "90000", "10", "900000", "OK"])
        self.assertEqual(lignes[2], ["Huile", "1200,50", "3", "3601,50", "Stock bas"])


class TestValidation(unittest.TestCase):
    def test_valeurs_correctes(self):
        self.assertEqual(valider(" Riz ", "1 500,5", "12"), ("Riz", 1500.5, 12))

    def test_quantite_vide_vaut_zero(self):
        self.assertEqual(valider("Riz", "1500", ""), ("Riz", 1500.0, 0))

    def test_valeurs_incorrectes(self):
        for nom, prix, quantite in [("", "10", "1"), ("Riz", "", "1"),
                                    ("Riz", "abc", "1"), ("Riz", "-5", "1"),
                                    ("Riz", "10", "2.5"), ("Riz", "10", "-1")]:
            with self.assertRaises(ValueError):
                valider(nom, prix, quantite)

    def test_formater_prix(self):
        self.assertEqual(formater_prix(1500.0), "1 500")
        self.assertEqual(formater_prix(1500.5), "1 500,50")


if __name__ == "__main__":
    unittest.main()
