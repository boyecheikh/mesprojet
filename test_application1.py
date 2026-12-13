"""Tests de la partie données de l'application (sans ouvrir de fenêtre).

Lancer avec :  python -m unittest test_application1.py
"""

import csv
import os
import sqlite3
import tempfile
import unittest
from datetime import datetime

from gestion.base import SEUIL_PAR_DEFAUT, BaseProduits
from gestion.outils import (debut_periode, exporter_csv, exporter_ventes_csv, formater_prix,
                            lire_montant, statut_stock, valider)
from gestion.recu import enregistrer_recu, html_recu


class TestProduits(unittest.TestCase):
    def setUp(self):
        self.base = BaseProduits(":memory:")

    def tearDown(self):
        self.base.fermer()

    def test_ajouter_et_lister(self):
        self.base.ajouter("Riz", 15000, 10)
        self.base.ajouter("Huile", 1200, 4)
        self.assertEqual([p["nom"] for p in self.base.lister()], ["Huile", "Riz"])
        self.assertEqual(self.base.compter(), 2)

    def test_modifier(self):
        id_riz = self.base.ajouter("Riz", 15000, 10, 12000)
        self.base.modifier(id_riz, "Riz parfumé", 17500, 8)
        produit = self.base.obtenir(id_riz)
        self.assertEqual((produit["nom"], produit["prix"], produit["quantite"]),
                         ("Riz parfumé", 17500, 8))
        self.assertEqual(produit["prix_achat"], 12000)  # inchangé si non donné

    def test_supprimer(self):
        id_riz = self.base.ajouter("Riz", 15000, 10)
        self.base.supprimer(id_riz)
        self.assertIsNone(self.base.obtenir(id_riz))

    def test_nom_en_double_refuse(self):
        self.base.ajouter("Riz", 15000, 10)
        with self.assertRaises(sqlite3.IntegrityError):
            self.base.ajouter("riz", 9000, 1)

    def test_recherche_sans_accents(self):
        self.base.ajouter("Écran", 90000, 3)
        self.base.ajouter("Huile", 1200, 4)
        self.assertEqual([p["nom"] for p in self.base.lister("ecr")], ["Écran"])
        self.assertEqual([p["nom"] for p in self.base.lister()], ["Écran", "Huile"])

    def test_stock_bas_et_seuil(self):
        self.base.ajouter("Riz", 15000, 10)
        self.base.ajouter("Huile", 1200, 4)
        self.base.ajouter("Sucre", 800, 0)
        self.assertEqual(self.base.lire_seuil(), SEUIL_PAR_DEFAUT)
        self.assertEqual(sorted(p["nom"] for p in self.base.produits_stock_bas()),
                         ["Huile", "Sucre"])
        self.base.ecrire_seuil(10)
        self.assertEqual(len(self.base.lister(stock_bas_seulement=True)), 3)

    def test_valeur_stock(self):
        self.base.ajouter("Riz", 15000, 2)
        self.base.ajouter("Huile", 1200, 5)
        self.assertEqual(self.base.valeur_stock(), 36000)

    def test_ancienne_base_reprise(self):
        """Une base faite par la première version (sans prix d'achat) s'ouvre sans perte."""
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "produits.db")
            conn = sqlite3.connect(chemin)
            conn.execute("CREATE TABLE produits (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                         "nom TEXT NOT NULL UNIQUE COLLATE NOCASE, prix REAL NOT NULL, "
                         "quantite INTEGER NOT NULL DEFAULT 0)")
            conn.execute("INSERT INTO produits (nom, prix, quantite) VALUES ('Riz', 15000, 7)")
            conn.commit()
            conn.close()
            base = BaseProduits(chemin)
            try:
                riz = base.lister()[0]
                self.assertEqual((riz["nom"], riz["quantite"], riz["prix_achat"]), ("Riz", 7, 0))
                base.enregistrer_vente([(riz["id"], 2)])
                self.assertEqual(base.obtenir(riz["id"])["quantite"], 5)
            finally:
                base.fermer()


