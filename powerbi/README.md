# Salle des données · tableau de bord Power BI

Tableau de bord du musée **Souvenirs de 2046** construit à partir des données de Noé (`python/`, Our World in Data + projections 2046).

## Ouvrir en 1 minute (plan A)
1. Télécharger le dépôt (bouton **Code → Download ZIP**) et dézipper. Garder le dossier `powerbi/` entier.
2. Double-cliquer sur **`SalleDesDonnees.pbip`** (Power BI Desktop récent).
3. Si un bandeau dit que le modèle n'a pas de données : cliquer **Actualiser**. Les données sont embarquées, aucun chemin à changer, aucune connexion requise.
4. **Fichier → Enregistrer sous → .pbix** pour obtenir le fichier à rendre.

Si Power BI refuse d'ouvrir le projet : **Fichier → Options → Fonctionnalités en préversion**, cocher « Enregistrement Power BI Project (.pbip) » et « Format de rapport amélioré (PBIR) », redémarrer, recommencer.

## Plan B (10 minutes, si le .pbip ne s'ouvre pas)
1. **Obtenir les données → Classeur Excel** → `donnees/Salle_des_donnees.xlsx` → cocher les 8 feuilles → Charger.
2. **Vue Modèle** : relier `IndicateurId` de Faits, Pays, Backtest, Anomalies, Controles, Journal vers `Indicateurs[IndicateurId]` ; relier `Faits[Annee]` vers `Calendrier[Annee]`.
3. **Accueil → Entrer des données** : table vide nommée `Mesures`. Puis **Nouvelle mesure** pour chaque bloc de `donnees/mesures.dax` (copier-coller ; garder les noms exacts).
4. **Affichage → Thèmes → Parcourir** → `SalleDesDonnees.Report/StaticResources/RegisteredResources/Musee2046.json`.
5. Construire les pages ci-dessous (la courbe clé : graphique en courbes, axe `Calendrier[Annee]`, valeurs `Réel`, `Projection`, `Fourchette basse`, `Fourchette haute`).

## Les 4 pages
| Page | Ce qu'elle montre | Défi |
|---|---|---|
| **Hall · Trois réussites** | Triptyque : Internet, mortalité infantile, solaire. 2006 → dernière archive → 2046, progrès « dans le bon sens », largeur d'incertitude | National |
| **Salle des courbes** | Une salle à la fois (segment) : courbe réelle dorée, projection bleue en tirets, fourchette des scénarios, cartel généré en DAX, hypothèse du modèle | National, Data Detective |
| **Atlas des nations** | Classement des pays (données réelles uniquement), 2006 face à aujourd'hui, note sur moyenne simple ≠ valeur mondiale | Data Detective |
| **Cabinet du Data Detective** | Backtest (erreur de la méthode testée sur le passé), anomalies piégées puis corrigées, contrôles qualité, journal de toutes les décisions, verdict de fiabilité affiché sans maquillage | Data Detective |

## Réel ou projection : la règle d'or
- **Or, trait plein** : archive réelle Our World in Data (2006-2023).
- **Bleu hologramme, tirets** : projection calculée par l'équipe (2024-2046). Ce n'est **pas** une donnée.
- La colonne `Faits[Type]` (Réel / Projection) et `Faits[Statut]` le disent aussi en toutes lettres.
- Le backtest donne un verdict **faible** pour les trois séries (le solaire, en pleine accélération, est sous-estimé de 100 à 400 %). On l'affiche : c'est la preuve que les projections sont des scénarios, pas des prévisions.

## Modèle
Schéma en étoile : `Indicateurs` (3 salles) et `Calendrier` (2006-2046) filtrent `Faits` ; `Pays`, `Backtest`, `Anomalies`, `Controles`, `Journal` sont filtrés par `Indicateurs`. Toutes les mesures sont dans la table `Mesures`, rangées en dossiers (Courbes, Repères, Progrès, Textes, Atlas, Data Detective).

## Régénérer après une mise à jour des données de Noé
```bash
python powerbi/construire_powerbi.py python    # chemin du dossier python de Noé
```
Le script réécrit les CSV, l'Excel, le modèle et les pages.
