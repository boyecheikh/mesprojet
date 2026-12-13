"""Base de données SQLite du commerce.

Tout est enregistré dans le fichier « produits.db », à côté de application1.py.
Une base créée par une version précédente de l'application est mise à jour
automatiquement à l'ouverture, sans perte de données.
"""

import os
import sqlite3

from .outils import cle_tri, maintenant

DOSSIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHEMIN_BASE = os.path.join(DOSSIER, "produits.db")
SEUIL_PAR_DEFAUT = 5  # un produit est « en stock bas » à cette quantité ou moins
MODES_PAIEMENT = ["Espèces", "Wave", "Orange Money", "Free Money", "Carte bancaire", "Autre"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS produits (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    nom        TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    prix       REAL    NOT NULL CHECK (prix >= 0),
    quantite   INTEGER NOT NULL DEFAULT 0 CHECK (quantite >= 0),
    prix_achat REAL    NOT NULL DEFAULT 0 CHECK (prix_achat >= 0)
);
CREATE TABLE IF NOT EXISTS parametres (
    cle    TEXT PRIMARY KEY,
    valeur TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS clients (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    nom       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    telephone TEXT NOT NULL DEFAULT '',
    cree_le   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ventes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    date          TEXT NOT NULL,
    client_id     INTEGER REFERENCES clients(id),
    mode_paiement TEXT NOT NULL,
    remise        REAL NOT NULL DEFAULT 0,
    total         REAL NOT NULL,
    montant_paye  REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS lignes_vente (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    vente_id            INTEGER NOT NULL REFERENCES ventes(id) ON DELETE CASCADE,
    produit_id          INTEGER REFERENCES produits(id) ON DELETE SET NULL,
    nom_produit         TEXT    NOT NULL,
    quantite            INTEGER NOT NULL CHECK (quantite > 0),
    prix_unitaire       REAL    NOT NULL,
    prix_achat_unitaire REAL    NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS remboursements (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    date      TEXT NOT NULL,
    montant   REAL NOT NULL CHECK (montant > 0),
    note      TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS entrees_stock (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    date                TEXT    NOT NULL,
    produit_id          INTEGER NOT NULL REFERENCES produits(id) ON DELETE CASCADE,
    quantite            INTEGER NOT NULL CHECK (quantite > 0),
    prix_achat_unitaire REAL    NOT NULL CHECK (prix_achat_unitaire >= 0),
    fournisseur         TEXT    NOT NULL DEFAULT '',
    note                TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_ventes_date ON ventes(date);
CREATE INDEX IF NOT EXISTS idx_lignes_vente ON lignes_vente(vente_id);
"""

# Somme due par chaque client : ventes non payées moins remboursements.
SQL_DETTE = """
    COALESCE((SELECT SUM(v.total - v.montant_paye) FROM ventes v WHERE v.client_id = c.id), 0)
  - COALESCE((SELECT SUM(r.montant) FROM remboursements r WHERE r.client_id = c.id), 0)
"""

# Bénéfice d'une vente : (prix de vente - prix d'achat) × quantité, moins la remise.
SQL_BENEFICE = """
    COALESCE((SELECT SUM((l.prix_unitaire - l.prix_achat_unitaire) * l.quantite)
              FROM lignes_vente l WHERE l.vente_id = v.id), 0) - v.remise
"""


class BaseProduits:
    """Accès à toutes les données du commerce."""

    def __init__(self, chemin=CHEMIN_BASE):
        self.conn = sqlite3.connect(chemin)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._mettre_a_jour_schema()

    def _mettre_a_jour_schema(self):
        colonnes = {r["name"] for r in self.conn.execute("PRAGMA table_info(produits)")}
        with self.conn:
            if colonnes and "prix_achat" not in colonnes:
                # Base créée par une version précédente : on ajoute la colonne.
                self.conn.execute(
                    "ALTER TABLE produits ADD COLUMN prix_achat REAL NOT NULL DEFAULT 0"
                )
            self.conn.executescript(SCHEMA)

    def fermer(self):
        self.conn.close()

    def sauvegarder(self, chemin):
        """Copie complète de la base dans un autre fichier, même pendant l'utilisation."""
        copie = sqlite3.connect(chemin)
        try:
            self.conn.backup(copie)
        finally:
            copie.close()

    # ================= PRODUITS =================
    def ajouter(self, nom, prix, quantite, prix_achat=0):
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO produits (nom, prix, quantite, prix_achat) VALUES (?, ?, ?, ?)",
                (nom, prix, quantite, prix_achat),
            )
        return cur.lastrowid

    def modifier(self, id_produit, nom, prix, quantite, prix_achat=None):
        with self.conn:
            if prix_achat is None:
                self.conn.execute(
                    "UPDATE produits SET nom = ?, prix = ?, quantite = ? WHERE id = ?",
                    (nom, prix, quantite, id_produit),
                )
            else:
                self.conn.execute(
                    "UPDATE produits SET nom = ?, prix = ?, quantite = ?, prix_achat = ? "
                    "WHERE id = ?",
                    (nom, prix, quantite, prix_achat, id_produit),
                )

    def supprimer(self, id_produit):
        """Supprime le produit. Les ventes passées gardent son nom."""
        with self.conn:
            self.conn.execute("DELETE FROM produits WHERE id = ?", (id_produit,))

    def obtenir(self, id_produit):
        return self.conn.execute(
            "SELECT * FROM produits WHERE id = ?", (id_produit,)
        ).fetchone()

    def lister(self, recherche="", stock_bas_seulement=False):
        """Produits triés par nom, filtrés par une partie du nom (sans tenir
        compte des majuscules ni des accents) et, si demandé, par stock bas."""
        produits = self.conn.execute("SELECT * FROM produits").fetchall()
        texte = cle_tri(recherche.strip())
        trouves = [p for p in produits if texte in cle_tri(p["nom"])]
        if stock_bas_seulement:
            seuil = self.lire_seuil()
            trouves = [p for p in trouves if p["quantite"] <= seuil]
        return sorted(trouves, key=lambda p: cle_tri(p["nom"]))

    def compter(self):
        return self.conn.execute("SELECT COUNT(*) FROM produits").fetchone()[0]

    def valeur_stock(self):
        """Valeur du stock au prix de vente : somme de prix × quantité."""
        return self.conn.execute(
            "SELECT COALESCE(SUM(prix * quantite), 0) FROM produits"
        ).fetchone()[0]

    def produits_stock_bas(self):
        return self.lister(stock_bas_seulement=True)

    # ================= PARAMÈTRES =================
    def lire_parametre(self, cle, defaut=""):
        ligne = self.conn.execute(
            "SELECT valeur FROM parametres WHERE cle = ?", (cle,)
        ).fetchone()
        return ligne["valeur"] if ligne else defaut

    def ecrire_parametre(self, cle, valeur):
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO parametres (cle, valeur) VALUES (?, ?)",
                (cle, str(valeur)),
            )

    def lire_seuil(self):
        return int(self.lire_parametre("seuil_stock_bas", SEUIL_PAR_DEFAUT))

    def ecrire_seuil(self, seuil):
        if seuil < 0:
            raise ValueError("Le seuil ne peut pas être négatif.")
        self.ecrire_parametre("seuil_stock_bas", int(seuil))

    def infos_boutique(self):
        return {
            "nom": self.lire_parametre("boutique_nom", "Ma boutique"),
            "adresse": self.lire_parametre("boutique_adresse", ""),
            "telephone": self.lire_parametre("boutique_telephone", ""),
            "message": self.lire_parametre("boutique_message", "Merci pour votre achat !"),
        }

    def ecrire_infos_boutique(self, nom, adresse, telephone, message):
        if not nom.strip():
            raise ValueError("Le nom de la boutique est obligatoire.")
        for cle, valeur in [("boutique_nom", nom), ("boutique_adresse", adresse),
                            ("boutique_telephone", telephone), ("boutique_message", message)]:
            self.ecrire_parametre(cle, valeur.strip())

    # ================= CLIENTS =================
    def ajouter_client(self, nom, telephone=""):
        nom = nom.strip()
        if not nom:
            raise ValueError("Le nom du client est obligatoire.")
        try:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO clients (nom, telephone, cree_le) VALUES (?, ?, ?)",
                    (nom, telephone.strip(), maintenant()),
                )
        except sqlite3.IntegrityError:
            raise ValueError(f"Un client nommé '{nom}' existe déjà.") from None
        return cur.lastrowid

    def modifier_client(self, id_client, nom, telephone=""):
        nom = nom.strip()
        if not nom:
            raise ValueError("Le nom du client est obligatoire.")
        try:
            with self.conn:
                self.conn.execute(
                    "UPDATE clients SET nom = ?, telephone = ? WHERE id = ?",
                    (nom, telephone.strip(), id_client),
                )
        except sqlite3.IntegrityError:
            raise ValueError(f"Un client nommé '{nom}' existe déjà.") from None

    def supprimer_client(self, id_client):
        """Refusé si le client a des ventes : son historique et sa dette resteraient sans nom."""
        nb = self.conn.execute(
            "SELECT COUNT(*) FROM ventes WHERE client_id = ?", (id_client,)
        ).fetchone()[0]
        if nb:
            raise ValueError("Ce client a des ventes enregistrées : il ne peut pas être supprimé.")
        with self.conn:
            self.conn.execute("DELETE FROM clients WHERE id = ?", (id_client,))

    def obtenir_client(self, id_client):
        return self.conn.execute(
            f"SELECT c.*, {SQL_DETTE} AS dette FROM clients c WHERE c.id = ?", (id_client,)
        ).fetchone()

    def lister_clients(self, recherche="", avec_dette_seulement=False):
        clients = self.conn.execute(
            f"""
            SELECT c.*,
                   COALESCE((SELECT SUM(v.total) FROM ventes v WHERE v.client_id = c.id), 0)
                       AS total_achats,
                   {SQL_DETTE} AS dette
            FROM clients c
            """
        ).fetchall()
        texte = cle_tri(recherche.strip())
        trouves = [c for c in clients
                   if texte in cle_tri(c["nom"]) or texte in c["telephone"].replace(" ", "")]
        if avec_dette_seulement:
            trouves = [c for c in trouves if c["dette"] > 0.005]
        return sorted(trouves, key=lambda c: cle_tri(c["nom"]))

    def dette_client(self, id_client):
        client = self.obtenir_client(id_client)
        return client["dette"] if client else 0

    def total_credits(self):
        """Total que les clients doivent encore au commerce."""
        return sum(max(c["dette"], 0) for c in self.lister_clients())

    def enregistrer_remboursement(self, id_client, montant, note=""):
        dette = self.dette_client(id_client)
        if montant <= 0:
            raise ValueError("Le montant doit être supérieur à 0.")
        if montant > dette + 0.005:
            raise ValueError("Le montant est plus élevé que ce que le client doit.")
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO remboursements (client_id, date, montant, note) VALUES (?, ?, ?, ?)",
                (id_client, maintenant(), montant, note.strip()),
            )
        return cur.lastrowid

    def historique_client(self, id_client):
        """Achats et remboursements du client, du plus récent au plus ancien."""
        lignes = [
            {"date": v["date"], "libelle": f"Achat n° {v['id']}", "montant": v["total"],
             "paye": v["montant_paye"]}
            for v in self.conn.execute(
                "SELECT * FROM ventes WHERE client_id = ?", (id_client,))
        ] + [
            {"date": r["date"],
             "libelle": "Remboursement" + (f" ({r['note']})" if r["note"] else ""),
             "montant": None, "paye": r["montant"]}
            for r in self.conn.execute(
                "SELECT * FROM remboursements WHERE client_id = ?", (id_client,))
        ]
        return sorted(lignes, key=lambda x: x["date"], reverse=True)

    # ================= VENTES =================
    def enregistrer_vente(self, lignes, client_id=None, montant_paye=None,
                          mode_paiement="Espèces", remise=0):
        """Enregistre une vente et baisse le stock, en une seule opération.

        lignes : liste de (id_produit, quantite). Le prix est celui de la fiche.
        montant_paye : ce que le client donne maintenant (tout par défaut).
        Si le client paie moins que le total, le reste est un crédit : il faut
        alors choisir un client. Renvoie le numéro de la vente.
        """
        if not lignes:
            raise ValueError("Le panier est vide.")
        quantites = {}
        for id_produit, quantite in lignes:
            if quantite < 1:
                raise ValueError("Chaque quantité doit être d'au moins 1.")
            quantites[id_produit] = quantites.get(id_produit, 0) + quantite

        produits = {}
        for id_produit, quantite in quantites.items():
            produit = self.obtenir(id_produit)
            if produit is None:
                raise ValueError("Un produit du panier n'existe plus.")
            if quantite > produit["quantite"]:
                raise ValueError(
                    f"Stock insuffisant pour « {produit['nom']} » : "
                    f"{produit['quantite']} disponible(s), {quantite} demandé(s)."
                )
            produits[id_produit] = produit

        sous_total = sum(produits[i]["prix"] * q for i, q in quantites.items())
        if remise < 0 or remise > sous_total:
            raise ValueError("La remise doit être entre 0 et le total des articles.")
        total = sous_total - remise
        paye = total if montant_paye is None else montant_paye
        if paye < 0:
            raise ValueError("Le montant payé ne peut pas être négatif.")
        paye = min(paye, total)  # la monnaie rendue n'est pas un paiement
        if paye < total - 0.005 and client_id is None:
            raise ValueError("Pour une vente à crédit, choisissez le client qui doit le reste.")

        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO ventes (date, client_id, mode_paiement, remise, total, montant_paye) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (maintenant(), client_id, mode_paiement, remise, total, paye),
            )
            id_vente = cur.lastrowid
            for id_produit, quantite in quantites.items():
                p = produits[id_produit]
                self.conn.execute(
                    "INSERT INTO lignes_vente (vente_id, produit_id, nom_produit, quantite, "
                    "prix_unitaire, prix_achat_unitaire) VALUES (?, ?, ?, ?, ?, ?)",
                    (id_vente, id_produit, p["nom"], quantite, p["prix"], p["prix_achat"]),
                )
                self.conn.execute(
                    "UPDATE produits SET quantite = quantite - ? WHERE id = ?",
                    (quantite, id_produit),
                )
        return id_vente

    def obtenir_vente(self, id_vente):
        return self.conn.execute(
            f"""
            SELECT v.*, c.nom AS client, c.telephone AS client_telephone,
                   {SQL_BENEFICE} AS benefice
            FROM ventes v LEFT JOIN clients c ON c.id = v.client_id
            WHERE v.id = ?
            """,
            (id_vente,),
        ).fetchone()

    def lignes_vente(self, id_vente):
        return self.conn.execute(
            "SELECT * FROM lignes_vente WHERE vente_id = ? ORDER BY id", (id_vente,)
        ).fetchall()

    def lister_ventes(self, depuis=None, id_client=None):
        """Ventes depuis une date (texte « AAAA-MM-JJ HH:MM:SS »), plus récentes d'abord."""
        conditions, valeurs = [], []
        if depuis:
            conditions.append("v.date >= ?")
            valeurs.append(depuis)
        if id_client is not None:
            conditions.append("v.client_id = ?")
            valeurs.append(id_client)
        ou = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        return self.conn.execute(
            f"""
            SELECT v.*, c.nom AS client, {SQL_BENEFICE} AS benefice,
                   COALESCE((SELECT SUM(l.quantite) FROM lignes_vente l
                             WHERE l.vente_id = v.id), 0) AS nb_articles
            FROM ventes v LEFT JOIN clients c ON c.id = v.client_id
            {ou}
            ORDER BY v.date DESC, v.id DESC
            """,
            valeurs,
        ).fetchall()

    def annuler_vente(self, id_vente):
        """Supprime une vente faite par erreur et remet les articles en stock."""
        with self.conn:
            for ligne in self.lignes_vente(id_vente):
                if ligne["produit_id"] is not None:
                    self.conn.execute(
                        "UPDATE produits SET quantite = quantite + ? WHERE id = ?",
                        (ligne["quantite"], ligne["produit_id"]),
                    )
            self.conn.execute("DELETE FROM ventes WHERE id = ?", (id_vente,))

    # ================= RAPPORTS =================
    def resume(self, depuis=None):
        """Chiffres d'une période : nombre de ventes, chiffre d'affaires, bénéfice,
        argent encaissé et ventes laissées à crédit."""
        ventes = self.lister_ventes(depuis)
        return {
            "nb_ventes": len(ventes),
            "chiffre_affaires": sum(v["total"] for v in ventes),
            "benefice": sum(v["benefice"] for v in ventes),
            "encaisse": sum(v["montant_paye"] for v in ventes),
            "credit": sum(v["total"] - v["montant_paye"] for v in ventes),
            "articles": sum(v["nb_articles"] for v in ventes),
        }

    def meilleurs_produits(self, depuis=None, limite=10):
        """Produits les plus vendus (en quantité) sur la période."""
        condition = "WHERE v.date >= ?" if depuis else ""
        valeurs = [depuis] if depuis else []
        return self.conn.execute(
            f"""
            SELECT l.nom_produit AS nom,
                   SUM(l.quantite) AS quantite,
                   SUM(l.prix_unitaire * l.quantite) AS chiffre_affaires,
                   SUM((l.prix_unitaire - l.prix_achat_unitaire) * l.quantite) AS benefice
            FROM lignes_vente l JOIN ventes v ON v.id = l.vente_id
            {condition}
            GROUP BY l.nom_produit
            ORDER BY quantite DESC, chiffre_affaires DESC
            LIMIT ?
            """,
            valeurs + [limite],
        ).fetchall()

    def ventes_par_jour(self, depuis=None):
        condition = "WHERE date >= ?" if depuis else ""
        valeurs = [depuis] if depuis else []
        return self.conn.execute(
            f"SELECT substr(date, 1, 10) AS jour, COUNT(*) AS nb, SUM(total) AS total "
            f"FROM ventes {condition} GROUP BY jour ORDER BY jour DESC",
            valeurs,
        ).fetchall()

    # ================= ENTRÉES DE STOCK =================
    def enregistrer_entree(self, id_produit, quantite, prix_achat_unitaire,
                           fournisseur="", note=""):
        """Réapprovisionnement : ajoute au stock et met à jour le prix d'achat.

        Le prix d'achat du produit devient la moyenne pondérée entre le stock
        déjà présent et le nouvel arrivage, pour un bénéfice juste.
        """
        produit = self.obtenir(id_produit)
        if produit is None:
            raise ValueError("Choisissez un produit.")
        if quantite < 1:
            raise ValueError("La quantité reçue doit être d'au moins 1.")
        if prix_achat_unitaire < 0:
            raise ValueError("Le prix d'achat ne peut pas être négatif.")
        stock = produit["quantite"]
        if stock > 0 and produit["prix_achat"] > 0:
            nouveau_prix = ((stock * produit["prix_achat"] + quantite * prix_achat_unitaire)
                            / (stock + quantite))
        else:
            nouveau_prix = prix_achat_unitaire
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO entrees_stock (date, produit_id, quantite, prix_achat_unitaire, "
                "fournisseur, note) VALUES (?, ?, ?, ?, ?, ?)",
                (maintenant(), id_produit, quantite, prix_achat_unitaire,
                 fournisseur.strip(), note.strip()),
            )
            self.conn.execute(
                "UPDATE produits SET quantite = quantite + ?, prix_achat = ? WHERE id = ?",
                (quantite, round(nouveau_prix, 2), id_produit),
            )
        return cur.lastrowid

    def lister_entrees(self, depuis=None):
        condition = "WHERE e.date >= ?" if depuis else ""
        valeurs = [depuis] if depuis else []
        return self.conn.execute(
            f"""
            SELECT e.*, p.nom AS produit
            FROM entrees_stock e JOIN produits p ON p.id = e.produit_id
            {condition}
            ORDER BY e.date DESC, e.id DESC
            """,
            valeurs,
        ).fetchall()

    def fournisseurs_connus(self):
        return [r[0] for r in self.conn.execute(
            "SELECT DISTINCT fournisseur FROM entrees_stock WHERE fournisseur != '' "
            "ORDER BY fournisseur")]
