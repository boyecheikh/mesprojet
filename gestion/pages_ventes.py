"""Pages Caisse (nouvelle vente) et Historique des ventes."""

import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox, filedialog

from .base import MODES_PAIEMENT
from .outils import (PERIODES, debut_periode, exporter_ventes_csv, fcfa, formater_date,
                     formater_prix, lire_entier, lire_montant)
from .recu import enregistrer_recu, ouvrir_recu

CLIENT_DE_PASSAGE = "Client de passage"


def imprimer_recu(app, id_vente):
    """Écrit le reçu de la vente et l'ouvre dans le navigateur (imprimer ou PDF)."""
    vente = app.base.obtenir_vente(id_vente)
    if vente is None:
        return None
    try:
        chemin = enregistrer_recu(vente, app.base.lignes_vente(id_vente),
                                  app.base.infos_boutique(), app.dossier_recus)
    except OSError as erreur:
        messagebox.showerror("Reçu impossible", f"Le reçu n'a pas pu être écrit.\n{erreur}")
        return None
    ouvrir_recu(chemin)
    return chemin


# ================= CAISSE =================
def afficher_caisse(app):
    base = app.base
    app.ouvrir_page("caisse", "Caisse",
                    "Choisissez les produits, puis validez la vente : le stock baisse tout seul.")

    corps = ttk.Frame(app.contenu)
    corps.pack(expand=True, fill=tk.BOTH)
    corps.columnconfigure(0, weight=5, uniform="caisse")
    corps.columnconfigure(1, weight=6, uniform="caisse")
    corps.rowconfigure(0, weight=1)

    # ----- Colonne gauche : choix des produits -----
    gauche = ttk.Frame(corps)
    gauche.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
    ligne_recherche = ttk.Frame(gauche)
    ligne_recherche.pack(fill=tk.X, pady=(0, 8))
    ttk.Label(ligne_recherche, text="Produit").pack(side=tk.LEFT)
    recherche = tk.StringVar()
    entree_recherche = ttk.Entry(ligne_recherche, textvariable=recherche)
    entree_recherche.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))

    produits = app.tableau(gauche, [
        ("nom", "Nom", 170, "w"),
        ("prix", "Prix", 90, "e"),
        ("stock", "Stock", 60, "center"),
    ])

    ajout = ttk.Frame(gauche)
    ajout.pack(fill=tk.X, pady=(8, 0))
    ttk.Label(ajout, text="Quantité").pack(side=tk.LEFT)
    quantite_var = tk.StringVar(value="1")
    entree_quantite = ttk.Spinbox(ajout, from_=1, to=100000, width=6, textvariable=quantite_var)
    entree_quantite.pack(side=tk.LEFT, padx=(6, 10))
    bouton_ajout = ttk.Button(ajout, text="Ajouter au panier", style="Accent.TButton")
    bouton_ajout.pack(side=tk.LEFT)

    # ----- Colonne droite : panier et paiement -----
    droite = ttk.Frame(corps, style="Carte.TFrame", padding=(16, 12))
    droite.grid(row=0, column=1, sticky="nsew")
    ttk.Label(droite, text="Panier", style="CarteGras.TLabel").pack(anchor="w", pady=(0, 6))
    panier_vue = app.tableau(droite, [
        ("nom", "Produit", 170, "w"),
        ("quantite", "Qté", 50, "center"),
        ("prix", "Prix", 90, "e"),
        ("total", "Total", 100, "e"),
    ], hauteur=6)

    ligne = ttk.Frame(droite, style="CarteInterne.TFrame")
    ligne.pack(fill=tk.X, pady=(6, 8))
    ttk.Button(ligne, text="Retirer", command=lambda: retirer()).pack(side=tk.LEFT)
    ttk.Button(ligne, text="Vider le panier",
               command=lambda: vider()).pack(side=tk.LEFT, padx=(8, 0))

    formulaire = ttk.Frame(droite, style="CarteInterne.TFrame")
    formulaire.pack(fill=tk.X)
    formulaire.columnconfigure(1, weight=1)

    def libelle(texte, rangee):
        ttk.Label(formulaire, text=texte, style="Carte.TLabel").grid(
            row=rangee, column=0, sticky="w", pady=3, padx=(0, 10))

    libelle("Remise (FCFA)", 0)
    remise_var = tk.StringVar(value="0")
    ttk.Entry(formulaire, textvariable=remise_var, width=14).grid(row=0, column=1, sticky="w")

    libelle("Client", 1)
    clients = base.lister_clients()
    noms_clients = [CLIENT_DE_PASSAGE] + [c["nom"] for c in clients]
    ids_clients = {c["nom"]: c["id"] for c in clients}
    client_var = tk.StringVar(value=CLIENT_DE_PASSAGE)
    ligne_client = ttk.Frame(formulaire, style="CarteInterne.TFrame")
    ligne_client.grid(row=1, column=1, sticky="w")
    ttk.Combobox(ligne_client, textvariable=client_var, values=noms_clients,
                 state="readonly", width=16).pack(side=tk.LEFT)
    ttk.Button(ligne_client, text="Nouveau", padding=(6, 2),
               command=lambda: nouveau_client()).pack(side=tk.LEFT, padx=(8, 0))

    libelle("Paiement", 2)
    mode_var = tk.StringVar(value=MODES_PAIEMENT[0])
    ttk.Combobox(formulaire, textvariable=mode_var, values=MODES_PAIEMENT,
                 state="readonly", width=24).grid(row=2, column=1, sticky="w")

    libelle("Montant reçu (FCFA)", 3)
    paye_var = tk.StringVar()
    ttk.Entry(formulaire, textvariable=paye_var, width=14).grid(row=3, column=1, sticky="w")
    ttk.Label(formulaire, text="Laissez vide si le client paie tout.",
              style="CarteTitre.TLabel").grid(row=4, column=1, sticky="w")

    total_label = ttk.Label(droite, text="Total : 0 FCFA", style="Total.TLabel")
    total_label.pack(anchor="w", pady=(10, 0))
    info_label = ttk.Label(droite, text="", style="Carte.TLabel")
    info_label.pack(anchor="w")
    ttk.Button(droite, text="Valider la vente", style="Succes.TButton",
               command=lambda: valider_vente()).pack(anchor="e", pady=(8, 0))

    panier = []  # éléments : {"id", "nom", "prix", "quantite"}
    stock_actuel = {}

    def remplir_produits(*_args):
        produits.delete(*produits.get_children())
        stock_actuel.clear()
        seuil = base.lire_seuil()
        for p in base.lister(recherche.get()):
            dans_panier = sum(e["quantite"] for e in panier if e["id"] == p["id"])
            reste = p["quantite"] - dans_panier
            stock_actuel[p["id"]] = p
            tag = "rupture" if reste <= 0 else ("bas" if reste <= seuil else "")
            produits.insert("", tk.END, iid=str(p["id"]), tags=(tag,) if tag else (),
                            values=(p["nom"], formater_prix(p["prix"]), reste))

    def lire_recu():
        """Montant donné par le client, ou None si le champ est vide (il paie tout)."""
        if not paye_var.get().strip():
            return None
        return lire_montant(paye_var.get(), "Le montant reçu")

    def montants():
        """(sous-total, remise, total) ; remise lue sans erreur bloquante."""
        sous_total = sum(e["prix"] * e["quantite"] for e in panier)
        try:
            remise = lire_montant(remise_var.get() or "0", "La remise")
        except ValueError:
            remise = 0
        return sous_total, remise, max(sous_total - remise, 0)

    def actualiser(*_args):
        panier_vue.delete(*panier_vue.get_children())
        for index, e in enumerate(panier):
            panier_vue.insert("", tk.END, iid=str(index),
                              values=(e["nom"], e["quantite"], formater_prix(e["prix"]),
                                      formater_prix(e["prix"] * e["quantite"])))
        sous_total, remise, total = montants()
        total_label.config(text=f"Total : {fcfa(total)}")
        texte = ""
        if remise:
            texte = f"Articles : {fcfa(sous_total)}, remise : {fcfa(remise)}. "
        try:
            recu = lire_recu()
        except ValueError:
            recu = None
        if panier and recu is not None:
            if recu >= total:
                texte += f"Monnaie à rendre : {fcfa(recu - total)}"
            else:
                texte += f"Reste à crédit : {fcfa(total - recu)}"
        info_label.config(text=texte)

    def ajouter_au_panier(_event=None):
        choix = produits.selection()
        if not choix:
            messagebox.showinfo("Sélection", "Sélectionnez d'abord un produit dans la liste.")
            return
        p = stock_actuel[int(choix[0])]
        try:
            quantite = lire_entier(quantite_var.get(), "La quantité", minimum=1, defaut=1)
        except ValueError as erreur:
            messagebox.showwarning("Saisie incorrecte", str(erreur))
            return
        deja = sum(e["quantite"] for e in panier if e["id"] == p["id"])
        if deja + quantite > p["quantite"]:
            messagebox.showwarning(
                "Stock insuffisant",
                f"Il reste {p['quantite'] - deja} « {p['nom']} » en stock.")
            return
        for e in panier:
            if e["id"] == p["id"]:
                e["quantite"] += quantite
                break
        else:
            panier.append({"id": p["id"], "nom": p["nom"], "prix": p["prix"],
                           "quantite": quantite})
        quantite_var.set("1")
        remplir_produits()
        actualiser()
        entree_recherche.focus_set()

    def retirer():
        choix = panier_vue.selection()
        if not choix:
            messagebox.showinfo("Sélection", "Sélectionnez d'abord un article du panier.")
            return
        del panier[int(choix[0])]
        remplir_produits()
        actualiser()

    def vider():
        panier.clear()
        remise_var.set("0")
        paye_var.set("")
        client_var.set(CLIENT_DE_PASSAGE)
        remplir_produits()
        actualiser()

    def nouveau_client():
        fenetre = fiche_client(app, titre="Nouveau client")
        app.root.wait_window(fenetre)
        if fenetre.resultat:
            nom = base.obtenir_client(fenetre.resultat)["nom"]
            ids_clients[nom] = fenetre.resultat
            noms_clients.append(nom)
            for enfant in ligne_client.winfo_children():
                if isinstance(enfant, ttk.Combobox):
                    enfant.config(values=noms_clients)
            client_var.set(nom)

    def valider_vente():
        if not panier:
            messagebox.showinfo("Panier vide", "Ajoutez au moins un produit au panier.")
            return
        try:
            remise = lire_montant(remise_var.get() or "0", "La remise")
            recu = lire_recu()
        except ValueError as erreur:
            messagebox.showwarning("Saisie incorrecte", str(erreur))
            return
        _sous_total, _remise, total = montants()
        id_client = ids_clients.get(client_var.get())
        if recu is not None and recu < total - 0.005:
            if id_client is None:
                messagebox.showwarning(
                    "Client à choisir",
                    "Le client ne paie pas tout. Choisissez le client qui doit le reste, "
                    "ou ajoutez-le avec le bouton « Nouveau ».")
                return
            if not messagebox.askyesno(
                    "Vente à crédit",
                    f"{client_var.get()} paie {fcfa(recu)} et doit encore "
                    f"{fcfa(total - recu)}. Enregistrer la vente ?"):
                return
        try:
            id_vente = base.enregistrer_vente(
                [(e["id"], e["quantite"]) for e in panier], client_id=id_client,
                montant_paye=recu, mode_paiement=mode_var.get(), remise=remise)
        except ValueError as erreur:
            messagebox.showwarning("Vente impossible", str(erreur))
            remplir_produits()
            return
        message = f"Vente n° {id_vente} enregistrée : {fcfa(total)}."
        if recu is not None and recu > total:
            message += f"\nMonnaie à rendre : {fcfa(recu - total)}."
        if messagebox.askyesno("Vente enregistrée", message + "\n\nImprimer le reçu ?"):
            imprimer_recu(app, id_vente)
        vider()

    recherche.trace_add("write", remplir_produits)
    remise_var.trace_add("write", actualiser)
    paye_var.trace_add("write", actualiser)
    bouton_ajout.config(command=ajouter_au_panier)
    produits.bind("<Double-1>", ajouter_au_panier)
    entree_quantite.bind("<Return>", ajouter_au_panier)
    entree_recherche.bind("<Return>", ajouter_au_panier)
    remplir_produits()
    actualiser()
    entree_recherche.focus_set()


