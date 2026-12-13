"""Application de gestion de produits (Tkinter + SQLite).

Les produits sont enregistrés dans le fichier « produits.db », placé à côté
de ce script : ils sont conservés quand on ferme l'application.
"""

import csv
import os
import sqlite3
import tkinter as tk
import unicodedata
from datetime import date
from tkinter import ttk, messagebox, filedialog

DOSSIER = os.path.dirname(os.path.abspath(__file__))
CHEMIN_BASE = os.path.join(DOSSIER, "produits.db")
SEUIL_PAR_DEFAUT = 5  # un produit est « en stock bas » à cette quantité ou moins


def cle_tri(texte):
    """Clé de tri et de recherche sans majuscules ni accents (« Écran » ~ « ecran »)."""
    decompose = unicodedata.normalize("NFD", texte.casefold())
    return "".join(c for c in decompose if not unicodedata.combining(c))


# --------- BASE DE DONNÉES ---------
class BaseProduits:
    """Petite couche d'accès aux produits stockés dans SQLite."""

    def __init__(self, chemin=CHEMIN_BASE):
        self.conn = sqlite3.connect(chemin)
        self.conn.row_factory = sqlite3.Row
        with self.conn:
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
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS parametres (
                    cle    TEXT PRIMARY KEY,
                    valeur TEXT NOT NULL
                )
                """
            )

    # ----- Produits -----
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

    def lister(self, recherche="", stock_bas_seulement=False):
        """Liste les produits triés par nom.

        - recherche : ne garde que les noms qui contiennent ce texte. Le filtre
          se fait en Python pour ignorer les majuscules et les accents
          (« ecran » trouve « Écran »).
        - stock_bas_seulement : ne garde que les produits en stock bas.
        """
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
        """Valeur totale du stock : somme de prix × quantité."""
        return self.conn.execute(
            "SELECT COALESCE(SUM(prix * quantite), 0) FROM produits"
        ).fetchone()[0]

    def produits_stock_bas(self):
        return self.lister(stock_bas_seulement=True)

    # ----- Paramètres -----
    def lire_seuil(self):
        ligne = self.conn.execute(
            "SELECT valeur FROM parametres WHERE cle = 'seuil_stock_bas'"
        ).fetchone()
        return int(ligne["valeur"]) if ligne else SEUIL_PAR_DEFAUT

    def ecrire_seuil(self, seuil):
        if seuil < 0:
            raise ValueError("Le seuil ne peut pas être négatif.")
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO parametres (cle, valeur) VALUES ('seuil_stock_bas', ?)",
                (str(int(seuil)),),
            )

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


def statut_stock(quantite, seuil):
    """« Rupture » à 0, « Stock bas » jusqu'au seuil compris, sinon « OK »."""
    if quantite == 0:
        return "Rupture"
    if quantite <= seuil:
        return "Stock bas"
    return "OK"


def nombre_pour_excel(valeur):
    """Nombre sans séparateur de milliers, avec une virgule décimale."""
    if valeur == int(valeur):
        return str(int(valeur))
    return f"{valeur:.2f}".replace(".", ",")