class TestVentes(unittest.TestCase):
    def setUp(self):
        self.base = BaseProduits(":memory:")
        self.riz = self.base.ajouter("Riz", 15000, 10, 12000)
        self.huile = self.base.ajouter("Huile", 1200, 4, 1000)

    def tearDown(self):
        self.base.fermer()

    def test_vente_baisse_le_stock(self):
        id_vente = self.base.enregistrer_vente([(self.riz, 2), (self.huile, 3)])
        self.assertEqual(self.base.obtenir(self.riz)["quantite"], 8)
        self.assertEqual(self.base.obtenir(self.huile)["quantite"], 1)
        vente = self.base.obtenir_vente(id_vente)
        self.assertEqual(vente["total"], 33600)
        self.assertEqual(vente["montant_paye"], 33600)
        self.assertEqual(vente["benefice"], 2 * 3000 + 3 * 200)
        self.assertEqual(len(self.base.lignes_vente(id_vente)), 2)

    def test_stock_insuffisant(self):
        with self.assertRaises(ValueError):
            self.base.enregistrer_vente([(self.huile, 5)])
        self.assertEqual(self.base.obtenir(self.huile)["quantite"], 4)
        self.assertEqual(self.base.lister_ventes(), [])

    def test_meme_produit_deux_fois_dans_le_panier(self):
        with self.assertRaises(ValueError):
            self.base.enregistrer_vente([(self.huile, 3), (self.huile, 2)])

    def test_panier_vide_refuse(self):
        with self.assertRaises(ValueError):
            self.base.enregistrer_vente([])

    def test_remise(self):
        id_vente = self.base.enregistrer_vente([(self.riz, 1)], remise=1000)
        vente = self.base.obtenir_vente(id_vente)
        self.assertEqual(vente["total"], 14000)
        self.assertEqual(vente["benefice"], 2000)
        with self.assertRaises(ValueError):
            self.base.enregistrer_vente([(self.riz, 1)], remise=20000)

    def test_credit_demande_un_client(self):
        with self.assertRaises(ValueError):
            self.base.enregistrer_vente([(self.riz, 1)], montant_paye=5000)

    def test_credit_et_remboursement(self):
        awa = self.base.ajouter_client("Awa Diop", "77 000 00 00")
        self.base.enregistrer_vente([(self.riz, 2)], client_id=awa, montant_paye=20000)
        self.assertEqual(self.base.dette_client(awa), 10000)
        self.assertEqual(self.base.total_credits(), 10000)
        with self.assertRaises(ValueError):
            self.base.enregistrer_remboursement(awa, 15000)  # plus que la dette
        self.base.enregistrer_remboursement(awa, 4000)
        self.assertEqual(self.base.dette_client(awa), 6000)
        self.assertEqual([c["nom"] for c in self.base.lister_clients(avec_dette_seulement=True)],
                         ["Awa Diop"])
        self.assertEqual(len(self.base.historique_client(awa)), 2)
        with self.assertRaises(ValueError):
            self.base.supprimer_client(awa)  # a des ventes

    def test_monnaie_rendue_non_comptee(self):
        id_vente = self.base.enregistrer_vente([(self.huile, 1)], montant_paye=2000)
        self.assertEqual(self.base.obtenir_vente(id_vente)["montant_paye"], 1200)

    def test_client_en_double_refuse(self):
        self.base.ajouter_client("Awa Diop")
        with self.assertRaises(ValueError):
            self.base.ajouter_client("awa diop")

    def test_annuler_vente_remet_le_stock(self):
        id_vente = self.base.enregistrer_vente([(self.riz, 3)])
        self.base.annuler_vente(id_vente)
        self.assertEqual(self.base.obtenir(self.riz)["quantite"], 10)
        self.assertIsNone(self.base.obtenir_vente(id_vente))

    def test_produit_supprime_garde_l_historique(self):
        id_vente = self.base.enregistrer_vente([(self.huile, 1)])
        self.base.supprimer(self.huile)
        lignes = self.base.lignes_vente(id_vente)
        self.assertEqual(lignes[0]["nom_produit"], "Huile")
        self.assertIsNone(lignes[0]["produit_id"])

    def test_resume_et_meilleurs_produits(self):
        self.base.enregistrer_vente([(self.riz, 1), (self.huile, 3)])
        self.base.enregistrer_vente([(self.huile, 1)])
        resume = self.base.resume(debut_periode("Aujourd'hui"))
        self.assertEqual(resume["nb_ventes"], 2)
        self.assertEqual(resume["chiffre_affaires"], 15000 + 4800)
        self.assertEqual(resume["benefice"], 3000 + 800)
        self.assertEqual(resume["articles"], 5)
        meilleurs = self.base.meilleurs_produits()
        self.assertEqual((meilleurs[0]["nom"], meilleurs[0]["quantite"]), ("Huile", 4))
        self.assertEqual(len(self.base.ventes_par_jour()), 1)

    def test_vente_ancienne_hors_periode(self):
        self.base.enregistrer_vente([(self.riz, 1)])
        self.base.conn.execute("UPDATE ventes SET date = '2020-01-15 10:00:00'")
        self.assertEqual(self.base.resume(debut_periode("Ce mois"))["nb_ventes"], 0)
        self.assertEqual(self.base.resume(None)["nb_ventes"], 1)


