# mesprojet

Petits programmes Python avec interface Tkinter.

## Application de gestion de commerce (`application1.py`)

Une application de bureau pour tenir une boutique : produits, caisse, ventes, clients à crédit,
réapprovisionnement et rapports. Tous les montants sont en FCFA.

### Ce qu'elle fait

- **Tableau de bord** : ventes et bénéfice du jour, total des crédits clients, produits à
  réapprovisionner et dernières ventes.
- **Caisse** : on cherche les produits, on les ajoute au panier avec une quantité, on peut faire
  une remise, choisir le client et le mode de paiement (espèces, Wave, Orange Money, Free Money,
  carte bancaire, autre). L'application calcule la monnaie à rendre. À la validation, le stock
  baisse tout seul, et il est impossible de vendre plus que ce qui est en stock.
- **Reçus** : après chaque vente, l'application propose d'imprimer le reçu. Il s'ouvre dans le
  navigateur, au format ticket, avec le nom et l'adresse de la boutique. Pour l'imprimer, cliquer
  sur « Imprimer ». Pour le garder en PDF, choisir « Enregistrer au format PDF » comme imprimante.
  Les reçus sont aussi gardés dans le dossier `recus`.
- **Ventes** : l'historique par période (aujourd'hui, cette semaine, ce mois, cette année, tout),
  avec le chiffre d'affaires, le bénéfice, l'argent encaissé et ce qui est parti à crédit.
  On peut revoir le reçu d'une vente, annuler une vente faite par erreur (les articles reviennent
  en stock) et exporter les ventes en CSV.
- **Clients et crédits** : la liste des clients avec leur téléphone, ce qu'ils ont acheté et ce
  qu'ils doivent encore. Quand un client ne paie qu'une partie, le reste devient une dette à son
  nom. « Enregistrer un remboursement » note ce qu'il rembourse, et « Historique » montre ses achats
  et ses paiements.
- **Entrées de stock** : chaque livraison s'enregistre avec la quantité, le prix d'achat et le
  fournisseur. Le stock augmente et le prix d'achat devient la moyenne entre l'ancien stock et
  le nouveau, pour que le bénéfice soit juste.
- **Produits** : ajouter, modifier, supprimer et rechercher (sans tenir compte des accents) des
  produits avec leur prix de vente, leur prix d'achat et leur stock. La marge de chaque produit
  est affichée. Les produits en stock bas sont en jaune, ceux en rupture en rouge. La liste
  s'exporte en CSV pour Excel.
- **Rapports** : sur la période choisie, chiffre d'affaires, bénéfice, encaissé, crédit,
  les produits les plus vendus et les ventes jour par jour.
- **Paramètres** : le nom, l'adresse, le téléphone et le message de la boutique pour les reçus,
  le seuil d'alerte de stock bas, et un bouton pour **sauvegarder** toute la base dans un fichier
  (par exemple sur une clé USB).

La saisie est vérifiée : prix et montants acceptent `1500`, `1 500` ou `1500,50`, les quantités
sont des nombres entiers, deux produits ou deux clients ne peuvent pas avoir le même nom,
et une vente à crédit demande de choisir le client.

### Comment la lancer

Il faut Python 3.8 ou plus récent, avec Tkinter. Aucune autre installation n'est nécessaire :
`tkinter` et `sqlite3` font partie de Python.

```bash
python application1.py
```

- **Windows et macOS :** Tkinter est inclus avec l'installateur de python.org.
- **Linux (Ubuntu, Debian) :** installer Tkinter si besoin avec `sudo apt install python3-tk`.

Garder le dossier `gestion` à côté de `application1.py` : il contient le code de l'application.

| Fichier | Rôle |
| --- | --- |
| `gestion/base.py` | La base de données : produits, ventes, clients, entrées de stock |
| `gestion/outils.py` | Vérification de la saisie, formats, export CSV |
| `gestion/recu.py` | Les reçus à imprimer |
| `gestion/interface.py` | La fenêtre et le menu |
| `gestion/pages_*.py` | Chaque écran de l'application |

### Lancer les tests

Les tests vérifient la base de données, les ventes, les crédits, les reçus et les exports,
sans ouvrir de fenêtre :

```bash
python -m unittest test_application1.py
```

### La base de données

L'application crée elle-même le fichier `produits.db` au premier lancement, dans le même dossier
que `application1.py`. Ce fichier reste sur votre ordinateur : il n'est pas envoyé sur GitHub
(il est listé dans `.gitignore`, comme le dossier `recus`). Une base créée par une version
précédente est reprise telle quelle : les produits gardent leur stock, et leur prix d'achat
part de 0 jusqu'à ce qu'on le renseigne.

Les données sont sur un seul ordinateur. Pensez à faire une sauvegarde régulière depuis
« Paramètres ».

### Repartir de zéro

Supprimer le fichier `produits.db` efface tous les produits, ventes et clients enregistrés.
