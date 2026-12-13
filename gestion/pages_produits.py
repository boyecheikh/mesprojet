"""Pages Tableau de bord, Produits et Ajouter / modifier un produit."""

import sqlite3
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox, filedialog

from .outils import (debut_periode, exporter_csv, fcfa, formater_date, formater_nombre,
                     formater_prix, statut_stock, valider)


# ================= TABLEAU DE BORD =================
def afficher_accueil(app):
    base = app.base
    entete = app.ouvrir_page("accueil", "Bienvenue dans l'application de gestion !",
                             f"{base.infos_boutique()['nom']} · {date.today():%d/%m/%Y}")
    ttk.Button(entete, text="Nouvelle vente", style="Succes.TButton",
               command=lambda: app.aller("caisse")).place(relx=1.0, rely=0.0, anchor="ne")

    jour = base.resume(debut_periode("Aujourd'hui"))
    stock_bas = base.produits_stock_bas()
    seuil = base.lire_seuil()
    credits = base.total_credits()
    app.cartes_chiffres(app.contenu, [
        ("Ventes du jour", fcfa(jour["chiffre_affaires"]), False),
        ("Bénéfice du jour", fcfa(jour["benefice"]), False),
        ("Crédits clients", fcfa(credits), credits > 0),
        (f"Stock bas (≤ {seuil})", str(len(stock_bas)), bool(stock_bas)),
    ])

    bas = ttk.Frame(app.contenu)
    bas.pack(fill=tk.BOTH, expand=True, pady=(16, 0))
    bas.columnconfigure(0, weight=1, uniform="blocs")
    bas.columnconfigure(1, weight=1, uniform="blocs")

    # Produits à réapprovisionner
    bloc = ttk.Frame(bas, style="Carte.TFrame", padding=(16, 12))
    bloc.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    ttk.Label(bloc, text="Produits à réapprovisionner",
              style="CarteGras.TLabel").pack(anchor="w", pady=(0, 8))
    if not base.compter():
        ttk.Label(bloc, text="Aucun produit enregistré. Commencez par en ajouter un.",
                  style="Carte.TLabel").pack(anchor="w")
        ttk.Button(bloc, text="Ajouter un produit", style="Accent.TButton",
                   command=lambda: app.aller("ajouter")).pack(anchor="w", pady=(10, 0))
    elif not stock_bas:
        ttk.Label(bloc, text="Aucune alerte : tous les produits ont un stock suffisant.",
                  style="CarteSucces.TLabel").pack(anchor="w")
    else:
        for p in stock_bas[:7]:
            etat = statut_stock(p["quantite"], seuil)
            ttk.Label(bloc, text=f"•  {p['nom']} : {p['quantite']} en stock ({etat.lower()})",
                      style="CarteDanger.TLabel" if etat == "Rupture" else "Carte.TLabel"
                      ).pack(anchor="w")
        if len(stock_bas) > 7:
            ttk.Label(bloc, text=f"… et {len(stock_bas) - 7} autre(s).",
                      style="Carte.TLabel").pack(anchor="w")
        ttk.Button(bloc, text="Voir les produits en stock bas", style="Accent.TButton",
                   command=lambda: app.aller("produits", stock_bas=True)
                   ).pack(anchor="w", pady=(10, 0))

    # Dernières ventes
    bloc = ttk.Frame(bas, style="Carte.TFrame", padding=(16, 12))
    bloc.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
    ttk.Label(bloc, text="Dernières ventes", style="CarteGras.TLabel").pack(anchor="w", pady=(0, 8))
    ventes = base.lister_ventes()[:7]
    if not ventes:
        ttk.Label(bloc, text="Aucune vente pour l'instant.", style="Carte.TLabel").pack(anchor="w")
    for v in ventes:
        reste = v["total"] - v["montant_paye"]
        quand = formater_date(v["date"])
        texte = (f"n° {v['id']} · {quand[:5]} {quand[-5:]} · {fcfa(v['total'])}"
                 f" · {v['client'] or 'Client de passage'}")
        if reste > 0.005:
            texte += f" (crédit {formater_prix(reste)})"
        texte = texte.replace(" 000", "\u00a0000")  # ne pas couper un montant en deux
        ttk.Label(bloc, text=texte, style="Carte.TLabel", wraplength=370,
                  justify="left").pack(anchor="w")
    if ventes:
        ttk.Button(bloc, text="Voir toutes les ventes",
                   command=lambda: app.aller("ventes")).pack(anchor="w", pady=(10, 0))


