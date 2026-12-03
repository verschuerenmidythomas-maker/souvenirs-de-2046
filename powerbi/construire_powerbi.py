"""
construire_powerbi.py : génère le tableau de bord Power BI « Salle des données »
du musée Souvenirs de 2046, au format projet Power BI (PBIP, texte), à partir
des sorties Python de Noé (python/out et python/data/raw, branche donnees-python).

Usage :
    python construire_powerbi.py <dossier_python_de_noe>

Sorties (dans le dossier de ce script) :
    donnees/*.csv                      tables propres, prêtes pour Power BI ou Excel
    donnees/Salle_des_donnees.xlsx     les mêmes tables, une feuille par table
    SalleDesDonnees.pbip               à ouvrir dans Power BI Desktop
    SalleDesDonnees.SemanticModel/     modèle (tables, relations, mesures DAX)
    SalleDesDonnees.Report/            4 pages de rapport + thème « musée »

Les données sont embarquées dans le modèle (Power Query, base64) : le projet
s'ouvre hors ligne, sans chemin de fichier à modifier. Cliquer « Actualiser ».
"""
import base64
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ICI = Path(__file__).resolve().parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ICI.parent / "python"
OUT_CSV = ICI / "donnees"
NOM = "SalleDesDonnees"

# ---------------------------------------------------------------- palette musée
OR = "#B8923A"        # archives réelles (or du site)
OR_FONCE = "#7A5C14"
HOLO = "#0B7F96"      # projections 2046 (bleu hologramme du site)
HOLO_CLAIR = "#7CC7D6"
ROUGE = "#4B1C1E"     # murs des salles
ENCRE = "#1D1A16"
MARBRE = "#F3F0EA"
CARTEL = "#FBFAF6"
LIGNE = "#D8D0C3"
OK = "#1E6B3F"
KO = "#A3271F"

# ---------------------------------------------------------------- 1. données
INDICATEURS = [
    {
        "IndicateurId": "internet", "Ordre": 1,
        "Nom": "Accès à Internet",
        "Salle": "Salle du Lien",
        "Unite": "% de la population mondiale",
        "UniteCourte": "%",
        "Sens": "hausse",
        "Lecture": "Plus c'est haut, mieux c'est",
        "Source": "Our World in Data, d'après l'UIT (ITU)",
        "URL": "https://ourworldindata.org/grapher/share-of-individuals-using-the-internet",
        "Modele": "Logistique (courbe en S vers un plafond)",
        "Scenarios": "5 scénarios : fenêtre 6, 10 ou 14 ans ; plafond 90, 95 ou 100 %",
    },
    {
        "IndicateurId": "enfants", "Ordre": 2,
        "Nom": "Mortalité des moins de 5 ans",
        "Salle": "Salle de la Vie",
        "Unite": "% des enfants nés vivants",
        "UniteCourte": "%",
        "Sens": "baisse",
        "Lecture": "Plus c'est bas, mieux c'est",
        "Source": "Our World in Data, d'après l'IGME des Nations unies",
        "URL": "https://ourworldindata.org/grapher/child-mortality-igme",
        "Modele": "Décroissance exponentielle",
        "Scenarios": "3 scénarios : fenêtre 6, 10 ou 14 ans",
    },
    {
        "IndicateurId": "solaire", "Ordre": 3,
        "Nom": "Électricité solaire",
        "Salle": "Salle de la Lumière",
        "Unite": "% de l'électricité mondiale",
        "UniteCourte": "%",
        "Sens": "hausse",
        "Lecture": "Plus c'est haut, mieux c'est",
        "Source": "Our World in Data, d'après Ember et l'Energy Institute",
        "URL": "https://ourworldindata.org/grapher/share-electricity-solar",
        "Modele": "Logistique (courbe en S vers un plafond)",
        "Scenarios": "5 scénarios : fenêtre 6, 10 ou 14 ans ; plafond 30, 50 ou 70 %",
    },
]


def lire(nom):
    return pd.read_csv(SRC / "out" / nom, encoding="utf-8-sig")


