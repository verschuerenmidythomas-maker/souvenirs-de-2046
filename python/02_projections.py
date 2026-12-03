"""
02_projections.py : projections 2024-2046 à partir de data/clean/*.csv

Méthodes (hypothèses à citer dans le rendu) :
  - internet, solaire : tendance logistique (régression linéaire sur le logit de valeur/plafond)
  - enfants           : décroissance exponentielle (régression linéaire sur le log)
  - central = scénario de référence ; bas/haut = min/max de tous les scénarios testés
    (scénario = fenêtre d'ajustement en années + plafond)

Sorties :
  out/projections.json            -> pour Thibault (même structure que la page)
  out/projections_<serie>.csv     -> pour Nouhayla
  out/projections_toutes.csv      -> toutes séries, format long
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
CLEAN, OUT = BASE / "data" / "clean", BASE / "out"
OUT.mkdir(parents=True, exist_ok=True)

FIN_PROJ = 2046
ANNEES_CLES = [2030, 2035, 2040, 2046]  # comme sur la page

# modele : "logit" (plafond K, en %) ou "log" (décroissance exponentielle)
# scenarios : (fenêtre en années, plafond K) ; "central" = indice du scénario de référence
CONFIG = {
    "internet": {
        "modele": "logit",
        "scenarios": [(6, 90), (10, 95), (14, 100), (10, 100), (6, 100)],
        "central": 1,
        "hypothese": "Tendance logistique : la progression ralentit en approchant d'un plafond (90 à 100 % selon le scénario).",
    },
    "enfants": {
        "modele": "log",
        "scenarios": [(6, None), (10, None), (14, None)],
        "central": 1,
        "hypothese": "Décroissance exponentielle : la mortalité continue de baisser au rythme observé sur 6, 10 ou 14 ans.",
    },
    "solaire": {
        "modele": "logit",
        "scenarios": [(6, 30), (10, 50), (14, 70), (6, 70), (14, 30)],
        "central": 1,
        "hypothese": "Tendance logistique avec un plafond hypothétique de 30 à 70 % de l'électricité mondiale (50 % en référence).",
    },
}


def projeter(annees, valeurs, fenetre, plafond, modele, futur):
    x = annees[-fenetre:]
    y = valeurs[-fenetre:]
    if modele == "logit":
        p = np.clip(y / plafond, 1e-6, 1 - 1e-6)
        a, b = np.polyfit(x, np.log(p / (1 - p)), 1)
        return plafond / (1 + np.exp(-(a * futur + b)))
    a, b = np.polyfit(x, np.log(np.clip(y, 1e-6, None)), 1)
    return np.exp(a * futur + b)


resultats = {}
longues = []

for sid, cfg in CONFIG.items():
    chemin = CLEAN / f"{sid}.csv"
    if not chemin.exists():
        raise SystemExit(f"Fichier manquant : {chemin}. Lance d'abord 01_collecte.py")
    df = pd.read_csv(chemin).dropna().sort_values("annee")
    annees = df["annee"].to_numpy(dtype=float)
    valeurs = df["valeur"].to_numpy(dtype=float)
    derniere = int(annees[-1])
    futur = np.arange(derniere + 1, FIN_PROJ + 1, dtype=float)

    courbes = np.array([projeter(annees, valeurs, w, k, cfg["modele"], futur)
                        for (w, k) in cfg["scenarios"]])
    central = courbes[cfg["central"]]
    bas, haut = courbes.min(axis=0), courbes.max(axis=0)

    # tableau annuel (observé puis projection)
    tab = pd.DataFrame({"annee": annees.astype(int), "type": "observe",
                        "valeur": valeurs, "bas": np.nan, "haut": np.nan})
    proj = pd.DataFrame({"annee": futur.astype(int), "type": "projection",
                         "valeur": central, "bas": bas, "haut": haut})
    tab = pd.concat([tab, proj], ignore_index=True).round(3)
    tab.to_csv(OUT / f"projections_{sid}.csv", index=False, encoding="utf-8-sig")
    longues.append(tab.assign(serie=sid))

    def ligne(a):
        i = int(a - futur[0])
        return [int(a), round(float(central[i]), 2), round(float(bas[i]), 2), round(float(haut[i]), 2)]

    v0 = round(float(valeurs[-1]), 2)
    resultats[sid] = {
        "id": sid,
        "reel": [[int(a), round(float(v), 3)] for a, v in zip(annees, valeurs)],
        "proj": [[derniere, v0, v0, v0]] + [ligne(a) for a in ANNEES_CLES],
        "proj_annuelle": [ligne(a) for a in futur],
        "methode": cfg["hypothese"],
        "scenarios": [{"fenetre_annees": w, "plafond": k} for (w, k) in cfg["scenarios"]],
    }
    fin = resultats[sid]["proj"][-1]
    print(f"{sid}: {derniere} = {v0} -> 2046 = {fin[1]} (bas {fin[2]}, haut {fin[3]})")

pd.concat(longues, ignore_index=True)[["serie", "annee", "type", "valeur", "bas", "haut"]].to_csv(
    OUT / "projections_toutes.csv", index=False, encoding="utf-8-sig")
with open(OUT / "projections.json", "w", encoding="utf-8") as f:
    json.dump(resultats, f, ensure_ascii=False, indent=2)

print("\nTerminé : out/projections.json, out/projections_<serie>.csv, out/projections_toutes.csv")