def fiche_client(app, titre, client=None):
    """Petite fenêtre pour ajouter ou modifier un client.

    Après fermeture, fenetre.resultat vaut l'identifiant du client, ou None."""
    base = app.base
    fenetre = tk.Toplevel(app.root)
    fenetre.title(titre)
    fenetre.configure(bg=app.couleurs["carte"])
    fenetre.transient(app.root)
    fenetre.resizable(False, False)
    fenetre.resultat = None
    cadre = ttk.Frame(fenetre, style="CarteInterne.TFrame", padding=20)
    cadre.pack()
    ttk.Label(cadre, text="Nom", style="CarteForm.TLabel").grid(row=0, column=0, sticky="w", pady=5)
    nom = ttk.Entry(cadre, width=30)
    nom.grid(row=0, column=1, pady=5, padx=(10, 0))
    ttk.Label(cadre, text="Téléphone", style="CarteForm.TLabel").grid(
        row=1, column=0, sticky="w", pady=5)
    telephone = ttk.Entry(cadre, width=30)
    telephone.grid(row=1, column=1, pady=5, padx=(10, 0))
    if client:
        nom.insert(0, client["nom"])
        telephone.insert(0, client["telephone"])

    def enregistrer(_event=None):
        try:
            if client:
                base.modifier_client(client["id"], nom.get(), telephone.get())
                fenetre.resultat = client["id"]
            else:
                fenetre.resultat = base.ajouter_client(nom.get(), telephone.get())
        except ValueError as erreur:
            messagebox.showwarning("Saisie incorrecte", str(erreur), parent=fenetre)
            return
        fenetre.destroy()

    boutons = ttk.Frame(cadre, style="CarteInterne.TFrame")
    boutons.grid(row=2, column=0, columnspan=2, sticky="e", pady=(12, 0))
    ttk.Button(boutons, text="Annuler", command=fenetre.destroy).pack(side=tk.RIGHT)
    ttk.Button(boutons, text="Enregistrer", style="Accent.TButton",
               command=enregistrer).pack(side=tk.RIGHT, padx=(0, 8))
    nom.bind("<Return>", enregistrer)
    telephone.bind("<Return>", enregistrer)
    nom.focus_set()
    fenetre.grab_set()
    return fenetre


