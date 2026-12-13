"""Page Clients et crédits : fiches clients, dettes et remboursements."""

import tkinter as tk
from tkinter import ttk, messagebox

from .outils import fcfa, formater_date, formater_prix
from .pages_ventes import fiche_client


def afficher_clients(app, dette_seulement=False):
    base = app.base
    entete = app.ouvrir_page("clients", "Clients et crédits",
                             "Les lignes en rouge sont les clients qui doivent encore de l'argent.")

    total = base.total_credits()
    app.cartes_chiffres(app.contenu, [
        ("Clients enregistrés", str(len(base.lister_clients())), False),
        ("Total des crédits à récupérer", fcfa(total), total > 0.005),
    ])

    outils = ttk.Frame(app.contenu)
    outils.pack(fill=tk.X, pady=(14, 10))
    ttk.Label(outils, text="Rechercher").pack(side=tk.LEFT)
    recherche = tk.StringVar()
    entree = ttk.Entry(outils, textvariable=recherche, width=24)
    entree.pack(side=tk.LEFT, padx=(6, 16))
    filtre = tk.BooleanVar(value=dette_seulement)
    ttk.Checkbutton(outils, text="Seulement ceux qui doivent",
                    variable=filtre).pack(side=tk.LEFT)

    tableau = app.tableau(app.contenu, [
        ("nom", "Nom", 220, "w"),
        ("telephone", "Téléphone", 140, "w"),
        ("achats", "Total des achats", 140, "e"),
        ("dette", "Doit encore", 130, "e"),
    ])

    bas = ttk.Frame(app.contenu)
    bas.pack(fill=tk.X, pady=(12, 0))
    info = ttk.Label(bas, style="SousTitre.TLabel")
    info.pack(side=tk.LEFT)

    def remplir(*_args):
        tableau.delete(*tableau.get_children())
        clients = base.lister_clients(recherche.get(), filtre.get())
        for c in clients:
            doit = c["dette"] > 0.005
            tableau.insert("", tk.END, iid=str(c["id"]), tags=("rupture",) if doit else (),
                           values=(c["nom"], c["telephone"] or "—",
                                   formater_prix(c["total_achats"]),
                                   formater_prix(c["dette"]) if doit else "—"))
        info.config(text=f"{len(clients)} client(s) affiché(s)" if clients
                    else "Aucun client ne correspond." if recherche.get().strip() or filtre.get()
                    else "Aucun client enregistré.")

    def relancer():
        afficher_clients(app, filtre.get())

    def ajouter():
        fenetre = fiche_client(app, "Nouveau client")
        app.root.wait_window(fenetre)
        if fenetre.resultat:
            relancer()

    def modifier(_event=None):
        id_client = app.selection(tableau, "un client")
        if id_client is None:
            return
        fenetre = fiche_client(app, "Modifier le client", base.obtenir_client(id_client))
        app.root.wait_window(fenetre)
        if fenetre.resultat:
            relancer()

    def supprimer():
        id_client = app.selection(tableau, "un client")
        if id_client is None:
            return
        nom = base.obtenir_client(id_client)["nom"]
        if not messagebox.askyesno("Confirmer", f"Supprimer le client '{nom}' ?"):
            return
        try:
            base.supprimer_client(id_client)
        except ValueError as erreur:
            messagebox.showwarning("Suppression impossible", str(erreur))
            return
        relancer()

    def rembourser():
        id_client = app.selection(tableau, "un client")
        if id_client is None:
            return
        client = base.obtenir_client(id_client)
        if client["dette"] <= 0.005:
            messagebox.showinfo("Rien à payer", f"{client['nom']} ne doit rien.")
            return
        montant = app.demander_montant(
            "Remboursement",
            f"{client['nom']} doit {fcfa(client['dette'])}.\nMontant payé aujourd'hui (FCFA) :",
            maximum=client["dette"])
        if montant is None:
            return
        try:
            base.enregistrer_remboursement(id_client, montant)
        except ValueError as erreur:
            messagebox.showwarning("Remboursement impossible", str(erreur))
            return
        reste = base.dette_client(id_client)
        messagebox.showinfo("Remboursement enregistré",
                            f"{fcfa(montant)} reçu de {client['nom']}.\n"
                            + (f"Il reste {fcfa(reste)} à payer." if reste > 0.005
                               else "Sa dette est réglée."))
        relancer()

    def historique():
        id_client = app.selection(tableau, "un client")
        if id_client is not None:
            fenetre_historique(app, id_client)

    ttk.Button(bas, text="Supprimer", style="Danger.TButton", command=supprimer).pack(side=tk.RIGHT)
    ttk.Button(bas, text="Modifier", command=modifier).pack(side=tk.RIGHT, padx=(0, 8))
    ttk.Button(bas, text="Historique", command=historique).pack(side=tk.RIGHT, padx=(0, 8))
    ttk.Button(bas, text="Enregistrer un remboursement", style="Succes.TButton",
               command=rembourser).pack(side=tk.RIGHT, padx=(0, 8))
    ttk.Button(entete, text="Nouveau client", style="Accent.TButton",
               command=ajouter).place(relx=1.0, rely=0.0, anchor="ne")

    recherche.trace_add("write", remplir)
    filtre.trace_add("write", remplir)
    tableau.bind("<Double-1>", lambda _e: historique())
    remplir()
    entree.focus_set()


def fenetre_historique(app, id_client):
    """Achats et remboursements d'un client."""
    client = app.base.obtenir_client(id_client)
    fenetre = tk.Toplevel(app.root)
    fenetre.title(f"Historique : {client['nom']}")
    fenetre.geometry("640x420")
    fenetre.configure(bg=app.couleurs["fond"])
    fenetre.transient(app.root)
    cadre = ttk.Frame(fenetre, padding=16)
    cadre.pack(expand=True, fill=tk.BOTH)
    ttk.Label(cadre, text=client["nom"], style="Section.TLabel").pack(anchor="w")
    dette = client["dette"]
    ttk.Label(cadre, style="SousTitre.TLabel",
              text=(f"Doit encore {fcfa(dette)}" if dette > 0.005 else "Ne doit rien")
              + (f" · Téléphone : {client['telephone']}" if client["telephone"] else "")
              ).pack(anchor="w", pady=(2, 10))
    tableau = app.tableau(cadre, [
        ("date", "Date", 140, "w"),
        ("libelle", "Opération", 200, "w"),
        ("montant", "Montant", 110, "e"),
        ("paye", "Payé", 110, "e"),
    ])
    for index, ligne in enumerate(app.base.historique_client(id_client)):
        tableau.insert("", tk.END, iid=str(index), values=(
            formater_date(ligne["date"]), ligne["libelle"],
            formater_prix(ligne["montant"]) if ligne["montant"] is not None else "—",
            formater_prix(ligne["paye"])))
    ttk.Button(cadre, text="Fermer", command=fenetre.destroy).pack(anchor="e", pady=(10, 0))
    return fenetre
