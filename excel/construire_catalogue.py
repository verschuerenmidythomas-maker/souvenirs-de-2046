"""
construire_catalogue.py : catalogue Excel des 30 œuvres du musée Souvenirs de 2046.

Entrées : excel/oeuvres.json (extrait de index.html, tableau `rooms`)
          python/out/projections_toutes.csv (données de Noé, branche donnees-python)
Sortie  : excel/Catalogue_Souvenirs_2046.xlsx

Usage : python excel/construire_catalogue.py <dossier_python_de_noe>
"""
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ICI = Path(__file__).resolve().parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ICI.parent / "python"

ROUGE, OR, OR_FONCE, HOLO, MARBRE, CARTEL, ENCRE, LIGNE = "4B1C1E", "B8923A", "7A5C14", "0B7F96", "F3F0EA", "FBFAF6", "1D1A16", "D8D0C3"
HOLO_PALE, OR_PALE = "DDF0F4", "F4ECD8"
T = "Georgia"
fin = Side(style="thin", color=LIGNE)
BORD = Border(left=fin, right=fin, top=fin, bottom=fin)

INSTITUTIONS = {
    "esa.int": "Agence spatiale européenne (ESA)", "science.nasa.gov": "NASA", "nasa.gov": "NASA",
    "eventhorizontelescope.org": "Event Horizon Telescope", "ozone.unep.org": "PNUE (ONU Environnement)",
    "iea.org": "Agence internationale de l'énergie (AIE)", "velib-metropole.fr": "Vélib' Métropole",
    "nobelprize.org": "Fondation Nobel", "wikipedia.org": "Fondation Wikimédia", "ameli.fr": "Assurance maladie",
    "ecologie.gouv.fr": "Ministère de la Transition écologique", "gnu.org": "Projet GNU (FSF)",
    "docs.docker.com": "Docker", "archive.org": "Internet Archive", "europeana.eu": "Europeana (UE)",
    "sdgs.un.org": "Nations unies", "eur-lex.europa.eu": "Union européenne (EUR-Lex)",
}
# Indicateur Our World in Data qui éclaire l'œuvre (contexte chiffré)
LIENS = {
    "Panneau solaire": "solaire", "Vaccins à ARN messager": "enfants", "Télémédecine": "enfants",
    "Wikipédia": "internet", "Archive du Web": "internet", "Logiciel libre": "internet",
    "Patrimoine numérisé": "internet", "Album dans la poche": "internet", "Objectifs de développement durable": "enfants",
}
NOMS_IND = {"internet": "Accès à Internet (% population)", "enfants": "Mortalité des moins de 5 ans (%)",
            "solaire": "Électricité solaire (% électricité)"}


def institution(url):
    if not url:
        return ""
    h = urlparse(url).netloc.replace("www.", "")
    for k, v in INSTITUTIONS.items():
        if h.endswith(k):
            return v
    return h


def entete(ws, ligne, valeurs, larg=None):
    for j, v in enumerate(valeurs, 1):
        c = ws.cell(ligne, j, v)
        c.font = Font(name=T, bold=True, color=MARBRE, size=11)
        c.fill = PatternFill("solid", fgColor=ROUGE)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORD
    ws.row_dimensions[ligne].height = 34
    if larg:
        for j, w in enumerate(larg, 1):
            ws.column_dimensions[get_column_letter(j)].width = w


def bandeau(ws, titre, sous_titre, largeur):
    ws.sheet_view.showGridLines = False
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=largeur)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=largeur)
    c = ws.cell(1, 1, titre)
    c.font = Font(name=T, size=20, color=MARBRE)
    c.fill = PatternFill("solid", fgColor=ROUGE)
    c.alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[1].height = 40
    for j in range(1, largeur + 1):
        ws.cell(1, j).fill = PatternFill("solid", fgColor=ROUGE)
        ws.cell(2, j).fill = PatternFill("solid", fgColor=OR_PALE)
    c = ws.cell(2, 1, sous_titre)
    c.font = Font(name="Segoe UI", size=10, italic=True, color=OR_FONCE)
    c.alignment = Alignment(vertical="center", indent=1, wrap_text=True)
    ws.row_dimensions[2].height = 30