def construire_tables():
    proj_json = json.loads((SRC / "out" / "projections.json").read_text(encoding="utf-8"))
    ind = pd.DataFrame(INDICATEURS)
    ind["Hypothese"] = ind["IndicateurId"].map(lambda i: proj_json[i]["methode"])

    # Faits : réel 2006-2023 + projection 2024-2046 (format long)
    f = lire("projections_toutes.csv")
    f = f.rename(columns={"serie": "IndicateurId", "annee": "Annee", "valeur": "Valeur", "bas": "Bas", "haut": "Haut"})
    f["Type"] = f["type"].map({"observe": "Réel", "projection": "Projection"})
    f["Statut"] = f["Type"].map({
        "Réel": "Archive réelle (Our World in Data)",
        "Projection": "Projection 2046 (calcul de l'équipe, pas une donnée)",
    })
    faits = f[["IndicateurId", "Annee", "Type", "Statut", "Valeur", "Bas", "Haut"]]

    # Calendrier 2006-2046
    derniere = int(faits.loc[faits.Type == "Réel", "Annee"].max())
    cal = pd.DataFrame({"Annee": range(2006, 2047)})
    cal["Epoque"] = cal["Annee"].map(lambda a: "Archives 2006-%d" % derniere if a <= derniere else "Futur %d-2046" % (derniere + 1))
    cal["Decennie"] = cal["Annee"].map(lambda a: "%ds" % (a // 10 * 10))
    cal["EstReel"] = cal["Annee"] <= derniere

    # Atlas : valeur par pays, 2006 et dernière année disponible (données brutes OWID)
    lignes = []
    for i in INDICATEURS:
        brut = pd.read_csv(SRC / "data" / "raw" / ("%s_brut.csv" % i["IndicateurId"]))
        col = brut.columns[3]
        b = brut[brut["Code"].notna() & ~brut["Code"].astype(str).str.startswith("OWID") & (brut["Code"].astype(str).str.len() == 3)]
        b = b[b["Year"] >= 2006].dropna(subset=[col])
        for (pays, code), g in b.groupby(["Entity", "Code"]):
            g = g.sort_values("Year")
            recent = g.iloc[-1]
            v06 = g.loc[g.Year == 2006, col]
            if recent["Year"] < 2018:
                continue
            lignes.append({
                "IndicateurId": i["IndicateurId"], "Pays": pays, "CodeISO3": code,
                "Valeur2006": round(float(v06.iloc[0]), 3) if len(v06) else None,
                "AnneeRecente": int(recent["Year"]),
                "ValeurRecente": round(float(recent[col]), 3),
            })
    pays = pd.DataFrame(lignes)

    # Cabinet du Data Detective
    bt = lire("backtest.csv").rename(columns={
        "serie": "IndicateurId", "coupure": "AnneeCoupure", "annees_testees": "AnneesTestees",
        "erreur_moyenne_pts": "ErreurMoyennePts", "erreur_moyenne_pct": "ErreurMoyennePct",
        "couverture_fourchette_pct": "CouverturePct", "erreur_finale_pct": "ErreurFinalePct",
        "fiabilite": "Fiabilite"})
    bt["Coupure"] = "Entraîné jusqu'à " + bt["AnneeCoupure"].astype(str)
    an = lire("anomalies.csv").rename(columns={
        "serie": "IndicateurId", "anomalie": "Anomalie", "description": "Description",
        "moyenne_propre": "MoyennePropre", "moyenne_avant": "MoyenneAvant", "ecart_avant_pct": "EcartAvantPct",
        "moyenne_apres": "MoyenneApres", "ecart_apres_pct": "EcartApresPct", "regle": "Regle"})
    ct = lire("controles.csv").rename(columns={"serie": "IndicateurId", "controle": "Controle", "resultat": "Resultat"})
    jr = lire("journal_decisions.csv").rename(columns={"serie": "IndicateurId", "decision": "Decision", "detail": "Detail"})
    jr.insert(0, "Etape", range(1, len(jr) + 1))

    return {
        "Indicateurs": ind, "Faits": faits, "Calendrier": cal, "Pays": pays,
        "Backtest": bt, "Anomalies": an, "Controles": ct, "Journal": jr,
    }


# ---------------------------------------------------------------- 2. modèle sémantique (TMSL)
TYPES = {"int64": "Int64.Type", "double": "type number", "string": "type text", "boolean": "type logical"}


def dtype(s):
    if s.dtype == bool:
        return "boolean"
    if pd.api.types.is_integer_dtype(s):
        return "int64"
    if pd.api.types.is_float_dtype(s):
        return "double"
    return "string"


def m_embarque(df):
    """Expression Power Query qui reconstruit la table à partir d'un JSON en base64."""
    recs = json.loads(df.to_json(orient="records", force_ascii=False))
    b64 = base64.b64encode(json.dumps(recs, ensure_ascii=False).encode("utf-8")).decode("ascii")
    types = ", ".join('{"%s", %s}' % (c, TYPES[dtype(df[c])]) for c in df.columns)
    noms = ", ".join('"%s"' % c for c in df.columns)
    return [
        "let",
        "    // Données embarquées (générées par construire_powerbi.py depuis les sorties Python)",
        '    Source = Json.Document(Binary.FromText("%s", BinaryEncoding.Base64), 65001),' % b64,
        "    Table = Table.FromRecords(Source, {%s}, MissingField.UseNull)," % noms,
        "    Types = Table.TransformColumnTypes(Table, {%s})" % types,
        "in",
        "    Types",
    ]


FORMATS = {"Valeur": "0.0", "Bas": "0.0", "Haut": "0.0", "Valeur2006": "0.0", "ValeurRecente": "0.0"}
DESCRIPTIONS = {
    "Faits": "Une ligne par indicateur et par année. Type = Réel (Our World in Data, 2006-2023) ou Projection (calcul de l'équipe, 2024-2046).",
    "Indicateurs": "Les trois réussites exposées : source, unité, sens de lecture, modèle et hypothèse de projection.",
    "Calendrier": "Années 2006 à 2046, avec l'époque (archives réelles ou futur projeté).",
    "Pays": "Valeur par pays en 2006 et à la dernière année disponible (données brutes Our World in Data).",
    "Backtest": "Test de la méthode de projection : on entraîne jusqu'à une année de coupure et on compare au réel connu.",
    "Anomalies": "Anomalies injectées volontairement (doublon, valeur manquante, valeur négative) et effet de la correction.",
    "Controles": "Contrôles automatiques de qualité passés sur chaque série.",
    "Journal": "Journal des décisions de traitement, dans l'ordre.",
}
CACHEES = {"IndicateurId", "Ordre", "EstReel", "AnneeCoupure", "Etape", "UniteCourte"}

MESURES = [
    # (nom, expression, format, dossier, description)
    ("Dernière année réelle", 'CALCULATE ( MAX ( Faits[Annee] ), Faits[Type] = "Réel", REMOVEFILTERS ( Calendrier ) )',
     "0", "Repères", "Dernière année observée (au-delà, tout est projection)."),
    ("Réel", 'CALCULATE ( SUM ( Faits[Valeur] ), Faits[Type] = "Réel" )',
     "0.0", "Courbes", "Valeur observée (archives Our World in Data)."),
    ("Projection", 'VAR a = MAX ( Calendrier[Annee] )\nVAR d = [Dernière année réelle]\nRETURN\n    IF ( a = d, [Réel], IF ( a > d, CALCULATE ( SUM ( Faits[Valeur] ), Faits[Type] = "Projection" ) ) )',
     "0.0", "Courbes", "Scénario central de projection ; repart de la dernière valeur réelle pour que les courbes se touchent."),
    ("Fourchette basse", 'VAR a = MAX ( Calendrier[Annee] )\nVAR d = [Dernière année réelle]\nRETURN\n    IF ( a = d, [Réel], IF ( a > d, CALCULATE ( SUM ( Faits[Bas] ), Faits[Type] = "Projection" ) ) )',
     "0.0", "Courbes", "Minimum de tous les scénarios testés."),
    ("Fourchette haute", 'VAR a = MAX ( Calendrier[Annee] )\nVAR d = [Dernière année réelle]\nRETURN\n    IF ( a = d, [Réel], IF ( a > d, CALCULATE ( SUM ( Faits[Haut] ), Faits[Type] = "Projection" ) ) )',
     "0.0", "Courbes", "Maximum de tous les scénarios testés."),
    ("Valeur 2006", 'CALCULATE ( [Réel], Calendrier[Annee] = 2006 )', "0.0", "Repères", "Point de départ du musée."),
    ("Valeur réelle récente", 'VAR d = [Dernière année réelle]\nRETURN CALCULATE ( [Réel], Calendrier[Annee] = d )',
     "0.0", "Repères", "Dernière valeur observée."),
    ("Projection 2046", 'CALCULATE ( SUM ( Faits[Valeur] ), Faits[Type] = "Projection", Calendrier[Annee] = 2046 )',
     "0.0", "Repères", "Scénario central en 2046 (calcul, pas une donnée)."),
    ("Bas 2046", 'CALCULATE ( SUM ( Faits[Bas] ), Faits[Type] = "Projection", Calendrier[Annee] = 2046 )', "0.0", "Repères", ""),
    ("Haut 2046", 'CALCULATE ( SUM ( Faits[Haut] ), Faits[Type] = "Projection", Calendrier[Annee] = 2046 )', "0.0", "Repères", ""),
    ("Largeur d'incertitude 2046", '[Haut 2046] - [Bas 2046]', "0.0", "Data Detective",
     "Écart entre le scénario le plus haut et le plus bas en 2046 : plus c'est large, moins on sait."),
    ("Progrès réel (points)", '[Valeur réelle récente] - [Valeur 2006]', "+0.0;-0.0;0", "Progrès", ""),
    ("Progrès réel (%)", 'DIVIDE ( [Valeur réelle récente] - [Valeur 2006], [Valeur 2006] )', "+0%;-0%;0%", "Progrès", ""),
    ("Progrès dans le bon sens", 'VAR s = IF ( SELECTEDVALUE ( Indicateurs[Sens] ) = "baisse", -1, 1 )\nRETURN s * [Progrès réel (%)]',
     "+0%;-0%;0%", "Progrès", "Positif = réussite, quel que soit le sens de l'indicateur (la mortalité doit baisser)."),
    ("Titre de salle", 'IF ( HASONEVALUE ( Indicateurs[Nom] ), SELECTEDVALUE ( Indicateurs[Salle] ) & " · " & SELECTEDVALUE ( Indicateurs[Nom] ), "Choisissez une salle à gauche" )',
     None, "Textes", ""),
    ("Cartel", 'IF (\n    HASONEVALUE ( Indicateurs[Nom] ),\n    VAR u = SELECTEDVALUE ( Indicateurs[Unite] )\n    VAR d = [Dernière année réelle]\n    RETURN\n        "En 2006 : " & FORMAT ( [Valeur 2006], "0.0" ) & " " & u & ". En " & d & " : " & FORMAT ( [Valeur réelle récente], "0.0" ) & " (archive réelle). "\n            & "En 2046, si la tendance se poursuit : " & FORMAT ( [Projection 2046], "0.0" ) & ", entre " & FORMAT ( [Bas 2046], "0.0" ) & " et " & FORMAT ( [Haut 2046], "0.0" ) & " selon le scénario (projection, pas une donnée).",\n    "Sélectionnez une seule salle pour lire son cartel."\n)',
     None, "Textes", "Phrase de cartel lue par ORA, la guide du musée."),
    ("Hypothèse", 'SELECTEDVALUE ( Indicateurs[Hypothese], "Une hypothèse par salle : sélectionnez-en une." )', None, "Textes", ""),
    ("Sens de lecture", 'SELECTEDVALUE ( Indicateurs[Lecture], "" ) & " · Source : " & SELECTEDVALUE ( Indicateurs[Source], "Our World in Data" )', None, "Textes", ""),
    ("Erreur moyenne du backtest (%)", 'DIVIDE ( AVERAGE ( Backtest[ErreurMoyennePct] ), 100 )', "0.0%", "Data Detective",
     "Erreur moyenne de la méthode quand on la teste sur des années déjà connues."),
    ("Couverture de la fourchette (%)", 'DIVIDE ( AVERAGE ( Backtest[CouverturePct] ), 100 )', "0%", "Data Detective",
     "Part des années réelles tombées dans la fourchette prévue."),
    ("Verdict de fiabilité", 'VAR c = [Couverture de la fourchette (%)]\nRETURN\n    SWITCH ( TRUE (), ISBLANK ( c ), "-", c >= 0.75, "Bonne", c >= 0.5, "Moyenne", "Faible : à lire comme un scénario, pas une prévision" )',
     None, "Data Detective", "Même règle que python/03_data_detective.py : réel dans la fourchette ≥ 75 % = bonne, 50 à 75 % = moyenne, sinon faible."),
    ("Contrôles réussis", 'DIVIDE ( CALCULATE ( COUNTROWS ( Controles ), Controles[Resultat] = "OK" ), COUNTROWS ( Controles ) )', "0%", "Data Detective", ""),
    ("Nombre de pays", 'DISTINCTCOUNT ( Pays[CodeISO3] )', "0", "Atlas", ""),
    ("Valeur du pays", 'SUM ( Pays[ValeurRecente] )', "0.0", "Atlas", "Dernière valeur disponible pour le pays."),
    ("Valeur du pays en 2006", 'SUM ( Pays[Valeur2006] )', "0.0", "Atlas", ""),
    ("Moyenne des pays", 'AVERAGE ( Pays[ValeurRecente] )', "0.0", "Atlas", "Moyenne simple (non pondérée par la population)."),
]


def construire_modele(tables):
    tmsl_tables = []
    for nom, df in tables.items():
        cols = []
        for c in df.columns:
            t = dtype(df[c])
            col = {"name": c, "dataType": t, "sourceColumn": c, "summarizeBy": "none"}
            if c in FORMATS:
                col["formatString"] = FORMATS[c]
            if c in CACHEES and nom != "Calendrier" or (nom == "Calendrier" and c == "EstReel"):
                col["isHidden"] = True
            if c == "Annee":
                col["formatString"] = "0"
            cols.append(col)
        tmsl_tables.append({
            "name": nom,
            "description": DESCRIPTIONS.get(nom, ""),
            "columns": cols,
            "partitions": [{"name": nom, "mode": "import", "source": {"type": "m", "expression": m_embarque(df)}}],
        })
    # tri des noms d'indicateurs selon l'ordre de visite
    for t in tmsl_tables:
        if t["name"] == "Indicateurs":
            for c in t["columns"]:
                if c["name"] in ("Nom", "Salle"):
                    c["sortByColumn"] = "Ordre"
        if t["name"] == "Backtest":
            for c in t["columns"]:
                if c["name"] == "Coupure":
                    c["sortByColumn"] = "AnneeCoupure"

    mesures = []
    for nom, expr, fmt, dossier, desc in MESURES:
        m = {"name": nom, "expression": expr.split("\n"), "displayFolder": dossier}
        if fmt:
            m["formatString"] = fmt
        if desc:
            m["description"] = desc
        mesures.append(m)
    tmsl_tables.insert(0, {
        "name": "Mesures",
        "description": "Toutes les mesures DAX du tableau de bord.",
        "columns": [{"name": "Cle", "dataType": "int64", "sourceColumn": "Cle", "isHidden": True, "summarizeBy": "none"}],
        "measures": mesures,
        "partitions": [{"name": "Mesures", "mode": "import", "source": {"type": "m", "expression": [
            "let", "    Source = #table(type table [Cle = Int64.Type], {{1}})", "in", "    Source"]}}],
    })

    rel = []
    for t in ["Faits", "Pays", "Backtest", "Anomalies", "Controles", "Journal"]:
        rel.append({"name": "%s_Indicateurs" % t, "fromTable": t, "fromColumn": "IndicateurId",
                    "toTable": "Indicateurs", "toColumn": "IndicateurId"})
    rel.append({"name": "Faits_Calendrier", "fromTable": "Faits", "fromColumn": "Annee",
                "toTable": "Calendrier", "toColumn": "Annee"})

    return {
        "compatibilityLevel": 1567,
        "model": {
            "culture": "fr-FR",
            "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "fr-FR",
            "tables": tmsl_tables,
            "relationships": rel,
            "annotations": [
                {"name": "PBI_QueryOrder", "value": json.dumps([t["name"] for t in tmsl_tables])},
                {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"},
                {"name": "PBIDesktopVersion", "value": "2.137.0.0"},
            ],
        },
    }


# ---------------------------------------------------------------- 3. rapport (PBIR)
SCH = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"


def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = "%sD" % v
    else:
        s = "'%s'" % str(v).replace("'", "''")
    return {"expr": {"Literal": {"Value": s}}}


def couleur(c):
    return {"solid": {"color": lit(c)}}


def col(table, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop}}


def mes(prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "Mesures"}}, "Property": prop}}