class TestEntreesEtSauvegarde(unittest.TestCase):
    def setUp(self):
        self.base = BaseProduits(":memory:")

    def tearDown(self):
        self.base.fermer()

    def test_entree_et_prix_moyen(self):
        riz = self.base.ajouter("Riz", 15000, 10, 12000)
        self.base.enregistrer_entree(riz, 10, 13000, "Grossiste Sandaga")
        produit = self.base.obtenir(riz)
        self.assertEqual(produit["quantite"], 20)
        self.assertEqual(produit["prix_achat"], 12500)
        self.assertEqual(self.base.fournisseurs_connus(), ["Grossiste Sandaga"])
        self.assertEqual(len(self.base.lister_entrees()), 1)
        with self.assertRaises(ValueError):
            self.base.enregistrer_entree(riz, 0, 13000)

    def test_sauvegarde(self):
        self.base.ajouter("Riz", 15000, 10)
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "copie.db")
            self.base.sauvegarder(chemin)
            copie = BaseProduits(chemin)
            try:
                self.assertEqual([p["nom"] for p in copie.lister()], ["Riz"])
            finally:
                copie.fermer()

    def test_infos_boutique(self):
        self.assertEqual(self.base.infos_boutique()["nom"], "Ma boutique")
        self.base.ecrire_infos_boutique("Boutique Mbaye", "Dakar", "77 123 45 67", "Merci !")
        self.assertEqual(self.base.infos_boutique()["nom"], "Boutique Mbaye")
        with self.assertRaises(ValueError):
            self.base.ecrire_infos_boutique("  ", "", "", "")


class TestRecuEtExports(unittest.TestCase):
    def setUp(self):
        self.base = BaseProduits(":memory:")
        riz = self.base.ajouter("Riz <parfumé>", 15000, 10, 12000)
        awa = self.base.ajouter_client("Awa Diop")
        self.id_vente = self.base.enregistrer_vente([(riz, 2)], client_id=awa,
                                                    montant_paye=20000, mode_paiement="Wave")

    def tearDown(self):
        self.base.fermer()

    def test_recu(self):
        vente = self.base.obtenir_vente(self.id_vente)
        lignes = self.base.lignes_vente(self.id_vente)
        html = html_recu(vente, lignes, self.base.infos_boutique())
        self.assertIn("Riz &lt;parfumé&gt;", html)  # texte protégé
        self.assertIn("30 000", html)
        self.assertIn("Awa Diop", html)
        self.assertIn("Wave", html)
        self.assertIn("10 000", html)  # reste à crédit
        with tempfile.TemporaryDirectory() as dossier:
            chemin = enregistrer_recu(vente, lignes, self.base.infos_boutique(), dossier)
            self.assertTrue(chemin.endswith("recu_00001.html"))
            self.assertTrue(os.path.exists(chemin))

    def test_export_ventes(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "ventes.csv")
            self.assertEqual(exporter_ventes_csv(chemin, self.base.lister_ventes()), 1)
            with open(chemin, encoding="utf-8-sig", newline="") as fichier:
                lignes = list(csv.reader(fichier, delimiter=";"))
        self.assertEqual(lignes[1][2:7], ["Awa Diop", "Wave", "30000", "20000", "10000"])

    def test_export_produits(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "produits.csv")
            exporter_csv(chemin, self.base.lister(), 5)
            with open(chemin, encoding="utf-8-sig", newline="") as fichier:
                lignes = list(csv.reader(fichier, delimiter=";"))
        self.assertEqual(lignes[0][0], "Nom")
        self.assertEqual(lignes[1], ["Riz <parfumé>", "15000", "12000", "8", "120000", "OK"])


class TestOutils(unittest.TestCase):
    def test_valider(self):
        self.assertEqual(valider(" Riz ", "1 500", "3", ""), ("Riz", 1500.0, 3, 0.0))
        self.assertEqual(valider("Riz", "1500,5", "", "1200"), ("Riz", 1500.5, 0, 1200.0))
        for nom, prix, quantite in [("", "1500", "1"), ("Riz", "abc", "1"),
                                    ("Riz", "-5", "1"), ("Riz", "1500", "2.5")]:
            with self.assertRaises(ValueError):
                valider(nom, prix, quantite)

    def test_lire_montant(self):
        self.assertEqual(lire_montant("2 500"), 2500)
        with self.assertRaises(ValueError):
            lire_montant("")

    def test_formater_prix(self):
        self.assertEqual(formater_prix(1500), "1 500")
        self.assertEqual(formater_prix(1500.5), "1 500,50")

    def test_statut_stock(self):
        self.assertEqual(statut_stock(0, 5), "Rupture")
        self.assertEqual(statut_stock(5, 5), "Stock bas")
        self.assertEqual(statut_stock(6, 5), "OK")

    def test_periodes(self):
        mercredi = datetime(2026, 12, 16, 15, 30)
        self.assertEqual(debut_periode("Aujourd'hui", mercredi), "2026-12-16 00:00:00")
        self.assertEqual(debut_periode("Cette semaine", mercredi), "2026-12-14 00:00:00")
        self.assertEqual(debut_periode("Ce mois", mercredi), "2026-12-01 00:00:00")
        self.assertIsNone(debut_periode("Tout", mercredi))


if __name__ == "__main__":
    unittest.main()
