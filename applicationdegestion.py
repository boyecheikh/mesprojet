# import tkinter as tk
# from tkinter import ttk, messagebox, filedialog
# from PIL import Image, ImageTk

# #  Fonctions

# produits = []  #liste pour stocker les produits

# def ajouter_produit():
#     nom = entry_nom.get()
#     prix = entry_prix.get()

#     if nom and prix :
#         try: 
#             prix = float(prix)
#             produits.append((nom,prix))
#             messagebox.showinfo("Succès", f"Produit '{nom}' ajouté.")
#             entry_nom.delete(0, tk.END)
#             entry_prix.delete(0, tk.END)
#         except ValueError:
#             messagebox.showerror("Erreur", "Prix invalide.")
#     else:
#         messagebox.showwarning("Attention", "Tous les champs sont obligatoires.")
# def afficher_produits():
#     text_resultats.delete("1.0", tk.END)
#     if produits:
#         for i, (nom,prix) in enumerate(produits, 1):
#             text_resultats.insert(tk.END, f"{i}. {nom} - {prix} FCFA\n")
#     else:
#         text_resultats.insert(tk.END, "Aucun produit enregistré.")

# def enregistrer_dans_fichier():
#     try: 
#         with open("produits.txt", "w") as f:
#             for nom, prix in produits:
#                 f.write(f"{nom},{prix}\n")
#         messagebox.showinfo("Succés", "Produits enrigistre dans le 'produits.txt'.")
#     except:
#         messagebox.showerror("Erreur", "Echec de l'enregistrement.")

# def quitter_app():
#     fenetre.quit()


# # interface

# fenetre = tk.Tk()
# fenetre.title("gestion des peoduits")
# fenetre.geometry("600x500")
# fenetre.configure(bg="#17aa50")


# # Image header

# try: 
#     image = Image.open("foto.jpg")  # ajouter votre image
#     image = image.resize((580, 100))
#     img = ImageTk.PhotoImage(image)
#     label_image = tk.Label(fenetre, image=img)
#     label_image.image = img
#     label_image.pack(pady=10)
# except:
#     pass # ignorer si image non trouver


# # menu 

# menu_bar = tk.Menu(fenetre)
# fenetre.config(menu=menu_bar)

# menu_fichier = tk.Menu(menu_bar, tearoff=0)
# menu_bar.add_cascade(label="Fichier", menu=menu_fichier)
# menu_fichier.add_command(label="Quitter", command=quitter_app)

# menu_aide = tk.Menu(menu_bar, tearoff=0)
# menu_bar.add_cascade(label="Aide", menu=menu_aide)
# menu_aide.add_command(label="A propos", command=lambda: messagebox.showinfo("A propos", "app de gestion des produits.\nCree avec Tknter."))

# # FOrmulaire

# frame_form = tk.Frame(fenetre, bg="#f0f8ff")
# frame_form.pack(pady=10)

# tk.Label(frame_form, text="Nom du produit:", bg="#f0f8ff", font=("Arial , 12")).grid(row=0, column=0, padx=5, pady=5)
# entry_nom = tk.Entry(frame_form, width=30)
# entry_nom.grid(row=0, column=1, padx=5, pady=5)

# tk.Label(frame_form, text="Prix(FC,FA)", bg="#f0f8ff", font=("Arial", 12)).grid(row=1, column=0, padx=5, pady=5)
# entry_prix = tk.Entry(frame_form, width=30)
# entry_prix.grid(row=1, column=1, padx=5, pady=5)

# btn_ajouter = tk.Button(frame_form, text="Ajouter produit", command=ajouter_produit, bg="#00bfff", fg="white", font=("Arial, 12"))
# btn_ajouter.grid(row=2, columnspan=2, pady=10)

# #  afficher

# btn_afficher = tk.Button(fenetre, text="Afficher Produits", command=afficher_produits, bg="#4682b4", fg= "white", font=("Arial, 12"))
# btn_afficher.pack(pady=5)

# text_resultats = tk.Text(fenetre, height=10, width=70)
# text_resultats.pack(pady=10)

# fenetre.mainloop()


import tkinter as tk
from tkinter import ttk, messagebox, filedialog