def proj(champ, nom_affiche=None):
    k = "Column" if "Column" in champ else "Measure"
    e = champ[k]["Expression"]["SourceRef"]["Entity"]
    p = champ[k]["Property"]
    d = {"field": champ, "queryRef": "%s.%s" % (e, p), "nativeQueryRef": p}
    if nom_affiche:
        d["displayName"] = nom_affiche
    return d


def filtre_indicateur(valeur, nom):
    return {"filters": [{
        "name": nom, "type": "Categorical",
        "field": col("Indicateurs", "IndicateurId"),
        "filter": {"Version": 2,
                   "From": [{"Name": "i", "Entity": "Indicateurs", "Type": 0}],
                   "Where": [{"Condition": {"In": {
                       "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "i"}}, "Property": "IndicateurId"}}],
                       "Values": [[{"Literal": {"Value": "'%s'" % valeur}}]]}}}]},
        "howCreated": "User",
    }]}


def conteneur(titre=None, fond=CARTEL, bordure=True, sous_titre=None):
    o = {"background": [{"properties": {"show": lit(True), "color": couleur(fond), "transparency": lit(0)}}],
         "border": [{"properties": {"show": lit(bordure), "color": couleur(LIGNE), "radius": lit(4)}}],
         "dropShadow": [{"properties": {"show": lit(False)}}]}
    if titre:
        o["title"] = [{"properties": {"show": lit(True), "text": lit(titre), "fontColor": couleur(ENCRE),
                                      "fontFamily": lit("Georgia"), "fontSize": lit(12)}}]
    else:
        o["title"] = [{"properties": {"show": lit(False)}}]
    if sous_titre:
        o["subTitle"] = [{"properties": {"show": lit(True), "text": lit(sous_titre), "fontColor": couleur("#574F45"), "fontSize": lit(9)}}]
    return o


