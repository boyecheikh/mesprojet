from tkinter import *
from tkinter import messagebox
#from PIL import Image, ImageTk



# Liste des produits (dictionnaire simulant une BDD)
produits = []

# Création de la fenêtre principale
root = Tk()
root.title("Application de Gestion de Produits")
root.geometry("800x600")
root.config(bg="#ce3a20") # Couleur de fond

# --------- FONCTIONS ---------
def afficher_accueil(): 
    effacer_contenu()
    Label(contenu, text="Bienvenue dans l'application de gestion !",
font=("Helvetica", 20), bg="#1deb3f", fg="darkblue").pack(pady=20)
    Label(contenu, text="Notre Application de gestion de Commerce!",
font=("Helvetica", 25), bg="#f3f027", fg="darkblue").pack(pady=20)
    # try:
    #     image = Image.open("RETOUCHE.png") # Remplacez par le nom de votre image
    #     image = image.resize((200, 200))
    #     photo = ImageTk.PhotoImage(image)
    #     label_img = Label(contenu, image=photo, bg="#1a7cd1")
    #     label_img.image = photo
    #     label_img.pack(pady=10)
    # except:
    #     Label(contenu, text="Image non trouvée.", bg="#1e77c5", fg="red").pack()

def ajouter_produit():
    effacer_contenu()
    def ajouter():
        nom = entry_nom.get()
        prix = entry_prix.get()
        if nom and prix:
            produits.append({"nom": nom, "prix": prix})
            messagebox.showinfo("Succès", f"Produit '{nom}' ajouté.")
            entry_nom.delete(0, END)
            entry_prix.delete(0, END)
        else:
            messagebox.showwarning("Erreur", "Tous les champs sont requis.")
    Label(contenu, text="Ajouter un produit", font=("Helvetica", 18),
bg="#f0f8ff").pack(pady=10)
    Label(contenu, text="Nom :", bg="#f0f8ff").pack()
    entry_nom = Entry(contenu)
    entry_nom.pack()
    Label(contenu, text="Prix :", bg="#f0f8ff").pack()
    entry_prix = Entry(contenu)
    entry_prix.pack()
    Button(contenu, text="Ajouter", bg="green", fg="white",
command=ajouter).pack(pady=10)
def supprimer_produit():
    effacer_contenu()
    def supprimer():
        nom = entry_nom.get()
        for p in produits:
            if p["nom"] == nom:
                produits.remove(p)
                messagebox.showinfo("Succès", f"Produit '{nom}' supprimé.")
                entry_nom.delete(0, END)
                return
        messagebox.showwarning("Erreur", f"Produit '{nom}' non trouvé.")
    Label(contenu, text="Supprimer un produit", font=("Helvetica", 18),
bg="#f0f8ff").pack(pady=10)
    Label(contenu, text="Nom du produit :", bg="#f0f8ff").pack()
    entry_nom = Entry(contenu)
    entry_nom.pack()

    Button(contenu, text="Supprimer", bg="red", fg="white",
command=supprimer).pack(pady=10)
def afficher_produits():
    effacer_contenu()
    Label(contenu, text="Liste des produits", font=("Helvetica", 18),
bg="#f0f8ff").pack(pady=10)
    if not produits:
        Label(contenu, text="Aucun produit disponible.", bg="#f0f8ff",
fg="gray").pack()
        return
    for p in produits:
        Label(contenu, text=f"Nom : {p['nom']} | Prix : {p['prix']} FCFA",
bg="#052a4b", fg="black").pack()
        
# --------- FONCTION POUR EFFACER LE CONTENU ---------
def effacer_contenu():
    for widget in contenu.winfo_children():
        widget.destroy()

# --------- MENU ---------
menu = Frame(root, bg="lightblue")
menu.pack(side=TOP, fill=X)
Button(menu, text="Accueil", bg="blue", fg="white", command=afficher_accueil,
width=20).pack(side=LEFT)
Button(menu, text="Ajouter Produit", bg="green", fg="white",
command=ajouter_produit, width=20).pack(side=LEFT)
Button(menu, text="Supprimer Produit", bg="orange", fg="white",
command=supprimer_produit, width=20).pack(side=LEFT)
Button(menu, text="Afficher Produits", bg="purple", fg="white",
command=afficher_produits, width=20).pack(side=LEFT)

# --------- ZONE DE CONTENU ---------
contenu = Frame(root, bg="#0b3152")
contenu.pack(expand=True, fill=BOTH)

# --------- FOOTER ---------
footer = Label(root, text="© 2025 - Application de Gestion - Mbaye",
bg="lightgray", fg="black")
footer.pack(side=BOTTOM, fill=X)

# --------- LANCEMENT ---------
afficher_accueil()
root.mainloop()