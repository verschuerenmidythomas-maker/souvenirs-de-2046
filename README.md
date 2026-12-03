# Souvenirs de 2046

**Le musée des réussites de l'Humanité (2006-2046)** — Nuit de l'Info 2026, sujet national 2026, École du Numérique by FGES (Lille).

🔗 **Visiter le musée** : https://verschuerenmidythomas-maker.github.io/souvenirs-de-2046/

> En 2046, il ne reste qu'un seul musée qui n'a jamais fermé. Ici, une réussite oubliée s'efface : à vous de restaurer la mémoire de l'Humanité.

## L'équipe
| Membre | Rôle pendant la nuit |
|---|---|
| Thomas Verschueren-Midy | Chef d'équipe, contenus, vérification des sources, rendus |
| Thibault Lancelle | Développement du site |
| Noé Labbé | Données et traitement Python |
| Nouhayla Hanfouri | Design, accessibilité, expérience utilisateur |

## Ce que contient le musée
- **6 salles, 30 tableaux génératifs** dessinés en canvas, qui s'effacent puis se restaurent ; cartels datés et sourcés, fictions 2046 signalées par un badge.
- **Passeport** du visiteur, 6 fragments de mémoire, **salle secrète**, **frise** chronologique.
- **Vrai ou Futur ?** : 20 affirmations réelles ou imaginées et sourcées.
- **Laboratoire d'expertise** : collez un texte, obtenez un score de fiabilité expliqué (règles + classifieur bayésien naïf) et sa marge d'incertitude.
- **Salon de jeu** : jetons de mémoire, roue de recommandation et bluff d'ORA, la guide IA du musée.
- **Cabinet des données** : indicateurs Our World in Data et contrôle de cohérence d'un résultat.
- **Atelier du Gardien** : jumeau numérique d'un capteur de conservation (température, humidité, lumière) qui réagit aux dépassements de seuil.

## Défis relevés
| Défi | Où le voir |
|---|---|
| Info ou intox ? Les maths et l'IA à l'épreuve | `#expertise` et `#vrai-ou-futur` |
| All in sur l'expérience utilisateur | `#salon` |
| Data Detective | `#donnees` |
| Ctrl+Alt+Lab | `#atelier` |
| Faire revenir une mascotte d'antan | ORA, sur toutes les pages |

## Contenu du dépôt
| Dossier | Contenu |
|---|---|
| `index.html` | Le site complet (un seul fichier), publié sur GitHub Pages |
| `python/` | Collecte Our World in Data, projections 2046 avec fourchettes, contrôles Data Detective (Noé) |
| `notebooks/` | `data_detective.ipynb` : l'enquête Data Detective complète, exécutée, et son journal de décisions |
| `powerbi/` | Tableau de bord Power BI « Salle des données » (projet PBIP + zip) |
| `excel/` | Catalogue Excel des 30 œuvres du musée |
| `ctrl-alt-lab/` | Fiche du capteur Gardien et simulation de 24 h de mesures (Ctrl+Alt+Lab) |

## Lancer le projet
Aucune installation : c'est **un seul fichier HTML** sans dépendance ni serveur.
```bash
git clone https://github.com/verschuerenmidythomas-maker/souvenirs-de-2046
cd souvenirs-de-2046
# ouvrir index.html dans un navigateur, ou :
python3 -m http.server 8000   # puis http://localhost:8000
```
Mise en ligne : GitHub Pages (branche `main`, racine).

## Accessibilité et sobriété
- Navigation complète au clavier, lien d'évitement, focus visible, attributs ARIA, annonces `aria-live`.
- Contrastes AA, aucune information portée par la seule couleur.
- Animations coupées si `prefers-reduced-motion`, **mode éco** (moins de calculs, résolution réduite).
- Pas de compte, pas de cookie, pas de traceur ; la progression reste dans le navigateur (`localStorage`).

## Sources
Chaque vitrine cite son institution : ESA, NASA, Event Horizon Telescope, CERN, LIGO, PNUE, AIE, OMS, ONU, GNU, Internet Archive, Europeana, Our World in Data. Les éléments datés de 2031 à 2046 sont des **fictions de l'équipe** et sont présentés comme telles.

## Licence
Code sous licence **MIT** (voir `LICENSE`). Les données Our World in Data sont sous licence CC BY 4.0.
