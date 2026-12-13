"""Fenêtre principale : style, barre de navigation et outils communs aux pages."""

import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from . import pages_clients, pages_produits, pages_rapports, pages_stock, pages_ventes
from .base import BaseProduits, DOSSIER
from .outils import lire_montant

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
    "succes_fonce": "#15803d",
    "ligne_bas": "#fef3c7",      # fond jaune clair : stock bas
    "ligne_rupture": "#fee2e2",  # fond rouge clair : rupture, dette
}
POLICE = "Helvetica"
DOSSIER_RECUS = os.path.join(DOSSIER, "recus")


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
    style.configure("Section.TLabel", font=(POLICE, 13, "bold"))
    style.configure("CarteTitre.TLabel", background=c["carte"], foreground=c["secondaire"])
    style.configure("CarteValeur.TLabel", background=c["carte"], font=(POLICE, 20, "bold"))
    style.configure("CarteAlerte.TLabel", background=c["carte"], foreground=c["danger"],
                    font=(POLICE, 20, "bold"))
    style.configure("CarteGras.TLabel", background=c["carte"], font=(POLICE, 13, "bold"))
    style.configure("CarteSucces.TLabel", background=c["carte"], foreground=c["succes"])
    style.configure("CarteDanger.TLabel", background=c["carte"], foreground=c["danger"])
    style.configure("CarteForm.TLabel", background=c["carte"], font=(POLICE, 12))
    style.configure("Total.TLabel", background=c["carte"], font=(POLICE, 22, "bold"))
    style.configure("TCheckbutton", background=c["fond"])

    style.configure("TButton", padding=(14, 7))
    for nom, couleur, fonce in [("Accent", "accent", "accent_fonce"),
                                ("Danger", "danger", "danger_fonce"),
                                ("Succes", "succes", "succes_fonce")]:
        style.configure(f"{nom}.TButton", background=c[couleur], foreground="white",
                        bordercolor=c[couleur])
        style.map(f"{nom}.TButton", background=[("active", c[fonce])])

    style.configure("Treeview", rowheight=28, background=c["carte"],
                    fieldbackground=c["carte"])
    style.configure("Treeview.Heading", font=(POLICE, 11, "bold"),
                    background=c["bordure"], relief="flat")
    style.map("Treeview", background=[("selected", c["accent"])],
              foreground=[("selected", "white")])