# ================= AJOUTER / MODIFIER =================
def afficher_formulaire(app, id_produit=None):
    """Formulaire d'ajout, ou de modification si id_produit est donné."""
    base = app.base
    produit = base.obtenir(id_produit) if id_produit else None
    if produit:
        app.ouvrir_page("produits", "Modifier un produit", f"Vous modifiez « {produit['nom']} ».")
    else:
        app.ouvrir_page("ajouter", "Ajouter un produit",
                        "Le nom et le prix de vente sont obligatoires. "
                        "Le prix d'achat sert à calculer le bénéfice.")

    carte = ttk.Frame(app.contenu, style="Carte.TFrame", padding=(28, 22))
    carte.pack(anchor="w")

    champs = {}
    libelles = [("nom", "Nom"), ("prix", "Prix de vente (FCFA)"),
                ("prix_achat", "Prix d'achat (FCFA)"), ("quantite", "Quantité en stock")]
    for ligne, (cle, libelle) in enumerate(libelles):
        ttk.Label(carte, text=libelle, style="CarteForm.TLabel").grid(
            row=ligne, column=0, sticky="w", padx=(0, 16), pady=7)
        entree = ttk.Entry(carte, width=34, font=("Helvetica", 12))
        entree.grid(row=ligne, column=1, pady=7)
        champs[cle] = entree

    if produit:
        champs["nom"].insert(0, produit["nom"])
        champs["prix"].insert(0, formater_nombre(produit["prix"]))
        champs["prix_achat"].insert(0, formater_nombre(produit["prix_achat"]))
        champs["quantite"].insert(0, str(produit["quantite"]))
        ttk.Label(carte, text="Pour une livraison, utilisez plutôt « Entrées de stock » : "
                              "le prix d'achat y est mis à jour tout seul.",
                  style="CarteTitre.TLabel", wraplength=420).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(6, 0))
    champs["nom"].focus_set()

    def enregistrer(_event=None):
        try:
            nom, prix, quantite, prix_achat = valider(
                champs["nom"].get(), champs["prix"].get(),
                champs["quantite"].get(), champs["prix_achat"].get())
        except ValueError as erreur:
            messagebox.showwarning("Saisie incorrecte", str(erreur))
            return
        if prix_achat > prix and not messagebox.askyesno(
                "Prix à vérifier",
                "Le prix d'achat est plus élevé que le prix de vente : "
                "ce produit sera vendu à perte. Enregistrer quand même ?"):
            return
        try:
            if produit:
                base.modifier(produit["id"], nom, prix, quantite, prix_achat)
            else:
                base.ajouter(nom, prix, quantite, prix_achat)
        except sqlite3.IntegrityError:
            messagebox.showwarning("Produit existant", f"Un produit nommé '{nom}' existe déjà.")
            return
        if produit:
            messagebox.showinfo("Succès", f"Produit '{nom}' modifié.")
            afficher_produits(app)
        else:
            messagebox.showinfo("Succès", f"Produit '{nom}' ajouté.")
            for entree in champs.values():
                entree.delete(0, tk.END)
            champs["nom"].focus_set()

    for entree in champs.values():
        entree.bind("<Return>", enregistrer)

    boutons = ttk.Frame(carte, style="CarteInterne.TFrame")
    boutons.grid(row=5, column=0, columnspan=2, sticky="w", pady=(16, 0))
    ttk.Button(boutons, text="Enregistrer" if produit else "Ajouter",
               style="Accent.TButton", command=enregistrer).pack(side=tk.LEFT)
    if produit:
        ttk.Button(boutons, text="Annuler",
                   command=lambda: afficher_produits(app)).pack(side=tk.LEFT, padx=(8, 0))


