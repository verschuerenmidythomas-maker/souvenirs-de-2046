"""
simuler_gardien.py : 24 h de mesures simulées du Gardien (vitrine S1-01), une mesure par minute.

Même logique que le jumeau numérique du site (#atelier) :
  - lumière (lx) : vitrine éteinte la nuit, 40-48 lx pendant l'ouverture (10h-18h), bruit ±2 lx ;
  - humidité relative (%) : 50 % ± oscillation lente liée aux visiteurs, bruit ±0,4 ;
  - température (°C) : 19,5 °C la nuit, 21 °C l'après-midi, bruit ±0,15 ;
  - à 15h12, « Simuler un dépassement » : projecteur à 320 lx et humidité à 72 % ;
    l'alerte part, le conservateur intervient, retour aux normes en 10 minutes.
Règles : lumière ≤ 50 lx ; humidité 45-55 % ; température 18-22 °C.
Intégrité de l'œuvre : -1,2 point par minute hors normes, multiplié par la gravité (plafonnée à 3).

Sortie : gardien_24h.csv et gardien_24h.png
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parent
rng = np.random.default_rng(2046)
minutes = pd.date_range("2046-06-12 00:00", periods=24 * 60, freq="min")
h = minutes.hour + minutes.minute / 60

ouvert = (h >= 10) & (h < 18)
lux = np.where(ouvert, 44 + 4 * np.sin((h - 10) / 8 * np.pi), 0) + rng.uniform(-2, 2, len(h)) * ouvert
hr = 50 + 1.8 * np.sin((h - 9) / 24 * 2 * np.pi) + 1.2 * ouvert * np.sin((h - 10) / 8 * np.pi) + rng.uniform(-0.4, 0.4, len(h))
temp = 19.5 + 1.5 * np.clip(np.sin((h - 8) / 16 * np.pi), 0, None) + rng.uniform(-0.15, 0.15, len(h))

pic = (h >= 15.2) & (h < 15.2 + 10 / 60)
lux = np.where(pic, 320 + rng.uniform(-2, 2, len(h)), lux).clip(0)
hr = np.where(pic, 72 + rng.uniform(-0.4, 0.4, len(h)), hr)

grav = np.maximum(0, lux - 50) / 150 + np.maximum(0, np.abs(hr - 50) - 5) / 15 + np.maximum(0, np.abs(temp - 20) - 2) / 6
integrite = 100 - np.cumsum(1.2 * np.minimum(3, grav))

df = pd.DataFrame({"horodatage": minutes, "lumiere_lx": lux.round(0), "humidite_pct": hr.round(1),
                   "temperature_c": temp.round(1), "gravite": grav.round(3), "integrite_pct": integrite.round(1)})
causes = lambda r: ", ".join(c for c, ok in [("lumière trop forte", r.lumiere_lx > 50),
                                            ("air trop humide", r.humidite_pct > 55), ("air trop sec", r.humidite_pct < 45),
                                            ("trop chaud", r.temperature_c > 22), ("trop froid", r.temperature_c < 18)] if ok)
df["alerte"] = df.apply(causes, axis=1)
df.to_csv(ICI / "gardien_24h.csv", index=False, encoding="utf-8-sig", sep=";", decimal=",")

fig, ax = plt.subplots(4, 1, figsize=(11, 8), sharex=True)
for a, col, seuil, coul, titre in [(ax[0], "lumiere_lx", (None, 50), "#B8923A", "Lumière (lx)"),
                                   (ax[1], "humidite_pct", (45, 55), "#0B7F96", "Humidité relative (%)"),
                                   (ax[2], "temperature_c", (18, 22), "#4B1C1E", "Température (°C)"),
                                   (ax[3], "integrite_pct", (None, None), "#1D1A16", "Intégrité de l'œuvre (%)")]:
    a.plot(df.horodatage, df[col], color=coul, lw=1.2)
    for s in seuil:
        if s is not None:
            a.axhline(s, color="#A3271F", ls="--", lw=.8)
    a.set_ylabel(titre, fontsize=8)
    a.spines[["top", "right"]].set_visible(False)
    a.axvspan(df.horodatage[pic].min(), df.horodatage[pic].max(), color="#A3271F", alpha=.12)
ax[0].set_title("Le Gardien · vitrine S1-01 · 24 h simulées (pointillés rouges = normes, bande rouge = dépassement simulé)",
                fontsize=10, fontweight="bold")
plt.tight_layout()
plt.savefig(ICI / "gardien_24h.png", dpi=130)
n_alertes = (df.alerte != "").sum()
print(f"{len(df)} mesures, {n_alertes} minutes hors normes, intégrité finale {df.integrite_pct.iloc[-1]:.1f} %")
