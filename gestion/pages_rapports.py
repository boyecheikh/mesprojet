"""Pages Rapports (chiffres d'une période) et Paramètres (boutique, alerte, sauvegarde)."""

import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox, filedialog

from .outils import PERIODES, debut_periode, fcfa, formater_prix


# ================= RAPPORTS =================
def afficher_rapports(app, periode="Ce mois"):
    base = app.base
    app.ouvrir_page("rapports", "Rapports",
                    "Le bénéfice compte le prix d'achat de chaque article vendu, moins les remises.")

    outils = ttk.Frame(app.contenu)
    outils.pack(fill=tk.X, pady=(0, 10))
    ttk.Label(outils, text="Période").pack(side=tk.LEFT)
    periode_var = tk.StringVar(value=periode)
    ttk.Combobox(outils, textvariable=periode_var, values=PERIODES, state="readonly",
                 width=16).pack(side=tk.LEFT, padx=(6, 0))

    zone = ttk.Frame(app.contenu)
    zone.pack(expand=True, fill=tk.BOTH)

    def remplir(*_args):
        for widget in zone.winfo_children():
            widget.destroy()
        depuis = debut_periode(periode_var.get())
        chiffres = base.resume(depuis)
        ttk.Label(zone, style="SousTitre.TLabel",
                  text=f"{chiffres['nb_ventes']} vente(s), "
                       f"{chiffres['articles']} article(s) vendu(s)").pack(anchor="w", pady=(0, 8))
        app.cartes_chiffres(zone, [
            ("Chiffre d'affaires", fcfa(chiffres["chiffre_affaires"]), False),
            ("Bénéfice", fcfa(chiffres["benefice"]), chiffres["benefice"] < 0),
            ("Encaissé", fcfa(chiffres["encaisse"]), False),
            ("Laissé à crédit", fcfa(chiffres["credit"]), chiffres["credit"] > 0.005),
        ])

        bas = ttk.Frame(zone)
        bas.pack(expand=True, fill=tk.BOTH, pady=(16, 0))
        bas.columnconfigure(0, weight=3, uniform="rapports")
        bas.columnconfigure(1, weight=2, uniform="rapports")
        bas.rowconfigure(1, weight=1)

        ttk.Label(bas, text="Produits les plus vendus", style="Section.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6))
        cadre = ttk.Frame(bas)
        cadre.grid(row=1, column=0, sticky="nsew", padx=(0, 14))
        meilleurs = app.tableau(cadre, [
            ("nom", "Produit", 180, "w"),
            ("quantite", "Vendus", 70, "center"),
            ("ca", "Chiffre d'affaires", 130, "e"),
            ("benefice", "Bénéfice", 110, "e"),
        ])
        for rang, p in enumerate(base.meilleurs_produits(depuis), start=1):
            meilleurs.insert("", tk.END, iid=str(rang), values=(
                f"{rang}. {p['nom']}", p["quantite"], formater_prix(p["chiffre_affaires"]),
                formater_prix(p["benefice"])))

        ttk.Label(bas, text="Ventes par jour", style="Section.TLabel").grid(
            row=0, column=1, sticky="w", pady=(0, 6))
        cadre = ttk.Frame(bas)
        cadre.grid(row=1, column=1, sticky="nsew")
        jours = app.tableau(cadre, [
            ("jour", "Jour", 110, "w"),
            ("nb", "Ventes", 70, "center"),
            ("total", "Total", 120, "e"),
        ])
        for j in base.ventes_par_jour(depuis):
            annee, mois, jour = j["jour"].split("-")
            jours.insert("", tk.END, iid=j["jour"],
                         values=(f"{jour}/{mois}/{annee}", j["nb"], formater_prix(j["total"])))

    periode_var.trace_add("write", remplir)
    remplir()


# ================= PARAMÈTRES =================
def afficher_parametres(app):
    base = app.base
    app.ouvrir_page("parametres", "Paramètres",
                    "Les informations de la boutique apparaissent en haut de chaque reçu.")

    infos = base.infos_boutique()
    carte = ttk.Frame(app.contenu, style="Carte.TFrame", padding=(24, 18))
    carte.pack(fill=tk.X)
    ttk.Label(carte, text="Boutique", style="CarteGras.TLabel").grid(
        row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
    champs = {}
    for rangee, (cle, libelle) in enumerate([
            ("nom", "Nom de la boutique"), ("adresse", "Adresse"),
            ("telephone", "Téléphone"), ("message", "Message en bas du reçu")], start=1):
        ttk.Label(carte, text=libelle, style="CarteForm.TLabel").grid(
            row=rangee, column=0, sticky="w", padx=(0, 16), pady=5)
        entree = ttk.Entry(carte, width=46)
        entree.insert(0, infos[cle])
        entree.grid(row=rangee, column=1, sticky="w", pady=5)
        champs[cle] = entree

    ttk.Label(carte, text="Alerte de stock bas à partir de", style="CarteForm.TLabel").grid(
        row=5, column=0, sticky="w", padx=(0, 16), pady=5)
    seuil = tk.StringVar(value=str(base.lire_seuil()))
    ttk.Spinbox(carte, from_=0, to=100000, width=8, textvariable=seuil).grid(
        row=5, column=1, sticky="w", pady=5)

    def enregistrer():
        try:
            valeur_seuil = int(seuil.get())
            if valeur_seuil < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Saisie incorrecte",
                                   "Le seuil d'alerte doit être un nombre entier positif.")
            return
        try:
            base.ecrire_infos_boutique(champs["nom"].get(), champs["adresse"].get(),
                                       champs["telephone"].get(), champs["message"].get())
        except ValueError as erreur:
            messagebox.showwarning("Saisie incorrecte", str(erreur))
            return
        base.ecrire_seuil(valeur_seuil)
        app.actualiser_titre()
        messagebox.showinfo("Paramètres", "Paramètres enregistrés.")

    ttk.Button(carte, text="Enregistrer", style="Accent.TButton",
               command=enregistrer).grid(row=6, column=0, columnspan=2, sticky="w", pady=(12, 0))

    # ----- Sauvegarde -----
    carte = ttk.Frame(app.contenu, style="Carte.TFrame", padding=(24, 18))
    carte.pack(fill=tk.X, pady=(16, 0))
    ttk.Label(carte, text="Sauvegarde", style="CarteGras.TLabel").pack(anchor="w")
    ttk.Label(carte, style="Carte.TLabel", wraplength=640, justify="left",
              text="Toutes les données sont dans un seul fichier sur cet ordinateur. "
                   "Faites une copie régulièrement sur une clé USB ou un disque, "
                   "pour ne rien perdre si l'ordinateur tombe en panne.").pack(
        anchor="w", pady=(4, 10))

    def sauvegarder():
        chemin = filedialog.asksaveasfilename(
            title="Enregistrer une copie de la base", defaultextension=".db",
            initialfile=f"sauvegarde_produits_{date.today():%Y-%m-%d}.db",
            filetypes=[("Base de données", "*.db"), ("Tous les fichiers", "*.*")])
        if not chemin:
            return
        try:
            base.sauvegarder(chemin)
        except Exception as erreur:  # disque plein, clé retirée, droits…
            messagebox.showerror("Sauvegarde impossible",
                                 f"La copie n'a pas pu être faite.\n{erreur}")
            return
        messagebox.showinfo("Sauvegarde réussie", f"Copie enregistrée dans :\n{chemin}")

    ttk.Button(carte, text="Sauvegarder maintenant", style="Succes.TButton",
               command=sauvegarder).pack(anchor="w")
