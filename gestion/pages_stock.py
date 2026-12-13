"""Page Entrées de stock : réapprovisionnement avec fournisseur et prix d'achat."""

import tkinter as tk
from tkinter import ttk, messagebox

from .outils import (PERIODES, debut_periode, fcfa, formater_date, formater_prix,
                     lire_entier, lire_montant)


def afficher_entrees(app, id_produit=None):
    base = app.base
    app.ouvrir_page("entrees", "Entrées de stock",
                    "Enregistrez chaque livraison : le stock augmente et le prix d'achat "
                    "moyen se met à jour pour un bénéfice juste.")

    produits = base.lister()
    if not produits:
        ttk.Label(app.contenu, text="Aucun produit enregistré. Ajoutez d'abord un produit.").pack(
            anchor="w")
        ttk.Button(app.contenu, text="Ajouter un produit", style="Accent.TButton",
                   command=lambda: app.aller("ajouter")).pack(anchor="w", pady=(10, 0))
        return
    noms = [p["nom"] for p in produits]
    par_nom = {p["nom"]: p for p in produits}

    carte = ttk.Frame(app.contenu, style="Carte.TFrame", padding=(22, 16))
    carte.pack(fill=tk.X)

    def libelle(texte, rangee, colonne=0):
        ttk.Label(carte, text=texte, style="CarteForm.TLabel").grid(
            row=rangee, column=colonne, sticky="w", padx=(0 if colonne == 0 else 20, 10), pady=5)

    libelle("Produit", 0)
    produit_var = tk.StringVar()
    choix_produit = ttk.Combobox(carte, textvariable=produit_var, values=noms,
                                 state="readonly", width=26)
    choix_produit.grid(row=0, column=1, sticky="w")
    libelle("Quantité reçue", 0, 2)
    quantite = ttk.Entry(carte, width=12)
    quantite.grid(row=0, column=3, sticky="w")

    libelle("Prix d'achat unitaire (FCFA)", 1)
    prix = ttk.Entry(carte, width=14)
    prix.grid(row=1, column=1, sticky="w")
    libelle("Fournisseur", 1, 2)
    fournisseur = ttk.Combobox(carte, values=base.fournisseurs_connus(), width=18)
    fournisseur.grid(row=1, column=3, sticky="w")

    libelle("Note", 2)
    note = ttk.Entry(carte, width=60)
    note.grid(row=2, column=1, columnspan=3, sticky="w")

    detail = ttk.Label(carte, text="", style="CarteTitre.TLabel")
    detail.grid(row=3, column=0, columnspan=4, sticky="w", pady=(6, 0))

    def produit_choisi(*_args):
        p = par_nom.get(produit_var.get())
        if not p:
            return
        texte = f"En stock : {p['quantite']} · prix de vente : {fcfa(p['prix'])}"
        if p["prix_achat"]:
            texte += f" · prix d'achat actuel : {fcfa(p['prix_achat'])}"
            if not prix.get().strip():
                prix.insert(0, f"{p['prix_achat']:g}")
        detail.config(text=texte)

    def enregistrer(_event=None):
        p = par_nom.get(produit_var.get())
        if not p:
            messagebox.showwarning("Saisie incorrecte", "Choisissez un produit.")
            return
        try:
            nombre = lire_entier(quantite.get(), "La quantité reçue", minimum=1, defaut=0)
            prix_achat = lire_montant(prix.get(), "Le prix d'achat")
            base.enregistrer_entree(p["id"], nombre, prix_achat, fournisseur.get(), note.get())
        except ValueError as erreur:
            messagebox.showwarning("Saisie incorrecte", str(erreur))
            return
        messagebox.showinfo("Entrée enregistrée",
                            f"{nombre} « {p['nom']} » ajouté(s) au stock "
                            f"({p['quantite'] + nombre} en stock maintenant).")
        afficher_entrees(app)

    ttk.Button(carte, text="Enregistrer l'entrée", style="Accent.TButton",
               command=enregistrer).grid(row=4, column=0, columnspan=4, sticky="w", pady=(12, 0))
    for champ in (quantite, prix, fournisseur, note):
        champ.bind("<Return>", enregistrer)
    produit_var.trace_add("write", produit_choisi)
    if id_produit:
        p = base.obtenir(id_produit)
        if p:
            produit_var.set(p["nom"])
            quantite.focus_set()

    # ----- Dernières entrées -----
    ligne = ttk.Frame(app.contenu)
    ligne.pack(fill=tk.X, pady=(18, 8))
    ttk.Label(ligne, text="Entrées enregistrées", style="Section.TLabel").pack(side=tk.LEFT)
    periode = tk.StringVar(value="Ce mois")
    ttk.Combobox(ligne, textvariable=periode, values=PERIODES, state="readonly",
                 width=14).pack(side=tk.RIGHT)
    tableau = app.tableau(app.contenu, [
        ("date", "Date", 140, "w"),
        ("produit", "Produit", 200, "w"),
        ("quantite", "Quantité", 80, "center"),
        ("prix", "Prix d'achat", 110, "e"),
        ("total", "Coût total", 120, "e"),
        ("fournisseur", "Fournisseur", 150, "w"),
    ])
    info = ttk.Label(app.contenu, style="SousTitre.TLabel")
    info.pack(anchor="w", pady=(8, 0))

    def remplir(*_args):
        tableau.delete(*tableau.get_children())
        entrees = base.lister_entrees(debut_periode(periode.get()))
        for e in entrees:
            tableau.insert("", tk.END, iid=str(e["id"]), values=(
                formater_date(e["date"]), e["produit"], e["quantite"],
                formater_prix(e["prix_achat_unitaire"]),
                formater_prix(e["prix_achat_unitaire"] * e["quantite"]),
                e["fournisseur"] or "—"))
        cout = sum(e["prix_achat_unitaire"] * e["quantite"] for e in entrees)
        info.config(text=f"{len(entrees)} entrée(s), achats : {fcfa(cout)}" if entrees
                    else "Aucune entrée sur cette période.")

    periode.trace_add("write", remplir)
    remplir()
