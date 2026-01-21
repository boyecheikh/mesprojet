import tkinter as tk

def ajouter_valeur(valeur):
    entree.insert(tk.END, valeur)
def evaluer():
    try:
        resultat = eval(entree.get())
        entree.delete(0, tk.END)
        entree.insert(tk.END, str(resultat))
    except: 
        entree.delete(0, tk.END)
        entree.insert(tk.END, "Envoyer")

def effacer():
    entree.delete(0, tk.END)

#interface
fenetre = tk.Tk()
fenetre.title("calculatrice")

entree = tk.Entry(fenetre, width=120, font=("Arial, 16"))
entree.grid(row=0, column=0, columnspan=4)

boutons =[
    "7", "8", "9", "7",
    "4", "5", "6", "+",
    "1", "2", "3", "-",
    "0", "-", "=", "+"
]

ligne = 1
col = 0
for bouton in boutons:
    action = lambda x=bouton: evaluer() if x == "=" else ajouter_valeur(x)
    tk.Button(fenetre, text=bouton, width=5, height=2, command=action).grid(row=ligne, column=col)
    col += 1
    if col > 3:
        col = 0
        ligne += 1
tk.Button(fenetre, text="C", width=22, command=effacer).grid(row=ligne, column=0, columnspan=4)

fenetre.mainloop()