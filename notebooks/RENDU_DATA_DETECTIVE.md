# Data Detective · peut-on faire confiance à ce résultat ?

**Lien direct** : https://verschuerenmidythomas-maker.github.io/souvenirs-de-2046/#donnees
**Preuves dans le dépôt** : `notebooks/data_detective.ipynb` (l'enquête complète, exécutée), `python/` (collecte, projections, contrôles), `powerbi/` (page « Cabinet du Data Detective »).

## Texte de rendu (à coller sur la plateforme)
> **Le résultat contrôlé** : dans le Cabinet des données du musée (« De 17 % à 69 % de l'Humanité connectée »), le chiffre affiché en grand : la **moyenne mondiale 2006-2023 de la part de la population utilisant Internet, 41,33 %** (18 relevés annuels).
>
> **D'où il vient** : « Voir la source et la règle de calcul » affiche la source (UIT via Our World in Data, valeur mondiale « World », déjà pondérée par la population), la règle (moyenne des 18 valeurs annuelles publiées, une seule ligne par année, chaque valeur entre 0 et 100 %) et l'état des contrôles automatiques : années uniques, aucune valeur manquante, valeurs dans les bornes.
>
> **Rejouer une incohérence** : trois boutons cassent volontairement l'année 2015 : **doublon**, **valeur manquante** (qu'un tableur pressé compte comme un zéro, sans prévenir) ou **valeur négative**. Le contrôle qui sonne est nommé, et on compare la moyenne initiale (41,33 %), la moyenne piégée (jusqu'à −10,7 %) et la moyenne corrigée (écart ramené sous 0,1 %).
>
> **Décision tracée** : « Accepter la correction » ou « Laisser l'anomalie à vérifier », avec un **motif obligatoire**. Chaque décision rejoint le **journal des décisions** (date, série, anomalie, avant → après, choix, motif), consultable sur la page.
>
> **Aller plus loin** : nous avons aussi testé la **fiabilité de nos projections 2046** en faisant semblant de vivre en 2013, 2016 et 2018 (backtest). Verdict **faible** pour nos trois séries : le solaire est très surestimé, la mortalité infantile trop optimiste, Internet proche mais trop sûr de lui. Nous l'affichons au lieu de le cacher : dans le carnet et le tableau de bord Power BI, les années 2024-2046 sont en bleu, avec leur fourchette et la mention « projection, pas une donnée ». Le carnet Python `notebooks/data_detective.ipynb` refait toute l'enquête pas à pas, et le tableau de bord Power BI y consacre une page.

## Les chiffres clés (issus du carnet, vérifiables)
| Étape | Résultat |
|---|---|
| Source | Our World in Data, entité World, 2006-2023 (18 lignes par série) |
| Contrôles automatiques | 12 sur 12 réussis dans le carnet (4 contrôles × 3 séries, dont « années consécutives » en plus du site) |
| Doublon 2015 | moyenne +1,3 % → 0,0 % après correction |
| Valeur manquante 2015 | moyenne −5,4 % → +0,08 % après interpolation |
| Valeur négative 2015 | moyenne −10,7 % → +0,08 % ; laissée « à vérifier » auprès de la source |
| Backtest Internet | erreur moyenne 4,6 à 8,9 % ; réel dans la fourchette 0 à 30 % → faible |
| Backtest mortalité | erreur finale −12 à −20 % (trop optimiste) → faible |
| Backtest solaire | erreur finale +109 à +393 % (très surestimé) → faible |
| Journal | 18 décisions tracées dans le carnet, 33 dans `python/out/journal_decisions.csv` |