class Application:
    """La fenêtre et la navigation entre les pages."""

    PAGES = [
        ("accueil", "Tableau de bord", pages_produits.afficher_accueil),
        ("caisse", "Caisse", pages_ventes.afficher_caisse),
        ("ventes", "Ventes", pages_ventes.afficher_ventes),
        ("produits", "Produits", pages_produits.afficher_produits),
        ("ajouter", "Ajouter un produit", pages_produits.afficher_formulaire),
        ("entrees", "Entrées de stock", pages_stock.afficher_entrees),
        ("clients", "Clients et crédits", pages_clients.afficher_clients),
        ("rapports", "Rapports", pages_rapports.afficher_rapports),
        ("parametres", "Paramètres", pages_rapports.afficher_parametres),
    ]

    def __init__(self, root, base):
        self.root = root
        self.base = base
        self.dossier_recus = DOSSIER_RECUS
        self.couleurs = COULEURS
        c = COULEURS

        root.title("Application de Gestion de Commerce")
        root.geometry("1120x720")
        root.minsize(980, 640)
        root.config(bg=c["fond"])
        configurer_style(root)

        barre = tk.Frame(root, bg=c["barre"], width=220)
        barre.pack(side=tk.LEFT, fill=tk.Y)
        barre.pack_propagate(False)
        self.titre_boutique = tk.Label(barre, bg=c["barre"], fg="white",
                                       font=(POLICE, 15, "bold"), justify="left",
                                       wraplength=190, anchor="w")
        self.titre_boutique.pack(anchor="w", fill=tk.X, padx=20, pady=(22, 22))
        self.actualiser_titre()

        self.boutons_nav = {}
        for cle, texte, fonction in self.PAGES:
            bouton = tk.Button(barre, text=texte, anchor="w", relief="flat", bd=0,
                               highlightthickness=0, padx=20, pady=8,
                               font=(POLICE, 12), cursor="hand2",
                               bg=c["barre"], fg=c["barre_texte"],
                               activebackground=c["barre_survol"], activeforeground="white",
                               command=lambda f=fonction: f(self))
            bouton.pack(fill=tk.X)
            self.boutons_nav[cle] = bouton

        tk.Label(barre, text="© 2025 - Application de Gestion - Mbaye", bg=c["barre"],
                 fg="#94a3b8", font=(POLICE, 9), wraplength=190,
                 justify="left").pack(side=tk.BOTTOM, anchor="w", padx=20, pady=16)

        self.contenu = ttk.Frame(root, padding=(28, 22))
        self.contenu.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)

        pages_produits.afficher_accueil(self)

    # ----- Navigation -----
    def aller(self, cle, **options):
        for nom, _texte, fonction in self.PAGES:
            if nom == cle:
                fonction(self, **options)
                return

    def actualiser_titre(self):
        self.titre_boutique.config(text=self.base.infos_boutique()["nom"])

    def ouvrir_page(self, cle, titre, sous_titre=""):
        """Vide la zone de contenu, marque la page active et pose le titre.

        Renvoie le cadre d'en-tête, où une page peut placer un bouton à droite."""
        for widget in self.contenu.winfo_children():
            widget.destroy()
        for nom, bouton in self.boutons_nav.items():
            actif = nom == cle
            bouton.config(bg=COULEURS["accent"] if actif else COULEURS["barre"],
                          fg="white" if actif else COULEURS["barre_texte"])
        entete = ttk.Frame(self.contenu)
        entete.pack(fill=tk.X, pady=(0, 14))
        ttk.Label(entete, text=titre, style="Titre.TLabel").pack(anchor="w")
        if sous_titre:
            ttk.Label(entete, text=sous_titre, style="SousTitre.TLabel").pack(anchor="w", pady=(4, 0))
        return entete

    # ----- Outils communs -----
    def cartes_chiffres(self, parent, infos):
        """Rangée de cartes : infos = [(titre, valeur, en_alerte), ...]."""
        cadre = ttk.Frame(parent)
        cadre.pack(fill=tk.X)
        for colonne, (titre, valeur, alerte) in enumerate(infos):
            carte = ttk.Frame(cadre, style="Carte.TFrame", padding=(16, 12))
            carte.grid(row=0, column=colonne, sticky="nsew", padx=(0 if colonne == 0 else 10, 0))
            cadre.columnconfigure(colonne, weight=1, uniform="cartes")
            ttk.Label(carte, text=titre, style="CarteTitre.TLabel").pack(anchor="w")
            ttk.Label(carte, text=valeur,
                      style="CarteAlerte.TLabel" if alerte else "CarteValeur.TLabel"
                      ).pack(anchor="w", pady=(4, 0))
        return cadre

    def tableau(self, parent, colonnes, hauteur=None):
        """Tableau avec barre de défilement.

        colonnes = [(clé, titre, largeur, alignement), ...] ; alignement « w », « e » ou « center ».
        """
        cadre = ttk.Frame(parent)
        cadre.pack(expand=True, fill=tk.BOTH)
        options = {"height": hauteur} if hauteur else {}
        arbre = ttk.Treeview(cadre, columns=[c[0] for c in colonnes], show="headings",
                             selectmode="browse", **options)
        for cle, titre, largeur, ancre in colonnes:
            arbre.heading(cle, text=titre, anchor=ancre)
            arbre.column(cle, width=largeur, anchor=ancre, stretch=(cle == colonnes[0][0]))
        arbre.tag_configure("bas", background=COULEURS["ligne_bas"])
        arbre.tag_configure("rupture", background=COULEURS["ligne_rupture"],
                            foreground=COULEURS["danger"])
        defilement = ttk.Scrollbar(cadre, orient=tk.VERTICAL, command=arbre.yview)
        arbre.configure(yscrollcommand=defilement.set)
        arbre.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        defilement.pack(side=tk.RIGHT, fill=tk.Y)
        return arbre

    def selection(self, arbre, quoi="un élément"):
        """Identifiant de la ligne choisie dans un tableau, ou None avec un message."""
        choix = arbre.selection()
        if not choix:
            messagebox.showinfo("Sélection", f"Sélectionnez d'abord {quoi} dans la liste.")
            return None
        return int(choix[0])

    def demander_montant(self, titre, message, maximum=None):
        texte = simpledialog.askstring(titre, message, parent=self.root)
        if texte is None:
            return None
        try:
            montant = lire_montant(texte, "Le montant")
        except ValueError as erreur:
            messagebox.showwarning("Saisie incorrecte", str(erreur))
            return None
        if montant <= 0:
            messagebox.showwarning("Saisie incorrecte", "Le montant doit être supérieur à 0.")
            return None
        if maximum is not None and montant > maximum + 0.005:
            messagebox.showwarning("Saisie incorrecte",
                                   "Le montant est plus élevé que ce qui reste à payer.")
            return None
        return montant


def main():
    base = BaseProduits()
    root = tk.Tk()
    Application(root, base)
    try:
        root.mainloop()
    finally:
        base.fermer()