#  Fonctions

produits = []  # Liste pour stocker les produits
  
def ajouter_produit():
    nom = entry_nom.get()
    prix = entry_prix.get()

    if nom and prix:
        try:
             prix = float(prix)
             produits.append((nom, prix))
             messagebox.showinfo("Succès", f"Produit '{nom}' ajouté.")
             entry_nom.delete(0, tk.END)
             entry_prix.delete(0, tk.END)
        except ValueError:
             messagebox.showerror("Erreur", "Prix invalide.")
    else:
        messagebox.showwarning("Attention", "Tous les champs sont obligatoires.")

def afficher_produits():
    text_resultats.delete("1.0", tk.END)
    if produits:
        for i, (nom, prix) in enumerate(produits, 1):
            text_resultats.insert(tk.END, f"{i}. {nom} - {prix} FCFA\n")
    else:
        text_resultats.insert(tk.END, "Aucun produit enregistré.")

def enregistrer_dans_fichier():
    try:
        with open("produits.txt", "w") as f:
            for nom, prix in produits:
                f.write(f"{nom},{prix}\n")
        messagebox.showinfo("Succès", "Produits enregistrés dans le fichier 'produits.txt'.")
    except:
        messagebox.showerror("Erreur", "Échec de l'enregistrement.")

def quitter_app():
    fenetre.quit()

# Interface
fenetre = tk.Tk()
fenetre.title("Gestion des produits")
fenetre.geometry("600x500")
fenetre.configure(bg="#17aa50")

# Image header

try:
    image = Image.open("foto.jpg")  # ajouter votre image
    image = image.resize((580, 100))
    img = ImageTk.PhotoImage(image)
    label_image = tk.Label(fenetre, image=img)
    label_image.image = img
    label_image.pack(pady=10)
except:
    pass  # ignorer si image non trouvée
# Menu

menu_bar = tk.Menu(fenetre)
fenetre.config(menu=menu_bar)

menu_fichier = tk.Menu(menu_bar, tearoff=0)
menu_bar.add_cascade(label="Fichier", menu=menu_fichier)
menu_fichier.add_command(label="Quitter", command=quitter_app)

menu_prix = tk.Menu(menu_bar, tearoff=0)
menu_bar.add_cascade(label="Prix", menu=menu_prix)
menu_prix.add_command(label="Quantite", command=quitter_app)

menu_produits = tk.Menu(menu_bar, tearoff=0)
menu_bar.add_cascade(label="Produits", menu=menu_produits)
menu_produits.add_command(label="achats", command=quitter_app)

menu_aide = tk.Menu(menu_bar, tearoff=0)
menu_bar.add_cascade(label="Aide", menu=menu_aide)
menu_aide.add_command(label="À propos", command=lambda: messagebox.showinfo("À propos", "App de gestion des produits.\nCréée avec Tkinter."))


# Formulaire
frame_form = tk.Frame(fenetre, bg="#f0f8ff")
frame_form.pack(pady=10)

tk.Label(frame_form, text="Nom du produit :", bg="#f0f8ff", font=("Arial", 12)).grid(row=0, column=0, padx=5, pady=5)
entry_nom = tk.Entry(frame_form, width=30)
entry_nom.grid(row=0, column=1, padx=5, pady=5)

tk.Label(frame_form, text="Prix (FCFA) :", bg="#f0f8ff", font=("Arial", 12)).grid(row=1, column=0, padx=5, pady=5)
entry_prix = tk.Entry(frame_form, width=30)
entry_prix.grid(row=1, column=1, padx=5, pady=5)

btn_ajouter = tk.Button(frame_form, text="Ajouter produit", command=ajouter_produit, bg="#00bfff", fg="white", font=("Arial", 12))
btn_ajouter.grid(row=2, columnspan=2, pady=10)

# Bouton afficher
btn_afficher = tk.Button(fenetre, text="Afficher les produits", command=afficher_produits, bg="#4682b4", fg="white", font=("Arial", 12))
btn_afficher.pack(pady=5)

text_resultats = tk.Text(fenetre, height=10, width=70)
text_resultats.pack(pady=10)

# footer

fenetre.mainloop()