class Page:
    def __init__(self, nom, titre):
        self.nom, self.titre, self.visuels, self.n = nom, titre, [], 0

    def ajouter(self, x, y, w, h, visual, filtres=None):
        self.n += 1
        v = {"$schema": SCH + "visualContainer/2.0.0/schema.json",
             "name": "%s_v%02d" % (self.nom, self.n),
             "position": {"x": x, "y": y, "z": self.n * 1000, "width": w, "height": h, "tabOrder": self.n * 1000},
             "visual": visual}
        if filtres:
            v["filterConfig"] = filtres
        self.visuels.append(v)

    # -- types de visuels
    def texte(self, x, y, w, h, paragraphes, fond=None):
        pars = []
        for p in paragraphes:
            if isinstance(p, str):
                p = {"t": p}
            pars.append({"textRuns": [{"value": p["t"], "textStyle": {
                "fontFamily": p.get("police", "Segoe UI"), "fontSize": "%dpt" % p.get("taille", 11),
                "fontWeight": "bold" if p.get("gras") else "normal",
                **({"fontStyle": "italic"} if p.get("italique") else {}),
                "color": p.get("couleur", ENCRE)}}],
                "horizontalTextAlignment": p.get("align", "left")})
        vco = conteneur(fond=fond or MARBRE, bordure=False)
        if fond is None:
            vco["background"] = [{"properties": {"show": lit(False)}}]
        self.ajouter(x, y, w, h, {"visualType": "textbox",
                                  "objects": {"general": [{"properties": {"paragraphs": pars}}]},
                                  "visualContainerObjects": vco})

    def carte(self, x, y, w, h, mesure, titre, couleur_valeur=ENCRE, filtres=None, taille=24):
        self.ajouter(x, y, w, h, {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj(mes(mesure), titre)]}}},
            "objects": {
                "labels": [{"properties": {"color": couleur(couleur_valeur), "fontSize": lit(taille), "fontFamily": lit("Georgia")}}],
                "categoryLabels": [{"properties": {"show": lit(True), "color": couleur("#574F45"), "fontSize": lit(9)}}],
            },
            "visualContainerObjects": conteneur(),
        }, filtres)

    def carte_texte(self, x, y, w, h, mesure, titre=None, taille=11, couleur_valeur=ENCRE, filtres=None):
        self.ajouter(x, y, w, h, {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj(mes(mesure))]}}},
            "objects": {
                "labels": [{"properties": {"color": couleur(couleur_valeur), "fontSize": lit(taille), "fontFamily": lit("Segoe UI")}}],
                "categoryLabels": [{"properties": {"show": lit(False)}}],
                "wordWrap": [{"properties": {"show": lit(True)}}],
            },
            "visualContainerObjects": conteneur(titre),
        }, filtres)

    def courbe(self, x, y, w, h, mesures, titre, filtres=None, legende=True, sous_titre=None):
        couleurs = {"Réel": OR, "Projection": HOLO, "Fourchette basse": HOLO_CLAIR, "Fourchette haute": HOLO_CLAIR}
        styles = {"Réel": "solid", "Projection": "dashed", "Fourchette basse": "dotted", "Fourchette haute": "dotted"}
        epaisseur = {"Réel": 4, "Projection": 3, "Fourchette basse": 1, "Fourchette haute": 1}
        objets = {
            "dataPoint": [{"properties": {"fill": couleur(couleurs[m])}, "selector": {"metadata": "Mesures.%s" % m}} for m in mesures],
            "lineStyles": [{"properties": {"lineStyle": lit(styles[m]), "strokeWidth": lit(epaisseur[m]), "showMarker": lit(False)},
                            "selector": {"metadata": "Mesures.%s" % m}} for m in mesures],
            "legend": [{"properties": {"show": lit(legende), "position": lit("Top")}}],
            "categoryAxis": [{"properties": {"axisType": lit("Scalar"), "showAxisTitle": lit(False)}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit(False), "gridlineShow": lit(True)}}],
        }
        self.ajouter(x, y, w, h, {
            "visualType": "lineChart",
            "query": {"queryState": {
                "Category": {"projections": [proj(col("Calendrier", "Annee"), "Année")]},
                "Y": {"projections": [proj(mes(m)) for m in mesures]},
            }},
            "objects": objets,
            "visualContainerObjects": conteneur(titre, sous_titre=sous_titre),
        }, filtres)

    def segment(self, x, y, w, h, champ, titre):
        self.ajouter(x, y, w, h, {
            "visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [proj(champ)]}}},
            "objects": {
                "data": [{"properties": {"mode": lit("Basic")}}],
                "general": [{"properties": {"filter": {"filter": {
                    "Version": 2, "From": [{"Name": "i", "Entity": "Indicateurs", "Type": 0}],
                    "Where": [{"Condition": {"In": {
                        "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "i"}}, "Property": "Nom"}}],
                        "Values": [[{"Literal": {"Value": "'%s'" % INDICATEURS[0]["Nom"]}}]]}}}]}}}}],
                "selection": [{"properties": {"singleSelect": lit(True), "strictSingleSelect": lit(True)}}],
                "header": [{"properties": {"show": lit(True), "text": lit(titre), "fontColor": couleur(ENCRE), "fontFamily": lit("Georgia")}}],
                "items": [{"properties": {"fontColor": couleur(ENCRE), "fontSize": lit(12)}}],
            },
            "syncGroup": {"groupName": "Salle", "fieldChanges": True, "filterChanges": True},
            "visualContainerObjects": conteneur(),
        })

    def barres(self, x, y, w, h, categorie, mesure, titre, sous_titre=None, tri="Descending"):
        self.ajouter(x, y, w, h, {
            "visualType": "clusteredBarChart",
            "query": {"queryState": {
                "Category": {"projections": [proj(categorie)]},
                "Y": {"projections": [proj(mes(mesure))]},
            }, "sortDefinition": {"sort": [{"field": mes(mesure), "direction": tri}], "isDefaultSort": True}},
            "objects": {"dataPoint": [{"properties": {"defaultColor": couleur(OR)}}],
                        "labels": [{"properties": {"show": lit(True)}}]},
            "visualContainerObjects": conteneur(titre, sous_titre=sous_titre),
        })

    def colonnes(self, x, y, w, h, categorie, serie, mesure, titre, sous_titre=None):
        self.ajouter(x, y, w, h, {
            "visualType": "clusteredColumnChart",
            "query": {"queryState": {
                "Category": {"projections": [proj(categorie)]},
                "Series": {"projections": [proj(serie)]},
                "Y": {"projections": [proj(mes(mesure))]},
            }},
            "objects": {"labels": [{"properties": {"show": lit(True)}}],
                        "legend": [{"properties": {"show": lit(True), "position": lit("Top")}}]},
            "visualContainerObjects": conteneur(titre, sous_titre=sous_titre),
        })

    def tableau(self, x, y, w, h, champs, titre, sous_titre=None):
        self.ajouter(x, y, w, h, {
            "visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": [proj(c, n) for c, n in champs]}}},
            "objects": {"columnHeaders": [{"properties": {"fontColor": couleur(MARBRE), "backColor": couleur(ROUGE), "fontFamily": lit("Georgia")}}],
                        "values": [{"properties": {"fontSize": lit(9)}}]},
            "visualContainerObjects": conteneur(titre, sous_titre=sous_titre),
        })


