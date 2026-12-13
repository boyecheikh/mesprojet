"""Application de gestion de commerce : produits, caisse, ventes, clients et stock.

Lancer avec :  python application1.py

Le code est rangé dans le dossier « gestion » :
- base.py          : la base de données (produits, ventes, clients, entrées de stock)
- outils.py        : vérification de la saisie, formats, export CSV
- recu.py          : les reçus à imprimer
- interface.py     : la fenêtre et la navigation
- pages_*.py       : chaque écran de l'application
"""

from gestion.interface import main

if __name__ == "__main__":
    main()
