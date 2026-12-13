"""Reçus de vente : une page HTML à imprimer ou à enregistrer en PDF.

Le reçu s'ouvre dans le navigateur. Le bouton « Imprimer » (ou Ctrl+P)
permet de l'imprimer, ou de choisir « Enregistrer au format PDF ».
Aucune installation n'est nécessaire.
"""

import html
import os
import webbrowser
from pathlib import Path

from .outils import formater_date, formater_prix

STYLE = """
body { font-family: Arial, Helvetica, sans-serif; color: #111; background: #f4f6fb; }
.recu { width: 76mm; margin: 16px auto; background: #fff; padding: 14px 16px;
        border: 1px solid #ddd; font-size: 13px; }
h1 { font-size: 18px; text-align: center; margin: 0 0 4px; }
.centre { text-align: center; }
.petit { font-size: 11px; color: #444; }
hr { border: none; border-top: 1px dashed #999; margin: 10px 0; }
table { width: 100%; border-collapse: collapse; }
td { padding: 3px 0; vertical-align: top; }
td.droite, th.droite { text-align: right; white-space: nowrap; }
th { text-align: left; font-size: 11px; color: #444; border-bottom: 1px solid #ccc; }
.total td { font-weight: bold; font-size: 15px; padding-top: 6px; }
.bouton { display: block; margin: 12px auto; padding: 8px 18px; font-size: 14px;
          background: #2563eb; color: #fff; border: none; border-radius: 4px; cursor: pointer; }
@media print {
  body { background: #fff; }
  .recu { border: none; margin: 0; width: auto; }
  .bouton { display: none; }
}
"""


def _e(texte):
    return html.escape(str(texte or ""))


def html_recu(vente, lignes, boutique):
    """Construit le reçu d'une vente (lignes venant de BaseProduits)."""
    reste = vente["total"] - vente["montant_paye"]
    lignes_html = "".join(
        f"<tr><td>{_e(l['nom_produit'])}<br><span class='petit'>{l['quantite']} × "
        f"{formater_prix(l['prix_unitaire'])}</span></td>"
        f"<td class='droite'>{formater_prix(l['quantite'] * l['prix_unitaire'])}</td></tr>"
        for l in lignes
    )
    sous_total = sum(l["quantite"] * l["prix_unitaire"] for l in lignes)
    details = []
    if vente["remise"]:
        details.append(("Sous-total", formater_prix(sous_total)))
        details.append(("Remise", "- " + formater_prix(vente["remise"])))
    details_html = "".join(
        f"<tr><td>{_e(a)}</td><td class='droite'>{_e(b)}</td></tr>" for a, b in details
    )
    paiement = [("Payé (" + vente["mode_paiement"] + ")", formater_prix(vente["montant_paye"]))]
    if reste > 0.005:
        paiement.append(("Reste à payer (crédit)", formater_prix(reste)))
    paiement_html = "".join(
        f"<tr><td>{_e(a)}</td><td class='droite'>{_e(b)}</td></tr>" for a, b in paiement
    )
    entete = [f"<h1>{_e(boutique['nom'])}</h1>"]
    for cle in ("adresse", "telephone"):
        if boutique.get(cle):
            prefixe = "Tél. " if cle == "telephone" else ""
            entete.append(f"<div class='centre petit'>{prefixe}{_e(boutique[cle])}</div>")
    client = vente["client"] or "Client de passage"

    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>Reçu n° {vente['id']}</title><style>{STYLE}</style></head>
<body>
<div class="recu">
  {''.join(entete)}
  <hr>
  <div>Reçu n° <b>{vente['id']}</b></div>
  <div>Date : {_e(formater_date(vente['date']))}</div>
  <div>Client : {_e(client)}</div>
  <hr>
  <table>
    <tr><th>Article</th><th class="droite">Montant (FCFA)</th></tr>
    {lignes_html}
  </table>
  <hr>
  <table>
    {details_html}
    <tr class="total"><td>TOTAL</td><td class="droite">{formater_prix(vente['total'])} FCFA</td></tr>
    {paiement_html}
  </table>
  <hr>
  <div class="centre">{_e(boutique.get('message'))}</div>
</div>
<button class="bouton" onclick="window.print()">Imprimer</button>
</body></html>
"""


def enregistrer_recu(vente, lignes, boutique, dossier):
    """Écrit le reçu dans le dossier « recus » et renvoie son chemin."""
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, f"recu_{vente['id']:05d}.html")
    with open(chemin, "w", encoding="utf-8") as fichier:
        fichier.write(html_recu(vente, lignes, boutique))
    return chemin


def ouvrir_recu(chemin):
    """Ouvre le reçu dans le navigateur par défaut."""
    webbrowser.open(Path(chemin).resolve().as_uri())