def bandeau(p, titre, sous_titre):
    p.texte(0, 0, 1280, 62, [{"t": " "}], fond=ROUGE)
    p.texte(24, 6, 900, 52, [
        {"t": "SOUVENIRS DE 2046 · SALLE DES DONNÉES", "taille": 9, "couleur": "#DCCBAD", "gras": True},
        {"t": titre, "taille": 20, "police": "Georgia", "couleur": "#F6ECD8"},
    ])
    p.texte(880, 10, 380, 46, [
        {"t": "━ Or : archive réelle (Our World in Data)", "taille": 9, "couleur": "#E9CF8C", "align": "right"},
        {"t": "┅ Bleu : projection 2046, calcul de l'équipe", "taille": 9, "couleur": HOLO_CLAIR, "align": "right"},
    ])
    if sous_titre:
        p.texte(24, 66, 1232, 30, [{"t": sous_titre, "taille": 10, "italique": True, "couleur": "#574F45"}])


def construire_pages():
    pages = []

    # ---- Page 1 : Hall d'entrée, triptyque des trois réussites
    p = Page("hall", "Hall · Trois réussites")
    bandeau(p, "Hall · Trois réussites de l'Humanité, 2006 → 2046",
            "Chaque colonne est une salle. En haut : d'où l'on vient (2006) et où l'on est (dernière archive). En bas : la courbe, réelle en or, projetée en bleu.")
    for k, i in enumerate(INDICATEURS):
        x = 24 + k * 416
        f = filtre_indicateur(i["IndicateurId"], "f_%s" % i["IndicateurId"])
        p.texte(x, 100, 400, 52, [
            {"t": i["Salle"].upper(), "taille": 9, "gras": True, "couleur": OR_FONCE},
            {"t": i["Nom"], "taille": 16, "police": "Georgia"},
        ])
        p.texte(x, 150, 400, 22, [{"t": "%s · %s" % (i["Unite"], i["Lecture"].lower()), "taille": 9, "couleur": "#574F45"}])
        p.carte(x, 176, 128, 92, "Valeur 2006", "En 2006", OR_FONCE, f)
        p.carte(x + 136, 176, 128, 92, "Valeur réelle récente", "Dernière archive", OR_FONCE, f)
        p.carte(x + 272, 176, 128, 92, "Projection 2046", "2046 (projection)", HOLO, f)
        p.courbe(x, 276, 400, 330, ["Réel", "Projection", "Fourchette basse", "Fourchette haute"], None, f, legende=False)
        p.carte(x, 614, 196, 82, "Progrès dans le bon sens", "Progrès réel 2006 → archive", OK, f, taille=18)
        p.carte(x + 204, 614, 196, 82, "Largeur d'incertitude 2046", "Incertitude 2046 (points)", HOLO, f, taille=18)
    pages.append(p)

    # ---- Page 2 : Salle des courbes, une salle à la fois
    p = Page("courbes", "Salle des courbes")
    bandeau(p, "Salle des courbes · réel ou futur ?",
            "Choisissez une salle. Le trait plein doré est mesuré ; tout ce qui est en bleu est calculé par l'équipe et n'existe pas encore.")
    p.segment(24, 104, 250, 170, col("Indicateurs", "Nom"), "Choisir une salle")
    p.carte(24, 282, 250, 84, "Valeur 2006", "En 2006", OR_FONCE)
    p.carte(24, 374, 250, 84, "Valeur réelle récente", "Dernière archive réelle", OR_FONCE)
    p.carte(24, 466, 250, 84, "Projection 2046", "2046, scénario central", HOLO)
    p.carte(24, 558, 250, 84, "Progrès dans le bon sens", "Progrès réel depuis 2006", OK)
    p.carte_texte(290, 104, 966, 46, "Titre de salle", None, taille=18, couleur_valeur=ROUGE)
    p.courbe(290, 156, 966, 380, ["Réel", "Projection", "Fourchette basse", "Fourchette haute"],
             "Archives 2006-2023 puis projection jusqu'en 2046",
             sous_titre="La fourchette encadre tous les scénarios testés (fenêtre d'ajustement et plafond différents)")
    p.carte_texte(290, 544, 640, 98, "Cartel", "Cartel lu par ORA", taille=11)
    p.carte_texte(938, 544, 318, 98, "Hypothèse", "Hypothèse de projection", taille=10, couleur_valeur=HOLO)
    p.carte_texte(290, 650, 966, 48, "Sens de lecture", None, taille=9, couleur_valeur="#574F45")
    pages.append(p)

    # ---- Page 3 : Atlas des nations
    p = Page("atlas", "Atlas des nations")
    bandeau(p, "Atlas des nations · la réussite est-elle partagée ?",
            "Données réelles par pays, dernière année disponible (2018 ou après). Aucune projection sur cette page.")
    p.segment(24, 104, 250, 170, col("Indicateurs", "Nom"), "Choisir une salle")
    p.carte(24, 282, 250, 84, "Nombre de pays", "Pays couverts", OR_FONCE)
    p.carte(24, 374, 250, 84, "Moyenne des pays", "Moyenne simple des pays", OR_FONCE)
    p.texte(24, 466, 250, 176, [
        {"t": "Note du Data Detective", "gras": True, "police": "Georgia", "taille": 11},
        {"t": "La moyenne des pays n'est pas la valeur mondiale : un petit pays compte autant qu'un grand. "
              "La valeur mondiale (page Salle des courbes) est pondérée par la population.", "taille": 9},
    ], fond=CARTEL)
    p.barres(290, 104, 470, 594, col("Pays", "Pays"), "Valeur du pays", "Classement des pays",
             sous_titre="Dernière valeur disponible · faites défiler")
    p.tableau(772, 104, 484, 594, [
        (col("Pays", "Pays"), "Pays"),
        (mes("Valeur du pays en 2006"), "2006"),
        (mes("Valeur du pays"), "Récent"),
        (col("Pays", "AnneeRecente"), "Année"),
    ], "2006 face à aujourd'hui", sous_titre="Valeurs réelles Our World in Data")
    pages.append(p)

    # ---- Page 4 : Cabinet du Data Detective
    p = Page("detective", "Cabinet du Data Detective")
    bandeau(p, "Cabinet du Data Detective · peut-on croire nos projections ?",
            "On a testé la méthode sur le passé : entraînée jusqu'en 2013, 2016 ou 2018, elle a prédit des années déjà connues. Verdict affiché sans maquillage.")
    p.segment(24, 104, 250, 150, col("Indicateurs", "Nom"), "Filtrer une salle")
    p.carte(24, 262, 250, 84, "Erreur moyenne du backtest (%)", "Erreur moyenne sur le passé", KO)
    p.carte(24, 354, 250, 84, "Couverture de la fourchette (%)", "Années réelles dans la fourchette", KO)
    p.carte(24, 446, 250, 84, "Contrôles réussis", "Contrôles qualité réussis", OK)
    p.carte_texte(24, 538, 250, 104, "Verdict de fiabilité", "Verdict", taille=12, couleur_valeur=KO)
    p.colonnes(290, 104, 480, 280, col("Backtest", "Coupure"), col("Indicateurs", "Nom"), "Erreur moyenne du backtest (%)",
               "Erreur de la méthode selon l'année de coupure", sous_titre="Plus c'est bas, plus la méthode est fiable")
    p.tableau(782, 104, 474, 280, [
        (col("Anomalies", "IndicateurId"), "Série"),
        (col("Anomalies", "Anomalie"), "Anomalie injectée"),
        (col("Anomalies", "EcartAvantPct"), "Écart avant (%)"),
        (col("Anomalies", "EcartApresPct"), "Écart après (%)"),
        (col("Anomalies", "Regle"), "Règle de correction"),
    ], "Anomalies piégées puis corrigées", sous_titre="Doublon, trou et valeur négative ajoutés exprès pour tester le nettoyage")
    p.tableau(290, 392, 966, 250, [
        (col("Journal", "Etape"), "N°"),
        (col("Journal", "IndicateurId"), "Série"),
        (col("Journal", "Decision"), "Décision"),
        (col("Journal", "Detail"), "Détail"),
    ], "Journal des décisions", sous_titre="Chaque choix de traitement est tracé : source, filtre, période, contrôles, anomalies, backtest")
    p.texte(290, 650, 966, 48, [
        {"t": "Pourquoi garder un verdict « faible » ? Parce qu'une projection n'est pas une donnée. "
              "Le musée affiche les années 2024-2046 en bleu et avec leur fourchette pour que personne ne les confonde avec les archives.",
         "taille": 9, "italique": True, "couleur": "#574F45"},
    ])
    pages.append(p)
    return pages


