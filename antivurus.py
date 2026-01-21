# import os
# import tkinter as tk
# from tkinter import filedialog, messagebox

# # Liste des extensions considérées comme "potentiellement dangereuses"
# SUSPICIOUS_EXTENSIONS = ['.exe', '.bat', '.vbs', '.js', '.scr']

# # Fonction pour scanner les fichiers dans un dossier
# def scan_folder():
#     folder_path = filedialog.askdirectory()
#     if not folder_path:
#        return result_text.delete('1.0', tk.END)
# # Effacer les anciens résultats 
#     result_text.insert(tk.END, f"Analyse du dossier : {folder_path}\n\n")

# suspicious_files = []

# # Parcours de tous les fichiers du dossier
# for root, dirs, files in os.walk(folder_path):
#     for file in files:
#         file_path = os.path.join(root. file)
#         ext = os.path.splitext(file)[1]
#         if ext.lower() in SUSPICIOUS_EXTENSIONS:
#             suspicious_files.append(file_path) 
#             result_text.insert(tk.END, f"[ALERTE] fichier suspect : {file_path}\n")
# if not suspicious_files: 
#     result_text.insert(tk.END, "\n aucun fichier suspect détecté:\n")
# else:
#     result_text.insert(tk.END, f"\n {len(suspicious_files)} fichier(s) suspect(s) détecté(s)_n")
             
# # Création de la fenêtre principale
# fenetre = tk.Tk()
# fenetre.title("Mini Antivirus Python")
# fenetre.geometry("600x400")
# fenetre.configure(bg="#d80909")

# # Titre
# label = tk.Label(fenetre, text="Mini Antivirus - Python", font=("Helvetica",
# 16), bg="#f0f0f0")
# label.pack(pady=10)

# # Bouton de scan
# scan_button = tk.Button(fenetre, text="Scanner un dossier", font=("Helvetica",
# 12), command=scan_folder, bg="#007acc", fg="white")
# scan_button.pack(pady=10)

# # Zone d'affichage des résultats
# result_text = tk.Text(fenetre, wrap=tk.WORD, height=15, width=70)
# result_text.pack(padx=10, pady=10)

# # Lancer l'application
# fenetre.mainloop()


import os
import tkinter as tk
from tkinter import filedialog

# Extensions suspectes
SUSPICIOUS_EXTENSIONS = ['.exe', '.bat', '.vbs', '.js', '.scr']

# Fonction de scan
def scan_folder():
    folder_path = filedialog.askdirectory()
    if not folder_path:
        return

    result_text.delete('1.0', tk.END)
    result_text.insert(tk.END, f"Analyse du dossier : {folder_path}\n\n")

    suspicious_files = []

    for root, dirs, files in os.walk(folder_path):
        for file in files:
            file_path = os.path.join(root, file)
            ext = os.path.splitext(file)[1]
            if ext.lower() in SUSPICIOUS_EXTENSIONS:
                suspicious_files.append(file_path)
                result_text.insert(tk.END, f"[ALERTE] Fichier suspect : {file_path}\n")

    if not suspicious_files:
        result_text.insert(tk.END, "\n Aucun fichier suspect détecté.\n")
    else:
        result_text.insert(tk.END, f"\n {len(suspicious_files)} fichier(s) suspect(s) détecté(s).\n")

# Interface
fenetre = tk.Tk()
fenetre.title("Mini Antivirus")
fenetre.geometry("600x400")
fenetre.configure(bg="#d80909")

tk.Label(fenetre, text="Mini Antivirus - Python", font=("Helvetica", 16), bg="#d80909", fg="white").pack(pady=10)

tk.Button(fenetre, text="Scanner un dossier", command=scan_folder, bg="#007acc", fg="white").pack(pady=10)

result_text = tk.Text(fenetre, wrap=tk.WORD, height=15, width=70)
result_text.pack(padx=10, pady=10)

fenetre.mainloop()