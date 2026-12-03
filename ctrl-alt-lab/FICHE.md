# Ctrl+Alt+Lab · Le Gardien, capteur de vitrine

**Lien direct** : https://verschuerenmidythomas-maker.github.io/souvenirs-de-2046/#atelier
**Équipe** : Thomas Verschueren-Midy, Thibault Lancelle, Noé Labbé, Nouhayla Hanfouri (École du Numérique by FGES, Lille)

## 1. L'objet en une phrase
**Le Gardien** est un petit boîtier connecté posé dans chaque vitrine du musée. Il mesure la **lumière**, l'**humidité** et la **température**, et prévient le conservateur **avant** qu'une œuvre fragile ne s'abîme. Dans notre musée de 2046, une œuvre mal conservée s'efface vraiment : le Gardien est donc au cœur du sujet.

| | |
|---|---|
| **Nom** | Le Gardien, capteur de vitrine |
| **Ce qu'il mesure** | Éclairement (lux), humidité relative (%), température (°C) |
| **Où** | Dans chaque vitrine. Démonstration : vitrine **S1-01**, salle « Explorer l'inconnu », œuvre « Atterrir sur une comète, 2014 » |
| **À quoi il sert** | Détecter une exposition qui abîme une œuvre (projecteur trop fort, air trop humide, chaleur) et alerter avant le dommage |
| **Pour qui** | Le conservateur du musée (alerte), le visiteur (il voit l'œuvre se protéger ou s'effacer) |

## 2. Matériel imaginé (crédible, composants courants)
| Rôle | Composant | Pourquoi |
|---|---|---|
| Cerveau et réseau | Microcontrôleur **ESP32** | Wi-Fi intégré, mode veille profonde entre deux mesures |
| Lumière | Capteur **BH1750** (bus I²C) | Mesure directement en lux, de 1 à 65 535 lx |
| Climat | Capteur **SHT31** (bus I²C) | Humidité ± 2 % et température ± 0,3 °C |
| Alerte locale | Diode verte / rouge | Visible par le personnel sans écran |
| Énergie | Batterie + veille | Une mesure par minute, le reste du temps en veille |

Chemin des données : capteurs → ESP32 → Wi-Fi → **jumeau numérique** (la page Atelier) → alerte au conservateur.

## 3. Les normes de conservation (seuils)
| Mesure | Norme | Au-delà |
|---|---|---|
| Lumière | **50 lx au plus** (œuvres fragiles : papier, textiles, photographies) | les pigments pâlissent |
| Humidité relative | **45 à 55 %** | trop humide : moisissures ; trop sec : fissures |
| Température | **18 à 22 °C** | accélère le vieillissement des matériaux |

## 4. Des données simulées crédibles
Sur le site, le jumeau numérique produit une mesure **chaque seconde** (une seconde de démo représente une minute réelle) :
- la valeur réglée par le curseur **plus un bruit de capteur réaliste** (± 2 lx, ± 0,4 % d'humidité, ± 0,15 °C) : les chiffres « vivent » comme sur un vrai capteur ;
- une **courbe d'historique** des 60 dernières mesures se met à jour toute seule.

En plus, le script `ctrl-alt-lab/simuler_gardien.py` génère **une journée complète** (1 440 mesures, `gardien_24h.csv` et `gardien_24h.png`) : vitrine éteinte la nuit, 40 à 48 lx pendant les heures d'ouverture, humidité qui monte légèrement avec les visiteurs, température qui suit la journée, puis un dépassement simulé à 15h12.

## 5. La réaction au seuil
Dès qu'une mesure sort de la norme :
1. la **diode passe au rouge** et le statut annonce la cause en clair (« lumière trop forte », « air trop humide », « trop chaud »…), lu aussi par les lecteurs d'écran (`aria-live`) ;
2. une ligne horodatée s'ajoute au **journal des alertes** (« Seuil dépassé : … Diode rouge, notification envoyée au conservateur ») ;
3. le **jumeau numérique agit sur le musée** : l'intégrité de l'œuvre baisse de 1,2 point par mesure, multiplié par la **gravité** (écart à la norme, plafonné à 3), et le tableau s'efface réellement à l'écran ;
4. quand tout revient dans les normes, l'effacement s'arrête et le journal note « Conditions revenues dans les normes ». L'œuvre se restaure ensuite dans le jeu « Vrai ou Futur ? ».

## 6. Le bouton « Simuler un dépassement »
Un clic suffit : un projecteur s'allume sur la vitrine (**320 lx**) et l'humidité grimpe (**72 %**). Toute la chaîne se déclenche : diode rouge, message, alerte au journal, œuvre qui s'efface. Dix secondes plus tard, le **conservateur intervient** (volets fermés, déshumidificateur relancé) et la vitrine revient aux normes, ce qui est aussi écrit dans le journal. Le bouton « Revenir aux normes » permet de le faire soi-même.

Dans la journée simulée, ce même dépassement dure 10 minutes : il suffit à faire perdre **35 % d'intégrité** à l'œuvre. C'est exactement ce que le Gardien doit empêcher.

## 7. Accessibilité et sobriété
- Curseurs utilisables au clavier, étiquettes et unités lisibles, alertes annoncées vocalement.
- L'état n'est jamais porté par la seule couleur : la diode est doublée d'un message texte.
- La simulation se met en pause quand l'onglet est caché ; le mode éco du site réduit les calculs.

## Texte de rendu (à coller sur la plateforme)
> **Le Gardien** est un capteur connecté imaginaire posé dans chaque vitrine du musée Souvenirs de 2046. Sur une carte ESP32, il mesure la **lumière** (BH1750, en lux), l'**humidité** et la **température** (SHT31), une fois par minute, et prévient le conservateur avant qu'une œuvre fragile ne s'abîme. Normes : 50 lx au plus, 45 à 55 % d'humidité, 18 à 22 °C.
>
> Dans l'Atelier du site, son **jumeau numérique** affiche des mesures en direct avec un bruit de capteur réaliste et un historique qui se met à jour tout seul. Dès qu'un seuil est dépassé, la diode passe au rouge, la cause s'affiche en clair, une alerte horodatée rejoint le **journal des alertes**, et l'œuvre de la vitrine (« Atterrir sur une comète, 2014 ») **s'efface réellement** à l'écran, d'autant plus vite que l'écart est grand.
>
> Le bouton **« Simuler un dépassement »** allume un projecteur (320 lx) et fait grimper l'humidité (72 %) : toute la réaction se déclenche, puis le conservateur intervient et la vitrine revient aux normes. Bonus : un script Python génère une journée complète de mesures crédibles (1 440 points, dépassement compris) dans le dépôt GitHub, dossier `ctrl-alt-lab/`.
