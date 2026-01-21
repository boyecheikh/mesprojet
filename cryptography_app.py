import tkinter as tk
from tkinter import filedialog, messagebox
from cryptography.fernet import Fernet
import hashlib
import base64
import os

#conction pour generer un clé depuis un mot de passe
def generate_key(password):
    hash_pass = hashlib.sha256(password.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(hash_pass[:32]))

# fonction de chiffrement
def encrypt_file():
    filepath = filedialog.askopenfilename()
    if not filepath:
        return
    
    password = password_entry.get()
    if not password:
        messagebox.showwarning("Erreur", "Entrez un mot de passe")
        return
    
    key = generate_key(password)
    with open(filepath, 'rb') as file:
        data = file.read()

    encrypt_data = key.encrypt(data)

    output_path = filepath + ".encrypted"
    with open (output_path, 'wb') as file :
        file.write(encrypt_data)
    
    messagebox.showinfo("Succés", f"fichier chiffré: {output_path}")


# fonction dechiffrement
def decrypt_file():
    filepath = filedialog.askopenfilename(filetypes=[("fiches chiffrés", "*.encrypted")])
    if not filepath:
        return
    
    password = password_entry.get()
    if not password:
        messagebox.showwarning("Erreur", "Entrez un mot de passe")
        return
    
    key = generate_key(password)

    try:
        with open(filepath, 'rb') as file:
            encrypted_data = file.read()

        decrypted_data = key.decrypt(encrypted_data)

        output_path = filepath.replace(".encrypted", ".decrypted")
        with open(output_path, 'wb') as file:
           file.write(decrypted_data)

        messagebox.showinfo("Succés", f"fichier dechiffrés: {output_path}")

    except Exception as e:
        messagebox.showerror("Erreur", f"Echec du dechiffrement: {str(e)}")

# interface graphique
root = tk.Tk()
root.title("sécurite de données - chiffrement")

root.geometry("400x250")
root.config(bg="#72c426")

tk.Label(root, text="Mot de passe pour le dechoiffrement:", bg="#f0f0f0").pack(pady=10)
password_entry = tk.Entry(root, show="*", width=40)
password_entry.pack(pady=5)

tk.Button(root, text="chiffre un fichier", command=encrypt_file, bg="green", fg="white").pack(pady=10)
tk.Button(root, text="dechiffre un fichier", command=decrypt_file, bg="blue", fg="white").pack(pady=10)

tk.Label(root, text="Par IFMET Dakar", font=("Arial", 8), bg="#f0f0f0").pack(side="bottom", pady=5)

root.mainloop()
          