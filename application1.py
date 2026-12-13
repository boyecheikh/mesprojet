"""Application de gestion de produits (Tkinter + SQLite).

Les produits sont enregistrés dans le fichier « produits.db », placé à côté
de ce script : ils sont conservés quand on ferme l'application.
"""

import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

DOSSIER = os.path.dirname(os.path.abspath(__file__))
CHEMIN_BASE = os.path.join(DOSSIER, "produits.db")


# --------- BASE DE DONNÉES ---------
class BaseProduits:
    """Petite couche d'accès aux produits stockés dans SQLite."""

    def __init__(self, chemin=CHEMIN_BASE):
        self.conn = sqlite3.connect(chemin)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS produits (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                nom      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
                prix     REAL    NOT NULL CHECK (prix >= 0),
                quantite INTEGER NOT NULL DEFAULT 0 CHECK (quantite >= 0)
            )
            """
        )
        self.conn.commit()

    def ajouter(self, nom, prix, quantite):
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO produits (nom, prix, quantite) VALUES (?, ?, ?)",
                (nom, prix, quantite),
            )
        return cur.lastrowid

    def modifier(self, id_produit, nom, prix, quantite):
        with self.conn:
            self.conn.execute(
                "UPDATE produits SET nom = ?, prix = ?, quantite = ? WHERE id = ?",
                (nom, prix, quantite, id_produit),
            )

    def supprimer(self, id_produit):
        with self.conn:
            self.conn.execute("DELETE FROM produits WHERE id = ?", (id_produit,))

    def obtenir(self, id_produit):
        return self.conn.execute(
            "SELECT * FROM produits WHERE id = ?", (id_produit,)
        ).fetchone()

    def lister(self, recherche=""):
        """Liste les produits triés par nom, filtrés par une partie du nom.

        Le filtre se fait en Python pour ignorer les majuscules, y compris
        sur les lettres accentuées (« écran » trouve « ÉCRAN »).
        """
        produits = self.conn.execute("SELECT * FROM produits").fetchall()
        texte = recherche.strip().casefold()
        trouves = [p for p in produits if texte in p["nom"].casefold()]
        return sorted(trouves, key=lambda p: p["nom"].casefold())

    def compter(self):
        return self.conn.execute("SELECT COUNT(*) FROM produits").fetchone()[0]

    def fermer(self):
        self.conn.close()


# --------- OUTILS ---------
def valider(nom, prix, quantite):
    """Vérifie la saisie et renvoie (nom, prix, quantite) au bon format.

    Lève ValueError avec un message en français si une valeur est incorrecte.
    """
    nom = nom.strip()
    if not nom:
        raise ValueError("Le nom du produit est obligatoire.")

    texte_prix = prix.strip().replace(" ", "").replace(",", ".")
    if not texte_prix:
        raise ValueError("Le prix est obligatoire.")
    try:
        prix = float(texte_prix)
    except ValueError:
        raise ValueError("Le prix doit être un nombre, par exemple 1500.") from None
    if prix < 0:
        raise ValueError("Le prix ne peut pas être négatif.")

    texte_quantite = quantite.strip().replace(" ", "") or "0"
    try:
        quantite = int(texte_quantite)
    except ValueError:
        raise ValueError("La quantité doit être un nombre entier, par exemple 10.") from None
    if quantite < 0:
        raise ValueError("La quantité ne peut pas être négative.")

    return nom, prix, quantite


def formater_prix(prix):
    """1500.0 -> « 1 500 », 1500.5 -> « 1 500,50 »."""
    if prix == int(prix):
        texte = f"{int(prix):,}"
    else:
        texte = f"{prix:,.2f}".replace(".", "#")
    return texte.replace(",", " ").replace("#", ",")


def formater_nombre(valeur):
    """Écrit un nombre sans « .0 » inutile, pour pré-remplir un champ."""
    return str(int(valeur)) if valeur == int(valeur) else str(valeur)


# --------- APPLICATION ---------
COULEUR_FOND = "#0b3152"
COULEUR_CARTE = "#f0f8ff"


class Application:
    def __init__(self, root, base):
        self.root = root
        self.base = base

        root.title("Application de Gestion de Produits")
        root.geometry("800x600")
        root.minsize(700, 500)
        root.config(bg=COULEUR_FOND)

        style = ttk.Style(root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Treeview", rowheight=26, font=("Helvetica", 11))
        style.configure("Treeview.Heading", font=("Helvetica", 11, "bold"))

        # Menu
        menu = tk.Frame(root, bg="lightblue")
        menu.pack(side=tk.TOP, fill=tk.X)
        boutons = [
            ("Accueil", "blue", self.afficher_accueil),
            ("Ajouter Produit", "green", lambda: self.afficher_formulaire()),
            ("Liste des Produits", "purple", self.afficher_produits),
        ]
        for texte, couleur, commande in boutons:
            tk.Button(menu, text=texte, bg=couleur, fg="white", width=20,
                      command=commande).pack(side=tk.LEFT)

        # Footer
        tk.Label(root, text="© 2025 - Application de Gestion - Mbaye",
                 bg="lightgray", fg="black").pack(side=tk.BOTTOM, fill=tk.X)

        # Zone de contenu
        self.contenu = tk.Frame(root, bg=COULEUR_FOND)
        self.contenu.pack(expand=True, fill=tk.BOTH)

        self.afficher_accueil()

    def effacer_contenu(self):
        for widget in self.contenu.winfo_children():
            widget.destroy()

    # ----- Accueil -----
    def afficher_accueil(self):
        self.effacer_contenu()
        tk.Label(self.contenu, text="Bienvenue dans l'application de gestion !",
                 font=("Helvetica", 20), bg="#1deb3f", fg="darkblue").pack(pady=20)
        tk.Label(self.contenu, text="Notre Application de gestion de Commerce!",
                 font=("Helvetica", 25), bg="#f3f027", fg="darkblue").pack(pady=20)
        nombre = self.base.compter()
        if nombre == 0:
            texte = "Aucun produit enregistré."
        elif nombre == 1:
            texte = "1 produit enregistré."
        else:
            texte = f"{nombre} produits enregistrés."
        tk.Label(self.contenu, text=texte, font=("Helvetica", 14),
                 bg=COULEUR_FOND, fg="white").pack(pady=10)

    # ----- Ajouter / modifier -----
    def afficher_formulaire(self, id_produit=None):
        """Formulaire d'ajout, ou de modification si id_produit est donné."""
        self.effacer_contenu()
        produit = self.base.obtenir(id_produit) if id_produit else None

        carte = tk.Frame(self.contenu, bg=COULEUR_CARTE, padx=30, pady=20)
        carte.pack(pady=30)

        titre = "Modifier un produit" if produit else "Ajouter un produit"
        tk.Label(carte, text=titre, font=("Helvetica", 18),
                 bg=COULEUR_CARTE).grid(row=0, column=0, columnspan=2, pady=(0, 15))

        champs = {}
        libelles = [("nom", "Nom :"), ("prix", "Prix (FCFA) :"),
                    ("quantite", "Quantité en stock :")]
        for ligne, (cle, libelle) in enumerate(libelles, start=1):
            tk.Label(carte, text=libelle, bg=COULEUR_CARTE,
                     font=("Helvetica", 12)).grid(row=ligne, column=0, sticky="e", padx=5, pady=5)
            entree = tk.Entry(carte, width=30, font=("Helvetica", 12))
            entree.grid(row=ligne, column=1, padx=5, pady=5)
            champs[cle] = entree

        if produit:
            champs["nom"].insert(0, produit["nom"])
            champs["prix"].insert(0, formater_nombre(produit["prix"]))
            champs["quantite"].insert(0, str(produit["quantite"]))
        champs["nom"].focus_set()

        def enregistrer(_event=None):
            try:
                nom, prix, quantite = valider(champs["nom"].get(),
                                              champs["prix"].get(),
                                              champs["quantite"].get())
            except ValueError as erreur:
                messagebox.showwarning("Saisie incorrecte", str(erreur))
                return
            try:
                if produit:
                    self.base.modifier(produit["id"], nom, prix, quantite)
                else:
                    self.base.ajouter(nom, prix, quantite)
            except sqlite3.IntegrityError:
                messagebox.showwarning("Produit existant",
                                       f"Un produit nommé '{nom}' existe déjà.")
                return
            if produit:
                messagebox.showinfo("Succès", f"Produit '{nom}' modifié.")
                self.afficher_produits()
            else:
                messagebox.showinfo("Succès", f"Produit '{nom}' ajouté.")
                for entree in champs.values():
                    entree.delete(0, tk.END)
                champs["nom"].focus_set()

        # La touche Entrée valide le formulaire depuis n'importe quel champ.
        for entree in champs.values():
            entree.bind("<Return>", enregistrer)

        boutons = tk.Frame(carte, bg=COULEUR_CARTE)
        boutons.grid(row=4, column=0, columnspan=2, pady=(15, 0))
        tk.Button(boutons, text="Enregistrer" if produit else "Ajouter",
                  bg="green", fg="white", width=12,
                  command=enregistrer).pack(side=tk.LEFT, padx=5)
        if produit:
            tk.Button(boutons, text="Annuler", width=12,
                      command=self.afficher_produits).pack(side=tk.LEFT, padx=5)

    # ----- Liste, recherche, modification, suppression -----
    def afficher_produits(self):
        self.effacer_contenu()

        tk.Label(self.contenu, text="Liste des produits", font=("Helvetica", 18),
                 bg=COULEUR_FOND, fg="white").pack(pady=10)

        # Recherche
        barre = tk.Frame(self.contenu, bg=COULEUR_FOND)
        barre.pack(fill=tk.X, padx=20)
        tk.Label(barre, text="Rechercher :", bg=COULEUR_FOND, fg="white",
                 font=("Helvetica", 12)).pack(side=tk.LEFT)
        recherche = tk.StringVar()
        entree_recherche = tk.Entry(barre, textvariable=recherche, width=30,
                                    font=("Helvetica", 12))
        entree_recherche.pack(side=tk.LEFT, padx=5)

        # Tableau
        cadre = tk.Frame(self.contenu, bg=COULEUR_FOND)
        cadre.pack(expand=True, fill=tk.BOTH, padx=20, pady=10)
        colonnes = ("nom", "prix", "quantite")
        tableau = ttk.Treeview(cadre, columns=colonnes, show="headings",
                               selectmode="browse")
        tableau.heading("nom", text="Nom")
        tableau.heading("prix", text="Prix (FCFA)")
        tableau.heading("quantite", text="Quantité")
        tableau.column("nom", width=320)
        tableau.column("prix", width=150, anchor="e")
        tableau.column("quantite", width=120, anchor="center")
        defilement = ttk.Scrollbar(cadre, orient=tk.VERTICAL, command=tableau.yview)
        tableau.configure(yscrollcommand=defilement.set)
        tableau.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        defilement.pack(side=tk.RIGHT, fill=tk.Y)

        info = tk.Label(self.contenu, bg=COULEUR_FOND, fg="white",
                        font=("Helvetica", 11))
        info.pack()

        def remplir(*_args):
            tableau.delete(*tableau.get_children())
            produits = self.base.lister(recherche.get())
            for p in produits:
                tableau.insert("", tk.END, iid=str(p["id"]),
                               values=(p["nom"], formater_prix(p["prix"]), p["quantite"]))
            if produits:
                info.config(text=f"{len(produits)} produit(s) affiché(s)")
            elif recherche.get().strip():
                info.config(text="Aucun produit ne correspond à la recherche.")
            else:
                info.config(text="Aucun produit enregistré.")

        def produit_selectionne():
            selection = tableau.selection()
            if not selection:
                messagebox.showinfo("Sélection",
                                    "Sélectionnez d'abord un produit dans la liste.")
                return None
            return int(selection[0])

        def modifier(_event=None):
            id_produit = produit_selectionne()
            if id_produit is not None:
                self.afficher_formulaire(id_produit)

        def supprimer():
            id_produit = produit_selectionne()
            if id_produit is None:
                return
            nom = self.base.obtenir(id_produit)["nom"]
            if messagebox.askyesno("Confirmer", f"Supprimer le produit '{nom}' ?"):
                self.base.supprimer(id_produit)
                remplir()
                messagebox.showinfo("Succès", f"Produit '{nom}' supprimé.")

        actions = tk.Frame(self.contenu, bg=COULEUR_FOND)
        actions.pack(pady=(0, 10))
        tk.Button(actions, text="Modifier", bg="orange", fg="white", width=15,
                  command=modifier).pack(side=tk.LEFT, padx=5)
        tk.Button(actions, text="Supprimer", bg="red", fg="white", width=15,
                  command=supprimer).pack(side=tk.LEFT, padx=5)

        recherche.trace_add("write", remplir)
        tableau.bind("<Double-1>", modifier)
        remplir()
        entree_recherche.focus_set()


# --------- LANCEMENT ---------
def main():
    base = BaseProduits()
    root = tk.Tk()
    Application(root, base)
    try:
        root.mainloop()
    finally:
        base.fermer()


if __name__ == "__main__":
    main()
