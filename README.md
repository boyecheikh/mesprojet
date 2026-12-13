# mesprojet

Petits programmes Python avec interface Tkinter.

## Application de gestion de produits (`application1.py`)

Une application de bureau pour gérer les produits d'un commerce.

### Ce qu'elle fait

- **Ajouter** un produit avec son nom, son prix en FCFA et sa quantité en stock.
- **Voir la liste** des produits dans un tableau trié par nom.
- **Rechercher** un produit en tapant une partie de son nom : la liste se filtre pendant la saisie.
- **Modifier** un produit : le sélectionner puis cliquer sur « Modifier » (ou double-cliquer dessus).
- **Supprimer** un produit : le sélectionner puis cliquer sur « Supprimer », avec une confirmation.
- **Sauvegarder** automatiquement : les produits sont gardés dans le fichier `produits.db`
  (une base SQLite créée à côté du script), donc ils sont toujours là quand on rouvre l'application.

La saisie est vérifiée : le nom est obligatoire, le prix doit être un nombre positif
(`1500`, `1 500` ou `1500,50` sont acceptés), la quantité un nombre entier positif,
et deux produits ne peuvent pas avoir le même nom.

### Comment la lancer

Il faut Python 3.8 ou plus récent, avec Tkinter. Aucune autre installation n'est nécessaire :
`tkinter` et `sqlite3` font partie de Python.

```bash
python application1.py
```

- **Windows et macOS :** Tkinter est inclus avec l'installateur de python.org.
- **Linux (Ubuntu, Debian) :** installer Tkinter si besoin avec `sudo apt install python3-tk`.

### Lancer les tests

Les tests vérifient la base de données et la validation de la saisie, sans ouvrir de fenêtre :

```bash
python -m unittest test_application1.py
```

### Repartir de zéro

Supprimer le fichier `produits.db` efface tous les produits enregistrés.