def main():
    salles = json.loads((ICI / "oeuvres.json").read_text(encoding="utf-8"))
    proj = pd.read_csv(SRC / "out" / "projections_toutes.csv", encoding="utf-8-sig")
    wb = Workbook()

    # ---------------- Indicateurs (feuille de données, construite d'abord pour les formules)
    wi = wb.active
    wi.title = "Indicateurs"
    bandeau(wi, "Les chiffres derrière les œuvres", "Archives réelles Our World in Data (or) puis projections de l'équipe (bleu). Une projection n'est pas une donnée.", 11)
    cols = ["Année", "Époque"]
    for k in ["internet", "enfants", "solaire"]:
        cols += ["%s · réel" % NOMS_IND[k], "%s · projection" % NOMS_IND[k], "%s · fourchette" % NOMS_IND[k]]
    entete(wi, 4, cols, [9, 13] + [16, 16, 16] * 3)
    annees = list(range(2006, 2047))
    derniere = int(proj.loc[proj.type == "observe", "annee"].max())
    for i, a in enumerate(annees):
        r = 5 + i
        wi.cell(r, 1, a)
        wi.cell(r, 2, "Archive" if a <= derniere else "Projection")
        for k_i, k in enumerate(["internet", "enfants", "solaire"]):
            row = proj[(proj.serie == k) & (proj.annee == a)].iloc[0]
            c0 = 3 + 3 * k_i
            if row.type == "observe":
                wi.cell(r, c0, float(row.valeur))
                if a == derniere:
                    wi.cell(r, c0 + 1, float(row.valeur))  # raccord des deux courbes
            else:
                wi.cell(r, c0 + 1, float(row.valeur))
                wi.cell(r, c0 + 2, "%.1f – %.1f" % (row.bas, row.haut))
        for j in range(1, 12):
            c = wi.cell(r, j)
            c.border = BORD
            c.font = Font(name="Segoe UI", size=10, color=OR_FONCE if a <= derniere else HOLO)
            c.fill = PatternFill("solid", fgColor=CARTEL if a <= derniere else HOLO_PALE)
            if isinstance(c.value, float):
                c.number_format = "0.0"
            c.alignment = Alignment(horizontal="center")
    wi.freeze_panes = "C5"
    der = 4 + len(annees)
    for k_i, k in enumerate(["internet", "enfants", "solaire"]):
        ch = LineChart()
        ch.title = NOMS_IND[k]
        ch.height, ch.width = 7.5, 15
        ch.add_data(Reference(wi, min_col=3 + 3 * k_i, max_col=4 + 3 * k_i, min_row=4, max_row=der), titles_from_data=True)
        ch.set_categories(Reference(wi, min_col=1, min_row=5, max_row=der))
        s0, s1 = ch.series
        s0.graphicalProperties.line.solidFill = OR
        s0.graphicalProperties.line.width = 38000
        s1.graphicalProperties.line.solidFill = HOLO
        s1.graphicalProperties.line.dashStyle = "dash"
        s1.graphicalProperties.line.width = 28000
        ch.legend.position = "b"
        ch.x_axis.tickLblSkip = 5
        wi.add_chart(ch, "M%d" % (4 + 16 * k_i))

    # ---------------- Catalogue
    ws = wb.create_sheet("Catalogue", 0)
    bandeau(ws, "Souvenirs de 2046 · Catalogue des 30 œuvres",
            "Six salles, trente vitrines. Les œuvres en bleu sont des fictions 2046 signalées comme telles ; les autres sont des réussites réelles et sourcées.", 16)
    titres = ["Inventaire", "Salle", "Nom de la salle", "Thème", "Fragment de mémoire", "Œuvre", "Date affichée",
              "Année de référence", "Nature", "Période", "Cartel", "Institution source", "Lien source",
              "Indicateur lié", "Valeur 2006", "Dernière valeur réelle"]
    entete(ws, 4, titres, [11, 7, 22, 20, 14, 28, 14, 11, 16, 18, 60, 30, 34, 30, 11, 12])
    ws.cell(4, 17, "Projection 2046").font = Font(name=T, bold=True, color=MARBRE)
    ws.cell(4, 17).fill = PatternFill("solid", fgColor=HOLO)
    ws.cell(4, 17).alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.column_dimensions["Q"].width = 12
    r = 5
    for i, s in enumerate(salles):
        for it in s["items"]:
            an = int(it["an"][:4])
            nature = "Fiction 2046" if it["fic"] else "Réussite réelle"
            periode = "Futur imaginé" if it["fic"] else ("Antécédent (avant 2006)" if an < 2006 else "2006-2026")
            vals = [it["inv"].replace("Inv. ", ""), i + 1, s["title"], s["theme"], s["fragment"], it["t"], it["an"], an,
                    nature, periode, it["txt"], institution(it["url"]), it["url"] or ""]
            for j, v in enumerate(vals, 1):
                ws.cell(r, j, v)
            if it["url"]:
                ws.cell(r, 13).hyperlink = it["url"]
                ws.cell(r, 13).font = Font(name="Segoe UI", size=9, color=HOLO, underline="single")
            k = LIENS.get(it["t"])
            if k:
                ws.cell(r, 14, NOMS_IND[k])
                c0 = {"internet": "C", "enfants": "F", "solaire": "I"}[k]
                cp = chr(ord(c0) + 1)
                ws.cell(r, 15, "=INDEX(Indicateurs!%s$5:%s$%d,MATCH(2006,Indicateurs!$A$5:$A$%d,0))" % (c0, c0, der, der))
                ws.cell(r, 16, "=INDEX(Indicateurs!%s$5:%s$%d,MATCH(%d,Indicateurs!$A$5:$A$%d,0))" % (c0, c0, der, derniere, der))
                ws.cell(r, 17, "=INDEX(Indicateurs!%s$5:%s$%d,MATCH(2046,Indicateurs!$A$5:$A$%d,0))" % (cp, cp, der, der))
                for j in (15, 16, 17):
                    ws.cell(r, j).number_format = "0.0"
            r += 1
    fin_cat = r - 1
    for rr in range(5, fin_cat + 1):
        ws.row_dimensions[rr].height = 48
        for j in range(1, 18):
            c = ws.cell(rr, j)
            c.border = BORD
            c.alignment = Alignment(vertical="center", wrap_text=True, horizontal="left" if j in (3, 4, 6, 11, 12, 13, 14) else "center")
            if c.font.color is None or c.font.color.rgb in (None, "FF000000"):
                c.font = Font(name=T if j == 6 else "Segoe UI", size=10, bold=(j == 6), color=ENCRE)
        ws.cell(rr, 17).font = Font(name="Segoe UI", size=10, color=HOLO, bold=True)
    tab = Table(displayName="Catalogue", ref="A4:Q%d" % fin_cat)
    tab.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
    ws.add_table(tab)
    ws.conditional_formatting.add("A5:P%d" % fin_cat, FormulaRule(formula=['$I5="Fiction 2046"'], fill=PatternFill("solid", fgColor=HOLO_PALE), font=Font(color=HOLO)))
    ws.conditional_formatting.add("A5:P%d" % fin_cat, FormulaRule(formula=['$I5="Réussite réelle"'], fill=PatternFill("solid", fgColor=CARTEL)))
    ws.conditional_formatting.add("M5:M%d" % fin_cat, FormulaRule(formula=['AND($I5="Réussite réelle",$M5="")'], fill=PatternFill("solid", fgColor="F6D5D2")))
    ws.freeze_panes = "G5"

    # ---------------- Synthèse par salle (formules vivantes)
    wsy = wb.create_sheet("Synthèse", 1)
    bandeau(wsy, "Synthèse par salle", "Calculée par formules à partir du Catalogue : modifiez une œuvre, la synthèse suit.", 8)
    entete(wsy, 4, ["Salle", "Nom de la salle", "Fragment", "Œuvres", "Réussites réelles", "Fictions 2046", "Réelles sourcées", "Part sourcée"],
           [7, 26, 14, 10, 12, 12, 12, 12])
    rng = "Catalogue!$%s$5:$%s$" + str(fin_cat)
    for i, s in enumerate(salles):
        rr = 5 + i
        wsy.cell(rr, 1, i + 1)
        wsy.cell(rr, 2, s["title"])
        wsy.cell(rr, 3, s["fragment"])
        wsy.cell(rr, 4, "=COUNTIF(%s,A%d)" % (rng % ("B", "B"), rr))
        wsy.cell(rr, 5, '=COUNTIFS(%s,A%d,%s,"Réussite réelle")' % (rng % ("B", "B"), rr, rng % ("I", "I")))
        wsy.cell(rr, 6, '=COUNTIFS(%s,A%d,%s,"Fiction 2046")' % (rng % ("B", "B"), rr, rng % ("I", "I")))
        wsy.cell(rr, 7, '=COUNTIFS(%s,A%d,%s,"Réussite réelle",%s,"<>")' % (rng % ("B", "B"), rr, rng % ("I", "I"), rng % ("M", "M")))
        wsy.cell(rr, 8, "=IFERROR(G%d/E%d,0)" % (rr, rr))
    tot = 5 + len(salles)
    wsy.cell(tot, 2, "Musée entier")
    for j, L in zip(range(4, 8), "DEFG"):
        wsy.cell(tot, j, "=SUM(%s5:%s%d)" % (L, L, tot - 1))
    wsy.cell(tot, 8, "=IFERROR(G%d/E%d,0)" % (tot, tot))
    for rr in range(5, tot + 1):
        for j in range(1, 9):
            c = wsy.cell(rr, j)
            c.border = BORD
            c.font = Font(name=T if j == 2 else "Segoe UI", size=11, bold=(rr == tot))
            c.alignment = Alignment(horizontal="left" if j == 2 else "center", vertical="center")
            if rr == tot:
                c.fill = PatternFill("solid", fgColor=OR_PALE)
        wsy.cell(rr, 8).number_format = "0%"
        wsy.row_dimensions[rr].height = 24
    ch = BarChart()
    ch.type, ch.grouping, ch.overlap = "bar", "stacked", 100
    ch.title = "Réel ou fiction, salle par salle"
    ch.add_data(Reference(wsy, min_col=5, max_col=6, min_row=4, max_row=tot - 1), titles_from_data=True)
    ch.set_categories(Reference(wsy, min_col=2, min_row=5, max_row=tot - 1))
    ch.series[0].graphicalProperties.solidFill = OR
    ch.series[1].graphicalProperties.solidFill = HOLO
    ch.height, ch.width = 8, 16
    ch.legend.position = "b"
    wsy.add_chart(ch, "J4")

    # ---------------- Lisez-moi
    wl = wb.create_sheet("Lisez-moi", 0)
    bandeau(wl, "Souvenirs de 2046 · le registre du musée", "Nuit de l'Info 2026 · École du Numérique by FGES (Lille)", 2)
    wl.column_dimensions["A"].width = 26
    wl.column_dimensions["B"].width = 100
    lignes = [
        ("Ce classeur", "Le registre d'inventaire des 30 œuvres du musée Souvenirs de 2046 et les chiffres Our World in Data qui les éclairent."),
        ("Catalogue", "Une ligne par œuvre : salle, date, nature (réelle ou fiction 2046), cartel, institution source, lien, indicateur chiffré lié."),
        ("Synthèse", "Comptages par salle calculés par formules (NB.SI.ENS) et graphique réel / fiction."),
        ("Indicateurs", "Trois séries mondiales 2006-2046 : accès à Internet, mortalité des moins de 5 ans, électricité solaire. Or = archive réelle, bleu = projection."),
        ("Code couleur", "Or et ivoire : réussite réelle, sourcée. Bleu hologramme : fiction ou projection, jamais présentée comme un fait. Rose : réussite réelle sans lien source (à compléter)."),
        ("Sources", "Our World in Data (CC BY 4.0) ; institutions citées dans chaque cartel. Projections : scripts Python de l'équipe (python/02_projections.py)."),
        ("Site", "https://verschuerenmidythomas-maker.github.io/souvenirs-de-2046/"),
        ("Équipe", "Thomas Verschueren-Midy, Thibault Lancelle, Noé Labbé, Nouhayla Hanfouri"),
    ]
    for i, (a, b) in enumerate(lignes):
        rr = 4 + i
        wl.cell(rr, 1, a).font = Font(name=T, bold=True, size=12, color=ROUGE)
        wl.cell(rr, 2, b).font = Font(name="Segoe UI", size=11, color=ENCRE)
        wl.cell(rr, 2).alignment = Alignment(wrap_text=True, vertical="top")
        wl.cell(rr, 1).alignment = Alignment(vertical="top")
        wl.row_dimensions[rr].height = 36
    wl.cell(10, 2).hyperlink = lignes[6][1]
    wl.cell(10, 2).font = Font(name="Segoe UI", size=11, color=HOLO, underline="single")
    for w in wb.worksheets:
        w.sheet_properties.tabColor = {"Lisez-moi": ROUGE, "Catalogue": OR, "Synthèse": OR_FONCE, "Indicateurs": HOLO}[w.title]
    sortie = ICI / "Catalogue_Souvenirs_2046.xlsx"
    wb.save(sortie)
    print("OK", sortie, fin_cat - 4, "œuvres")


if __name__ == "__main__":
    main()
