"""
03_data_detective.py : contrôles, anomalies rejouées, test de fiabilité (backtest), journal.

Entrées : data/clean/<serie>.csv (produits par 01_collecte.py)
Sorties :
  out/controles.csv           : résultat des contrôles automatiques
  out/anomalies.csv           : effet de chaque anomalie sur la moyenne, avant/après correction
  out/backtest.csv            : test de fiabilité des projections
  out/journal_decisions.csv   : journal complété (les lignes de 01_collecte.py sont conservées)
"""
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
CLEAN, OUT = BASE / "data" / "clean", BASE / "out"
OUT.mkdir(parents=True, exist_ok=True)
SERIES = ["internet", "enfants", "solaire"]
NOMS = {"internet": "Internet", "enfants": "Mortalité infantile", "solaire": "Électricité solaire"}

# --- Même configuration que 02_projections.py (copie : à garder identique) ---
CONFIG = {
    "internet": {"modele": "logit", "scenarios": [(6, 90), (10, 95), (14, 100), (10, 100), (6, 100)], "central": 1},
    "enfants": {"modele": "log", "scenarios": [(6, None), (10, None), (14, None)], "central": 1},
    "solaire": {"modele": "logit", "scenarios": [(6, 30), (10, 50), (14, 70), (6, 70), (14, 30)], "central": 1},
}


def projeter(annees, valeurs, fenetre, plafond, modele, futur):
    x, y = annees[-fenetre:], valeurs[-fenetre:]
    if modele == "logit":
        p = np.clip(y / plafond, 1e-6, 1 - 1e-6)
        a, b = np.polyfit(x, np.log(p / (1 - p)), 1)
        return plafond / (1 + np.exp(-(a * futur + b)))
    a, b = np.polyfit(x, np.log(np.clip(y, 1e-6, None)), 1)
    return np.exp(a * futur + b)


journal = []  # (serie, decision, detail)


def charger(sid):
    p = CLEAN / f"{sid}.csv"
    if not p.exists():
        raise SystemExit(f"Fichier manquant : {p}. Lance d'abord 01_collecte.py")
    return pd.read_csv(p)


# ------------------------------------------------------------------
# 1) Contrôles automatiques
# ------------------------------------------------------------------
print("=== 1. CONTRÔLES ===")
lignes = []
for sid in SERIES:
    df = charger(sid)
    tests = {
        "années uniques": not df["annee"].duplicated().any(),
        "aucune valeur manquante": not df["valeur"].isna().any(),
        "valeurs entre 0 et 100 %": bool(df["valeur"].dropna().between(0, 100).all()),
        "années consécutives": bool((df["annee"].diff().dropna() == 1).all()),
    }
    for nom, ok in tests.items():
        lignes.append((sid, nom, "OK" if ok else "ÉCHEC"))
        print(f"  {sid:9s} {'✓' if ok else '✗'} {nom}")
    journal.append((sid, "contrôles (03)", "; ".join(f"{n}={'OK' if o else 'ÉCHEC'}" for n, o in tests.items())))
pd.DataFrame(lignes, columns=["serie", "controle", "resultat"]).to_csv(
    OUT / "controles.csv", index=False, encoding="utf-8-sig")

# ------------------------------------------------------------------
# 2) Anomalies rejouées (même logique que la page : doublon, manquant, incohérent)
# ------------------------------------------------------------------
print("\n=== 2. ANOMALIES REJOUÉES (effet sur la moyenne) ===")
moy = lambda v: float(np.mean([0 if x is None or (isinstance(x, float) and np.isnan(x)) else x for x in v]))


def interpoler(rows, k):
    (a0, a1), (b0, b1) = rows[k - 1], rows[k + 1]
    return round(a1 + (b1 - a1) * (rows[k][0] - a0) / (b0 - a0), 3)


res = []
for sid in SERIES:
    df = charger(sid)
    clean = [[int(a), float(v)] for a, v in zip(df["annee"], df["valeur"])]
    k = len(clean) // 2
    m_clean = moy([r[1] for r in clean])

    # doublon : l'année k apparaît deux fois avec deux valeurs
    bad = [r[:] for r in clean]
    bad.insert(k + 1, [clean[k][0], round(clean[k][1] * 1.3, 3)])
    fixed = [r for i, r in enumerate(bad) if i != k + 1]
    res.append((sid, "doublon", f"année {clean[k][0]} en double", bad, fixed, m_clean,
                "supprimer la ligne en double, garder la valeur de la source"))

    # manquant : valeur vide
    bad = [r[:] for r in clean]
    bad[k][1] = None
    fixed = [r[:] for r in bad]
    fixed[k][1] = interpoler(bad, k)
    res.append((sid, "manquant", f"valeur {clean[k][0]} vide", bad, fixed, m_clean,
                f"interpolation linéaire entre {clean[k-1][0]} et {clean[k+1][0]}"))

    # incohérent : valeur négative
    bad = [r[:] for r in clean]
    bad[k][1] = -clean[k][1]
    fixed = [r[:] for r in bad]
    fixed[k][1] = interpoler(bad, k)
    res.append((sid, "incohérent", f"valeur {clean[k][0]} négative", bad, fixed, m_clean,
                f"remplacer par interpolation linéaire entre {clean[k-1][0]} et {clean[k+1][0]}"))

