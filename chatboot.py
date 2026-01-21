# import tkinter as tk
# from tkinter import scrolledtext
# # fonction qui gere la reponse au chatboot
# def chatbot_response(user_input):
#     user_input = user_input.lower()

#     if "Bonjour" in user_input or "salut" in user_input:
#         return "Bonjour! comment puis-je vous aider aujourd'hui?"
#     elif "merci" in user_input:
#         return "Avec plaisir ! N'hesitez pas si vous avez d'aurtres questions."
#     elif "au revoir" in user_input or "bye" in user_input:
#         return "Au revoir passe une excellent journée."
#     else:
#         return "Desolé je n'est pas compris. Pouvez vous reformuler?"
    
#     #fonction appelée lors du clic du button "envoyer"
#     def send_message():
#         user_input = entry.get()
#         if user_input.strip() == "" :
#             return
#         #Afficher le message de l'utilisateur dans le zone de texte 
#         chat_area.config(state=tk.NORMAL)
#         chat_area.insert(tk.END, "Vous:" + user_input + "\n")
#         chat_area.config(state=tk.DISABLED)
#         chat_area.yview(tk.END)

#         #obtenir la reponse du chat et l'afficher
#         response = chatbot_response(user_input)
#         chat_area.config(state=tk.NORMAL)
#         chat_area.insert(tk.END, "chatbot: " +response +"\n")
#         chat_area.config(state=tk.DISABLED)
#         chat_area.yview(tk.END)

#     #Efface la zone de saisie
#     entry.delete(0, tk.END)

#     #Creation de la fenetre principale
#     root =tk.tk()
#     root.title("chatbot Simple")
#     root.geometry("500*550")
#     root.config(bg="#2c3e50") #couleur de fond bleu foncé

#     #zone de texte defilante pour affiche la conversation
#     root =tk.tk()
#     root.title("chatbot Simple")
#     root.geometry(500*550)
#     root.config(bg="#2c3e50") #couleur de fond bleu foncé

#     #Zone de texte defilante pour affiche la converstion
#     chat_area = scrolledtext.ScrolledText(root, wrap=tk.WORD, state=tk.DISABLED,
#     font=("Helvetica", 12), bg="#34495e", fg="white")
#     chat_area.place(X=20, Y=20, width=460, height=400)

#     # Entre de texte pour l'utilisteur
#     entry = tk.Entry(root,text="Envoyer",font=("Helvetica", 14, "bold"), bg="#e67e22",
#     fg="white", command=send_message)
#     send_Button.place(X=380, Y=100, height=40)

#     # Pour envoyer le message avec la touche "Entre"
#     def enter_pressed(event):
#         send_message()
#     entry.bind("<Return>" , enter_pressed)

#     # Demarrer la boucle principale Tkinter
#     root.mainloop()


import tkinter as tk
from tkinter import scrolledtext

# Fonction de réponse du chatbot
def chatbot_response(user_input):
    user_input = user_input.lower()

    if "bonjour" in user_input or "salut" in user_input:
        return "Bonjour ! Comment puis-je vous aider aujourd'hui ?"
    elif "merci" in user_input:
        return "Avec plaisir ! N'hésitez pas si vous avez d'autres questions."
    elif "au revoir" in user_input or "bye" in user_input:
        return "Au revoir, passez une excellente journée."
    else:
        return "Désolé, je n'ai pas compris. Pouvez-vous reformuler ?"

# Fonction appelée quand on clique sur le bouton "Envoyer"
def send_message():
    user_input = entry.get()
    if user_input.strip() == "":
        return

    # Affiche le message de l'utilisateur
    chat_area.config(state=tk.NORMAL)
    chat_area.insert(tk.END, "Vous : " + user_input + "\n")
    chat_area.config(state=tk.DISABLED)
    chat_area.yview(tk.END)

    # Obtenir la réponse du chatbot
    response = chatbot_response(user_input)
    chat_area.config(state=tk.NORMAL)
    chat_area.insert(tk.END, "Chatbot : " + response + "\n")
    chat_area.config(state=tk.DISABLED)
    chat_area.yview(tk.END)

    entry.delete(0, tk.END)

# Création de la fenêtre principale
root = tk.Tk()
root.title("Chatbot Simple")
root.geometry("500x550")
root.config(bg="#2c3e50")

# Zone de texte défilante
chat_area = scrolledtext.ScrolledText(root, wrap=tk.WORD, state=tk.DISABLED,
                                      font=("Helvetica", 12), bg="#34495e", fg="white")
chat_area.place(x=20, y=20, width=460, height=400)

# Champ de saisie
entry = tk.Entry(root, font=("Helvetica", 14), bg="#ecf0f1", fg="black")
entry.place(x=20, y=440, width=350, height=40)

# Bouton envoyer
send_button = tk.Button(root, text="Envoyer", font=("Helvetica", 12, "bold"),
                        bg="#e67e22", fg="white", command=send_message)
send_button.place(x=380, y=440, width=100, height=40)

# Envoi avec la touche Entrée
def enter_pressed(event):
    send_message()
entry.bind("<Return>", enter_pressed)

# Lancement de l'application
root.mainloop()