def theme():
    return {
        "name": "Musee2046",
        "dataColors": [OR, HOLO, ROUGE, "#8A7F70", OR_FONCE, HOLO_CLAIR, "#C9A27E", "#3E6B5A"],
        "background": MARBRE, "foreground": ENCRE, "tableAccent": ROUGE,
        "good": OK, "neutral": "#8A7F70", "bad": KO,
        "maximum": OR_FONCE, "center": "#E9DFC9", "minimum": MARBRE,
        "textClasses": {
            "title": {"fontFace": "Georgia", "fontSize": 12, "color": ENCRE},
            "header": {"fontFace": "Georgia", "fontSize": 12, "color": ENCRE},
            "callout": {"fontFace": "Georgia", "fontSize": 24, "color": ENCRE},
            "label": {"fontFace": "Segoe UI", "fontSize": 10, "color": ENCRE},
        },
        "visualStyles": {
            "page": {"*": {"background": [{"color": {"solid": {"color": MARBRE}}, "transparency": 0}],
                           "outspace": [{"color": {"solid": {"color": "#E4DDD0"}}}]}},
            "*": {"*": {
                "background": [{"show": True, "color": {"solid": {"color": CARTEL}}, "transparency": 0}],
                "border": [{"show": True, "color": {"solid": {"color": LIGNE}}, "radius": 4}],
                "dropShadow": [{"show": False}],
                "title": [{"fontFamily": "Georgia", "fontColor": {"solid": {"color": ENCRE}}}],
            }},
        },
    }