rows_out = []
for sid, type_, quoi, bad, fixed, m_clean, regle in res:
    m_bad, m_fix = moy([r[1] for r in bad]), moy([r[1] for r in fixed])
    ec = lambda a: (a - m_clean) / m_clean * 100
    print(f"  {sid:9s} {type_:10s} moyenne propre={m_clean:6.2f} | avant correction={m_bad:6.2f} "
          f"({ec(m_bad):+.1f} %) | après={m_fix:6.2f} ({ec(m_fix):+.1f} %)")
    rows_out.append(dict(serie=sid, anomalie=type_, description=quoi, moyenne_propre=round(m_clean, 3),
                         moyenne_avant=round(m_bad, 3), ecart_avant_pct=round(ec(m_bad), 2),
                         moyenne_apres=round(m_fix, 3), ecart_apres_pct=round(ec(m_fix), 2), regle=regle))
    journal.append((sid, f"anomalie {type_}", f"{quoi} -> écart {ec(m_bad):+.1f} % avant correction, "
                    f"{ec(m_fix):+.1f} % après ; règle : {regle}"))
pd.DataFrame(rows_out).to_csv(OUT / "anomalies.csv", index=False, encoding="utf-8-sig")

# ------------------------------------------------------------------
# 3) Test de fiabilité : backtest des projections
#    On « oublie » les années après la coupure, on projette, puis on compare à la réalité.
# ------------------------------------------------------------------
print("\n=== 3. TEST DE FIABILITÉ (backtest) ===")
COUPURES = [2013, 2016, 2018]
bt = []
for sid in SERIES:
    df = charger(sid)
    cfg = CONFIG[sid]
    for cut in COUPURES:
        passe = df[df["annee"] <= cut]
        futur_df = df[df["annee"] > cut]
        if len(passe) < 6 or futur_df.empty:
            continue
        a, v = passe["annee"].to_numpy(float), passe["valeur"].to_numpy(float)
        f = futur_df["annee"].to_numpy(float)
        courbes = np.array([projeter(a, v, w, k, cfg["modele"], f) for (w, k) in cfg["scenarios"]])
        central, bas, haut = courbes[cfg["central"]], courbes.min(axis=0), courbes.max(axis=0)
        reel = futur_df["valeur"].to_numpy(float)
        mae = float(np.mean(np.abs(central - reel)))
        mape = float(np.mean(np.abs(central - reel) / np.maximum(np.abs(reel), 1e-9)) * 100)
        couv = float(np.mean((reel >= bas) & (reel <= haut)) * 100)
        err_fin = float((central[-1] - reel[-1]) / reel[-1] * 100)
        verdict = "bonne" if couv >= 75 else ("moyenne" if couv >= 50 else "faible")
        print(f"  {sid:9s} coupure {cut}: {len(reel)} années testées | erreur moyenne {mae:5.2f} pts "
              f"({mape:5.1f} %) | réel dans la fourchette {couv:5.1f} % | erreur finale {err_fin:+.1f} % -> {verdict}")
        bt.append(dict(serie=sid, coupure=cut, annees_testees=len(reel), erreur_moyenne_pts=round(mae, 3),
                       erreur_moyenne_pct=round(mape, 2), couverture_fourchette_pct=round(couv, 1),
                       erreur_finale_pct=round(err_fin, 2), fiabilite=verdict))
        journal.append((sid, f"backtest coupure {cut}",
                        f"couverture {couv:.0f} %, erreur moyenne {mae:.2f} pts, erreur finale {err_fin:+.1f} % -> {verdict}"))
pd.DataFrame(bt).to_csv(OUT / "backtest.csv", index=False, encoding="utf-8-sig")
print("  Règle de lecture : couverture ≥ 75 % = bonne ; 50-75 % = moyenne ; < 50 % = faible.")

# ------------------------------------------------------------------
# 4) Journal des décisions : on conserve ce que 01_collecte.py a écrit, on ajoute les lignes du 03
# ------------------------------------------------------------------
chemin_j = OUT / "journal_decisions.csv"
ancien = pd.read_csv(chemin_j, encoding="utf-8-sig") if chemin_j.exists() else pd.DataFrame(columns=["serie", "decision", "detail"])
ancien = ancien[~ancien["decision"].astype(str).str.contains(r"\(03\)|anomalie |backtest ", regex=True)]
nouveau = pd.DataFrame(journal, columns=["serie", "decision", "detail"])
pd.concat([ancien, nouveau], ignore_index=True).to_csv(chemin_j, index=False, encoding="utf-8-sig")
print("\nTerminé : out/controles.csv, anomalies.csv, backtest.csv et journal_decisions.csv mis à jour.")