# ================= LISTE DES PRODUITS =================
def afficher_produits(app, stock_bas=False):
    base = app.base
    entete = app.ouvrir_page("produits", "Produits",
                             "Double-cliquez sur un produit pour le modifier.")

    outils = ttk.Frame(app.contenu)
    outils.pack(fill=tk.X, pady=(0, 10))
    ttk.Label(outils, text="Rechercher").pack(side=tk.LEFT)
    recherche = tk.StringVar()
    entree_recherche = ttk.Entry(outils, textvariable=recherche, width=24)
    entree_recherche.pack(side=tk.LEFT, padx=(6, 16))
    filtre_bas = tk.BooleanVar(value=stock_bas)
    ttk.Checkbutton(outils, text="Stock bas uniquement",
                    variable=filtre_bas).pack(side=tk.LEFT, padx=(0, 16))
    ttk.Label(outils, text="Seuil d'alerte").pack(side=tk.LEFT)
    seuil_var = tk.StringVar(value=str(base.lire_seuil()))
    ttk.Spinbox(outils, from_=0, to=100000, width=6,
                textvariable=seuil_var).pack(side=tk.LEFT, padx=(6, 0))

    tableau = app.tableau(app.contenu, [
        ("nom", "Nom", 260, "w"),
        ("prix", "Prix de vente", 120, "e"),
        ("prix_achat", "Prix d'achat", 120, "e"),
        ("marge", "Marge", 100, "e"),
        ("quantite", "Quantité", 90, "center"),
        ("statut", "Statut", 100, "center"),
    ])

    bas = ttk.Frame(app.contenu)
    bas.pack(fill=tk.X, pady=(12, 0))
    info = ttk.Label(bas, style="SousTitre.TLabel")
    info.pack(side=tk.LEFT)

    affiches = []  # produits visibles, réutilisés par l'export

    def remplir(*_args):
        tableau.delete(*tableau.get_children())
        seuil = base.lire_seuil()
        produits = base.lister(recherche.get(), filtre_bas.get())
        affiches[:] = produits
        for p in produits:
            etat = statut_stock(p["quantite"], seuil)
            tag = {"Rupture": "rupture", "Stock bas": "bas"}.get(etat)
            marge = formater_prix(p["prix"] - p["prix_achat"]) if p["prix_achat"] else "—"
            tableau.insert("", tk.END, iid=str(p["id"]), tags=(tag,) if tag else (),
                           values=(p["nom"], formater_prix(p["prix"]),
                                   formater_prix(p["prix_achat"]) if p["prix_achat"] else "—",
                                   marge, p["quantite"], etat))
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
        if seuil >= 0 and seuil != base.lire_seuil():
            base.ecrire_seuil(seuil)
            remplir()

    def modifier(_event=None):
        id_produit = app.selection(tableau, "un produit")
        if id_produit is not None:
            afficher_formulaire(app, id_produit)

    def supprimer():
        id_produit = app.selection(tableau, "un produit")
        if id_produit is None:
            return
        nom = base.obtenir(id_produit)["nom"]
        if messagebox.askyesno("Confirmer",
                               f"Supprimer le produit '{nom}' ?\n"
                               "Les ventes déjà faites restent dans l'historique."):
            base.supprimer(id_produit)
            remplir()
            messagebox.showinfo("Succès", f"Produit '{nom}' supprimé.")

    def exporter():
        if not affiches:
            messagebox.showinfo("Export", "Aucun produit à exporter.")
            return
        chemin = filedialog.asksaveasfilename(
            title="Exporter la liste en CSV", defaultextension=".csv",
            initialfile=f"produits_{date.today():%Y-%m-%d}.csv",
            filetypes=[("Fichier CSV", "*.csv"), ("Tous les fichiers", "*.*")])
        if not chemin:
            return
        try:
            nombre = exporter_csv(chemin, affiches, base.lire_seuil())
        except OSError as erreur:
            messagebox.showerror("Export impossible", f"Le fichier n'a pas pu être écrit.\n{erreur}")
            return
        messagebox.showinfo("Export réussi", f"{nombre} produit(s) exporté(s) dans :\n{chemin}")

    ttk.Button(bas, text="Supprimer", style="Danger.TButton", command=supprimer).pack(side=tk.RIGHT)
    ttk.Button(bas, text="Modifier", style="Accent.TButton",
               command=modifier).pack(side=tk.RIGHT, padx=(0, 8))
    ttk.Button(bas, text="Réapprovisionner",
               command=lambda: app.aller("entrees", id_produit=(
                   int(tableau.selection()[0]) if tableau.selection() else None))
               ).pack(side=tk.RIGHT, padx=(0, 8))
    ttk.Button(entete, text="Exporter en CSV",
               command=exporter).place(relx=1.0, rely=0.0, anchor="ne")

    recherche.trace_add("write", remplir)
    filtre_bas.trace_add("write", remplir)
    seuil_var.trace_add("write", changer_seuil)
    tableau.bind("<Double-1>", modifier)
    remplir()
    entree_recherche.focus_set()