def ecrire(chemin, obj):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    tables = construire_tables()

    # CSV + Excel
    OUT_CSV.mkdir(exist_ok=True)
    with pd.ExcelWriter(OUT_CSV / "Salle_des_donnees.xlsx") as xl:
        for nom, df in tables.items():
            df.to_csv(OUT_CSV / ("%s.csv" % nom), index=False, encoding="utf-8-sig", sep=";", decimal=",")
            df.to_excel(xl, sheet_name=nom, index=False)
    (OUT_CSV / "mesures.dax").write_text(
        "\n\n".join("-- %s%s\n%s =\n%s" % (dossier, (" : " + d) if d else "", n, e) for n, e, _, dossier, d in MESURES),
        encoding="utf-8")

    # Projet PBIP
    for d in [ICI / ("%s.SemanticModel" % NOM), ICI / ("%s.Report" % NOM)]:
        shutil.rmtree(d, ignore_errors=True)
    sm = ICI / ("%s.SemanticModel" % NOM)
    ecrire(sm / "definition.pbism", {"version": "1.0", "settings": {}})
    ecrire(sm / "model.bim", construire_modele(tables))

    rp = ICI / ("%s.Report" % NOM)
    ecrire(rp / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": "../%s.SemanticModel" % NOM}}})
    ecrire(rp / "definition" / "version.json", {"$schema": SCH + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    ecrire(rp / "definition" / "report.json", {
        "$schema": SCH + "report/3.0.0/schema.json",
        "themeCollection": {
            "customTheme": {"name": "Musee2046.json", "reportVersionAtImport": {"visual": "1.8.50", "report": "2.0.50", "page": "1.3.50"}, "type": "RegisteredResources"},
        },
        "resourcePackages": [
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "Musee2046.json", "path": "Musee2046.json", "type": "CustomTheme"}]},
        ],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True},
    })
    ecrire(rp / "StaticResources" / "RegisteredResources" / "Musee2046.json", theme())
    pages = construire_pages()
    ecrire(rp / "definition" / "pages" / "pages.json", {
        "$schema": SCH + "pagesMetadata/1.0.0/schema.json",
        "pageOrder": [p.nom for p in pages], "activePageName": pages[0].nom})
    for p in pages:
        ecrire(rp / "definition" / "pages" / p.nom / "page.json", {
            "$schema": SCH + "page/2.0.0/schema.json", "name": p.nom, "displayName": p.titre,
            "displayOption": "FitToPage", "height": 720, "width": 1280})
        for v in p.visuels:
            ecrire(rp / "definition" / "pages" / p.nom / "visuals" / v["name"] / "visual.json", v)

    ecrire(ICI / ("%s.pbip" % NOM), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": "%s.Report" % NOM}}],
        "settings": {"enableAutoRecovery": True}})
    (ICI / ".gitignore").write_text("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n", encoding="utf-8")
    print("OK :", {k: len(v) for k, v in tables.items()}, "|", sum(len(p.visuels) for p in pages), "visuels sur", len(pages), "pages")


if __name__ == "__main__":
    main()