def exporter_csv(chemin, produits, seuil):
    """Écrit les produits dans un fichier CSV lisible par Excel.

    Séparateur « ; » et encodage UTF-8 avec BOM : Excel en français ouvre
    le fichier directement, avec les accents et une colonne par valeur.
    """
    with open(chemin, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.writer(fichier, delimiter=";")
        ecrivain.writerow(["Nom", "Prix (FCFA)", "Quantité",
                           "Valeur du stock (FCFA)", "Statut"])
        for p in produits:
            ecrivain.writerow([
                p["nom"],
                nombre_pour_excel(p["prix"]),
                p["quantite"],
                nombre_pour_excel(p["prix"] * p["quantite"]),
                statut_stock(p["quantite"], seuil),
            ])
    return len(produits)


# --------- INTERFACE ---------
COULEURS = {
    "fond": "#f4f6fb",
    "barre": "#1e293b",
    "barre_survol": "#334155",
    "barre_texte": "#cbd5e1",
    "accent": "#2563eb",
    "accent_fonce": "#1d4ed8",
    "carte": "#ffffff",
    "texte": "#1f2937",
    "secondaire": "#6b7280",
    "bordure": "#e5e7eb",
    "danger": "#dc2626",
    "danger_fonce": "#b91c1c",
    "succes": "#16a34a",
    "ligne_bas": "#fef3c7",      # fond jaune clair : stock bas
    "ligne_rupture": "#fee2e2",  # fond rouge clair : rupture
}
POLICE = "Helvetica"


def configurer_style(root):
    c = COULEURS
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    style.configure(".", font=(POLICE, 11), background=c["fond"], foreground=c["texte"])
    style.configure("TFrame", background=c["fond"])
    style.configure("Carte.TFrame", background=c["carte"], relief="solid",
                    borderwidth=1, bordercolor=c["bordure"])
    style.configure("CarteInterne.TFrame", background=c["carte"])
    style.configure("TLabel", background=c["fond"], foreground=c["texte"])
    style.configure("Carte.TLabel", background=c["carte"])
    style.configure("Titre.TLabel", font=(POLICE, 20, "bold"))
    style.configure("SousTitre.TLabel", foreground=c["secondaire"])
    style.configure("CarteTitre.TLabel", background=c["carte"], foreground=c["secondaire"])
    style.configure("CarteValeur.TLabel", background=c["carte"], font=(POLICE, 22, "bold"))
    style.configure("CarteAlerte.TLabel", background=c["carte"], foreground=c["danger"],
                    font=(POLICE, 22, "bold"))
    style.configure("CarteGras.TLabel", background=c["carte"], font=(POLICE, 13, "bold"))
    style.configure("CarteSucces.TLabel", background=c["carte"], foreground=c["succes"])
    style.configure("CarteDanger.TLabel", background=c["carte"], foreground=c["danger"])
    style.configure("CarteForm.TLabel", background=c["carte"], font=(POLICE, 12))
    style.configure("TCheckbutton", background=c["fond"])

    style.configure("TButton", padding=(14, 7))
    style.configure("Accent.TButton", background=c["accent"], foreground="white",
                    bordercolor=c["accent"])
    style.map("Accent.TButton", background=[("active", c["accent_fonce"])])
    style.configure("Danger.TButton", background=c["danger"], foreground="white",
                    bordercolor=c["danger"])
    style.map("Danger.TButton", background=[("active", c["danger_fonce"])])

    style.configure("Treeview", rowheight=30, background=c["carte"],
                    fieldbackground=c["carte"])
    style.configure("Treeview.Heading", font=(POLICE, 11, "bold"),
                    background=c["bordure"], relief="flat")
    style.map("Treeview", background=[("selected", c["accent"])],
              foreground=[("selected", "white")])


class Application:
    PAGES = [
        ("accueil", "Tableau de bord"),
        ("ajouter", "Ajouter un produit"),
        ("produits", "Liste des produits"),
    ]

    def __init__(self, root, base):
        self.root = root
        self.base = base
        c = COULEURS

        root.title("Application de Gestion de Produits")
        root.geometry("1000x640")
        root.minsize(880, 560)
        root.config(bg=c["fond"])
        configurer_style(root)

        # Barre latérale de navigation
        barre = tk.Frame(root, bg=c["barre"], width=220)
        barre.pack(side=tk.LEFT, fill=tk.Y)
        barre.pack_propagate(False)
        tk.Label(barre, text="Gestion\nde produits", bg=c["barre"], fg="white",
                 font=(POLICE, 16, "bold"), justify="left").pack(anchor="w", padx=20, pady=(24, 28))

        self.boutons_nav = {}
        actions = {
            "accueil": self.afficher_accueil,
            "ajouter": lambda: self.afficher_formulaire(),
            "produits": lambda: self.afficher_produits(),
        }
        for cle, texte in self.PAGES:
            bouton = tk.Button(barre, text=texte, anchor="w", relief="flat", bd=0,
                               highlightthickness=0, padx=20, pady=10,
                               font=(POLICE, 12), cursor="hand2",
                               bg=c["barre"], fg=c["barre_texte"],
                               activebackground=c["barre_survol"], activeforeground="white",
                               command=actions[cle])
            bouton.pack(fill=tk.X)
            self.boutons_nav[cle] = bouton

        tk.Label(barre, text="© 2025 - Application de Gestion - Mbaye", bg=c["barre"],
                 fg="#94a3b8", font=(POLICE, 9), wraplength=190,
                 justify="left").pack(side=tk.BOTTOM, anchor="w", padx=20, pady=16)

        # Zone de contenu
        self.contenu = ttk.Frame(root, padding=(28, 24))
        self.contenu.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)

        self.afficher_accueil()

    # ----- Outils d'affichage -----
    def ouvrir_page(self, cle, titre, sous_titre=""):
        """Vide la zone de contenu, marque la page active et pose le titre."""
        for widget in self.contenu.winfo_children():
            widget.destroy()
        for nom, bouton in self.boutons_nav.items():
            actif = nom == cle
            bouton.config(bg=COULEURS["accent"] if actif else COULEURS["barre"],
                          fg="white" if actif else COULEURS["barre_texte"])
        entete = ttk.Frame(self.contenu)
        entete.pack(fill=tk.X, pady=(0, 18))
        ttk.Label(entete, text=titre, style="Titre.TLabel").pack(anchor="w")
        if sous_titre:
            ttk.Label(entete, text=sous_titre, style="SousTitre.TLabel").pack(anchor="w", pady=(4, 0))
        return entete

    # ----- Tableau de bord -----
    def afficher_accueil(self):
        self.ouvrir_page("accueil", "Bienvenue dans l'application de gestion !",
                         "Notre application de gestion de commerce.")

        nombre = self.base.compter()
        stock_bas = self.base.produits_stock_bas()
        seuil = self.base.lire_seuil()

        cartes = ttk.Frame(self.contenu)
        cartes.pack(fill=tk.X)
        infos = [
            ("Produits", str(nombre), "CarteValeur.TLabel"),
            ("Valeur du stock", f"{formater_prix(self.base.valeur_stock())} FCFA",
             "CarteValeur.TLabel"),
            (f"Stock bas (≤ {seuil})", str(len(stock_bas)),
             "CarteAlerte.TLabel" if stock_bas else "CarteValeur.TLabel"),
        ]
        for colonne, (titre, valeur, style) in enumerate(infos):
            carte = ttk.Frame(cartes, style="Carte.TFrame", padding=(18, 14))
            carte.grid(row=0, column=colonne, sticky="nsew",
                       padx=(0 if colonne == 0 else 12, 0))
            cartes.columnconfigure(colonne, weight=1)
            ttk.Label(carte, text=titre, style="CarteTitre.TLabel").pack(anchor="w")
            ttk.Label(carte, text=valeur, style=style).pack(anchor="w", pady=(6, 0))

        # Alertes de stock bas
        bloc = ttk.Frame(self.contenu, style="Carte.TFrame", padding=(18, 14))
        bloc.pack(fill=tk.X, pady=(18, 0))
        if not nombre:
            ttk.Label(bloc, text="Aucun produit enregistré. Commencez par en ajouter un.",
                      style="Carte.TLabel").pack(anchor="w")
            ttk.Button(bloc, text="Ajouter un produit", style="Accent.TButton",
                       command=lambda: self.afficher_formulaire()).pack(anchor="w", pady=(10, 0))
        elif not stock_bas:
            ttk.Label(bloc, text="Aucune alerte : tous les produits ont un stock suffisant.",
                      style="CarteSucces.TLabel").pack(anchor="w")
        else:
            ttk.Label(bloc, text="Produits à réapprovisionner",
                      style="CarteGras.TLabel").pack(anchor="w", pady=(0, 8))
            for p in stock_bas[:6]:
                etat = statut_stock(p["quantite"], seuil)
                ttk.Label(bloc, text=f"•  {p['nom']} : {p['quantite']} en stock ({etat.lower()})",
                          style="CarteDanger.TLabel" if etat == "Rupture" else "Carte.TLabel"
                          ).pack(anchor="w")
            if len(stock_bas) > 6:
                ttk.Label(bloc, text=f"… et {len(stock_bas) - 6} autre(s).",
                          style="Carte.TLabel").pack(anchor="w")
            ttk.Button(bloc, text="Voir les produits en stock bas", style="Accent.TButton",
                       command=lambda: self.afficher_produits(stock_bas=True)
                       ).pack(anchor="w", pady=(12, 0))

    # ----- Ajouter / modifier -----
    def afficher_formulaire(self, id_produit=None):
        """Formulaire d'ajout, ou de modification si id_produit est donné."""
        produit = self.base.obtenir(id_produit) if id_produit else None
        if produit:
            self.ouvrir_page("produits", "Modifier un produit",
                             f"Vous modifiez « {produit['nom']} ».")
        else:
            self.ouvrir_page("ajouter", "Ajouter un produit",
                             "Le nom et le prix sont obligatoires. Sans quantité, le stock vaut 0.")

        carte = ttk.Frame(self.contenu, style="Carte.TFrame", padding=(28, 22))
        carte.pack(anchor="w")

        champs = {}
        libelles = [("nom", "Nom"), ("prix", "Prix (FCFA)"), ("quantite", "Quantité en stock")]
        for ligne, (cle, libelle) in enumerate(libelles):
            ttk.Label(carte, text=libelle, style="CarteForm.TLabel").grid(
                row=ligne, column=0, sticky="w", padx=(0, 16), pady=8)
            entree = ttk.Entry(carte, width=34, font=(POLICE, 12))
            entree.grid(row=ligne, column=1, pady=8)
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

        boutons = ttk.Frame(carte, style="CarteInterne.TFrame")
        boutons.grid(row=3, column=0, columnspan=2, sticky="w", pady=(16, 0))
        ttk.Button(boutons, text="Enregistrer" if produit else "Ajouter",
                   style="Accent.TButton", command=enregistrer).pack(side=tk.LEFT)
        if produit:
            ttk.Button(boutons, text="Annuler",
                       command=lambda: self.afficher_produits()).pack(side=tk.LEFT, padx=(8, 0))

    # ----- Liste, recherche, alertes, export -----
    def afficher_produits(self, stock_bas=False):
        entete = self.ouvrir_page("produits", "Liste des produits",
                                  "Double-cliquez sur un produit pour le modifier.")

        # Barre d'outils : recherche, filtre, seuil
        outils = ttk.Frame(self.contenu)
        outils.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(outils, text="Rechercher").pack(side=tk.LEFT)
        recherche = tk.StringVar()
        entree_recherche = ttk.Entry(outils, textvariable=recherche, width=24)
        entree_recherche.pack(side=tk.LEFT, padx=(6, 16))

        filtre_bas = tk.BooleanVar(value=stock_bas)
        ttk.Checkbutton(outils, text="Stock bas uniquement",
                        variable=filtre_bas).pack(side=tk.LEFT, padx=(0, 16))

        ttk.Label(outils, text="Seuil d'alerte").pack(side=tk.LEFT)
        seuil_var = tk.StringVar(value=str(self.base.lire_seuil()))
        ttk.Spinbox(outils, from_=0, to=100000, width=6,
                    textvariable=seuil_var).pack(side=tk.LEFT, padx=(6, 0))

        # Tableau
        cadre = ttk.Frame(self.contenu)
        cadre.pack(expand=True, fill=tk.BOTH)
        colonnes = ("nom", "prix", "quantite", "statut")
        tableau = ttk.Treeview(cadre, columns=colonnes, show="headings", selectmode="browse")
        for col, texte, largeur, ancre in [
            ("nom", "Nom", 300, "w"),
            ("prix", "Prix (FCFA)", 140, "e"),
            ("quantite", "Quantité", 100, "center"),
            ("statut", "Statut", 120, "center"),
        ]:
            tableau.heading(col, text=texte, anchor=ancre)
            tableau.column(col, width=largeur, anchor=ancre)
        tableau.tag_configure("bas", background=COULEURS["ligne_bas"])
        tableau.tag_configure("rupture", background=COULEURS["ligne_rupture"],
                              foreground=COULEURS["danger"])
        defilement = ttk.Scrollbar(cadre, orient=tk.VERTICAL, command=tableau.yview)
        tableau.configure(yscrollcommand=defilement.set)
        tableau.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        defilement.pack(side=tk.RIGHT, fill=tk.Y)

        # Bas de page : informations et actions
        bas = ttk.Frame(self.contenu)
        bas.pack(fill=tk.X, pady=(12, 0))
        info = ttk.Label(bas, style="SousTitre.TLabel")
        info.pack(side=tk.LEFT)

        affiches = []  # produits visibles, réutilisés par l'export

        def remplir(*_args):
            tableau.delete(*tableau.get_children())
            seuil = self.base.lire_seuil()
            produits = self.base.lister(recherche.get(), filtre_bas.get())
            affiches[:] = produits
            for p in produits:
                etat = statut_stock(p["quantite"], seuil)
                tag = {"Rupture": "rupture", "Stock bas": "bas"}.get(etat)
                tableau.insert("", tk.END, iid=str(p["id"]), tags=(tag,) if tag else (),
                               values=(p["nom"], formater_prix(p["prix"]), p["quantite"], etat))
            nb_alertes = sum(1 for p in produits if p["quantite"] <= seuil)
            if produits:
                texte = f"{len(produits)} produit(s) affiché(s)"
                if nb_alertes:
                    texte += f", dont {nb_alertes} en stock bas"
            elif recherche.get().strip() or filtre_bas.get():
                texte = "Aucun produit ne correspond."
            else:
                texte = "Aucun produit enregistré."
            info.config(text=texte)

        def changer_seuil(*_args):
            try:
                seuil = int(seuil_var.get())
            except ValueError:
                return  # saisie en cours ou incorrecte : on garde l'ancien seuil
            if seuil >= 0 and seuil != self.base.lire_seuil():
                self.base.ecrire_seuil(seuil)
                remplir()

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

        def exporter():
            if not affiches:
                messagebox.showinfo("Export", "Aucun produit à exporter.")
                return
            chemin = filedialog.asksaveasfilename(
                title="Exporter la liste en CSV",
                defaultextension=".csv",
                initialfile=f"produits_{date.today():%Y-%m-%d}.csv",
                filetypes=[("Fichier CSV", "*.csv"), ("Tous les fichiers", "*.*")],
            )
            if not chemin:
                return
            try:
                nombre = exporter_csv(chemin, affiches, self.base.lire_seuil())
            except OSError as erreur:
                messagebox.showerror("Export impossible",
                                     f"Le fichier n'a pas pu être écrit.\n{erreur}")
                return
            messagebox.showinfo("Export réussi",
                                f"{nombre} produit(s) exporté(s) dans :\n{chemin}")

        ttk.Button(bas, text="Supprimer", style="Danger.TButton",
                   command=supprimer).pack(side=tk.RIGHT)
        ttk.Button(bas, text="Modifier", style="Accent.TButton",
                   command=modifier).pack(side=tk.RIGHT, padx=(0, 8))
        ttk.Button(entete, text="Exporter en CSV",
                   command=exporter).place(relx=1.0, rely=0.0, anchor="ne")

        recherche.trace_add("write", remplir)
        filtre_bas.trace_add("write", remplir)
        seuil_var.trace_add("write", changer_seuil)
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
