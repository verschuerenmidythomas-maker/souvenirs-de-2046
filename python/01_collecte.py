"""
01_collecte.py : récupération et nettoyage des données Our World in Data.

Sorties :
  data/raw/<serie>_brut.csv   : fichier original (conservé tel quel)
  data/clean/<serie>.csv      : colonnes annee, valeur (monde, 2006-2023)
  out/journal_decisions.csv   : journal des décisions de nettoyage

Si le téléchargement échoue, le script utilise data/raw/<serie>_brut.csv
s'il existe (CSV téléchargé à la main depuis l'onglet Download d'OWID).
"""
import io
import sys
import urllib.request
from pathlib import Path

import pandas as pd

# Toujours travailler par rapport au dossier du script, quel que soit le dossier de lancement
BASE = Path(__file__).resolve().parent
RAW, CLEAN, OUT = BASE / "data" / "raw", BASE / "data" / "clean", BASE / "out"
for d in (RAW, CLEAN, OUT):
    d.mkdir(parents=True, exist_ok=True)

# Plusieurs slugs candidats par série : le premier qui répond est utilisé
SERIES = {
    "internet": ["share-of-individuals-using-the-internet"],
    "enfants": ["child-mortality-igme", "child-mortality", "child-mortality-rate-igme"],
    "solaire": ["share-electricity-solar", "solar-share-elec"],
}
DEBUT, FIN = 2006, 2023
journal = []  # (serie, decision, detail)


def telecharger(slug):
    """Télécharge le CSV OWID en se présentant comme un navigateur. Renvoie un DataFrame."""
    url = f"https://ourworldindata.org/grapher/{slug}.csv"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        texte = r.read().decode("utf-8")
    return pd.read_csv(io.StringIO(texte)), url


def charger(sid):
    """Essaie le téléchargement, sinon le fichier brut local. Renvoie (DataFrame, origine)."""
    erreurs = []
    for slug in SERIES[sid]:
        try:
            df, url = telecharger(slug)
            df.to_csv(RAW / f"{sid}_brut.csv", index=False)
            return df, url
        except Exception as e:  # noqa: BLE001
            erreurs.append(f"{slug} -> {e}")
    local = RAW / f"{sid}_brut.csv"
    if local.exists():
        print(f"[{sid}] téléchargement impossible, utilisation de {local.name}")
        return pd.read_csv(local), f"fichier local {local.name}"
    raise SystemExit(
        f"\n[{sid}] Impossible de récupérer les données.\n"
        + "\n".join("  - " + e for e in erreurs)
        + f"\nSolution : télécharge le CSV à la main (onglet Download du graphique OWID)\n"
        f"et enregistre-le sous : {local}\n"
    )


for sid in SERIES:
    df, origine = charger(sid)
    journal.append((sid, "source", origine))

    # Colonnes : Entity, Code, Year, <indicateur> (+ éventuellement des colonnes d'annotation)
    df.columns = [str(c).strip() for c in df.columns]
    col_annee = next(c for c in df.columns if c.lower() in ("year", "annee", "année"))
    col_entite = next(c for c in df.columns if c.lower() in ("entity", "country", "pays"))
    candidates = [c for c in df.columns
                  if c not in (col_annee, col_entite, "Code")
                  and pd.api.types.is_numeric_dtype(df[c])]
    if not candidates:
        raise SystemExit(f"[{sid}] aucune colonne numérique trouvée : {list(df.columns)}")
    col_valeur = candidates[0]

    # 1) Monde uniquement
    monde = df[df[col_entite] == "World"][[col_annee, col_valeur]].copy()
    if monde.empty:
        raise SystemExit(f"[{sid}] pas de ligne 'World'. Exemples d'entités : "
                         f"{df[col_entite].dropna().unique()[:10].tolist()}")
    monde.columns = ["annee", "valeur"]
    journal.append((sid, "filtre", f"Entité « World » uniquement, colonne « {col_valeur} »"))

    # 2) Période
    n0 = len(monde)
    monde = monde[monde["annee"].between(DEBUT, FIN)].sort_values("annee").reset_index(drop=True)
    journal.append((sid, "période", f"{DEBUT}-{FIN} : {n0} -> {len(monde)} lignes"))

    # 3) Contrôles (on ne corrige rien ici : on constate et on note)
    doublons = int(monde["annee"].duplicated().sum())
    manquants = int(monde["valeur"].isna().sum())
    hors_borne = int((~monde["valeur"].dropna().between(0, 100)).sum())
    absentes = sorted(set(range(DEBUT, FIN + 1)) - set(monde["annee"].astype(int)))

    print(f"{sid}: lignes={len(monde)} doublons={doublons} manquants={manquants} "
          f"hors_0-100={hors_borne} années_absentes={absentes}")
    if not monde.empty:
        print(f"   première valeur : {int(monde.annee.iloc[0])} = {monde.valeur.iloc[0]:.3f} | "
              f"dernière : {int(monde.annee.iloc[-1])} = {monde.valeur.iloc[-1]:.3f}")
    journal.append((sid, "contrôles",
                    f"doublons={doublons}; manquants={manquants}; hors_0-100={hors_borne}; "
                    f"années_absentes={absentes}"))
    if sid == "enfants" and monde["valeur"].max() > 20:
        print(f"   ATTENTION : valeurs > 20 pour la mortalité infantile "
              f"(unité probablement en pour 1000, pas en %). Vérifie l'unité.")
        journal.append((sid, "alerte unité", "valeurs > 20 : unité probablement pour 1000, à convertir en %"))

    monde.to_csv(CLEAN / f"{sid}.csv", index=False)

pd.DataFrame(journal, columns=["serie", "decision", "detail"]).to_csv(
    OUT / "journal_decisions.csv", index=False, encoding="utf-8-sig")
print("\nTerminé : data/clean/*.csv et out/journal_decisions.csv créés.")