# ================= HISTORIQUE DES VENTES =================
def afficher_ventes(app, periode="Aujourd'hui"):
    base = app.base
    entete = app.ouvrir_page("ventes", "Ventes",
                             "Double-cliquez sur une vente pour voir et imprimer son reçu.")

    outils = ttk.Frame(app.contenu)
    outils.pack(fill=tk.X, pady=(0, 10))
    ttk.Label(outils, text="Période").pack(side=tk.LEFT)
    periode_var = tk.StringVar(value=periode)
    ttk.Combobox(outils, textvariable=periode_var, values=PERIODES, state="readonly",
                 width=16).pack(side=tk.LEFT, padx=(6, 0))

    cartes = ttk.Frame(app.contenu)
    cartes.pack(fill=tk.X, pady=(0, 12))

    tableau = app.tableau(app.contenu, [
        ("id", "N°", 45, "center"),
        ("date", "Date", 130, "w"),
        ("client", "Client", 150, "w"),
        ("articles", "Articles", 65, "center"),
        ("paiement", "Paiement", 105, "w"),
        ("total", "Total", 95, "e"),
        ("reste", "À crédit", 85, "e"),
        ("benefice", "Bénéfice", 90, "e"),
    ])
    ventes_affichees = []

    bas = ttk.Frame(app.contenu)
    bas.pack(fill=tk.X, pady=(12, 0))
    info = ttk.Label(bas, style="SousTitre.TLabel")
    info.pack(side=tk.LEFT)

    def remplir(*_args):
        for widget in cartes.winfo_children():
            widget.destroy()
        depuis = debut_periode(periode_var.get())
        chiffres = base.resume(depuis)
        app.cartes_chiffres(cartes, [
            ("Chiffre d'affaires", fcfa(chiffres["chiffre_affaires"]), False),
            ("Bénéfice", fcfa(chiffres["benefice"]), chiffres["benefice"] < 0),
            ("Encaissé", fcfa(chiffres["encaisse"]), False),
            ("Laissé à crédit", fcfa(chiffres["credit"]), chiffres["credit"] > 0.005),
        ])
        tableau.delete(*tableau.get_children())
        ventes = base.lister_ventes(depuis)
        ventes_affichees[:] = ventes
        for v in ventes:
            reste = v["total"] - v["montant_paye"]
            tableau.insert("", tk.END, iid=str(v["id"]),
                           tags=("bas",) if reste > 0.005 else (),
                           values=(v["id"], formater_date(v["date"]),
                                   v["client"] or CLIENT_DE_PASSAGE, v["nb_articles"],
                                   v["mode_paiement"], formater_prix(v["total"]),
                                   formater_prix(reste) if reste > 0.005 else "—",
                                   formater_prix(v["benefice"])))
        info.config(text=f"{len(ventes)} vente(s), {chiffres['articles']} article(s) vendu(s)"
                    if ventes else "Aucune vente sur cette période.")

    def voir_recu(_event=None):
        id_vente = app.selection(tableau, "une vente")
        if id_vente is not None:
            imprimer_recu(app, id_vente)

    def annuler():
        id_vente = app.selection(tableau, "une vente")
        if id_vente is None:
            return
        vente = base.obtenir_vente(id_vente)
        if messagebox.askyesno(
                "Annuler la vente",
                f"Annuler la vente n° {id_vente} ({fcfa(vente['total'])}) ?\n"
                "Les articles reviennent en stock et la vente disparaît des chiffres. "
                "Cette action ne peut pas être défaite."):
            base.annuler_vente(id_vente)
            remplir()
            messagebox.showinfo("Vente annulée", f"La vente n° {id_vente} a été annulée.")

    def exporter():
        if not ventes_affichees:
            messagebox.showinfo("Export", "Aucune vente à exporter.")
            return
        chemin = filedialog.asksaveasfilename(
            title="Exporter les ventes en CSV", defaultextension=".csv",
            initialfile=f"ventes_{date.today():%Y-%m-%d}.csv",
            filetypes=[("Fichier CSV", "*.csv"), ("Tous les fichiers", "*.*")])
        if not chemin:
            return
        try:
            nombre = exporter_ventes_csv(chemin, ventes_affichees)
        except OSError as erreur:
            messagebox.showerror("Export impossible", f"Le fichier n'a pas pu être écrit.\n{erreur}")
            return
        messagebox.showinfo("Export réussi", f"{nombre} vente(s) exportée(s) dans :\n{chemin}")

    ttk.Button(bas, text="Annuler la vente", style="Danger.TButton",
               command=annuler).pack(side=tk.RIGHT)
    ttk.Button(bas, text="Voir le reçu", style="Accent.TButton",
               command=voir_recu).pack(side=tk.RIGHT, padx=(0, 8))
    ttk.Button(entete, text="Exporter en CSV",
               command=exporter).place(relx=1.0, rely=0.0, anchor="ne")

    periode_var.trace_add("write", remplir)
    tableau.bind("<Double-1>", voir_recu)
    remplir()
