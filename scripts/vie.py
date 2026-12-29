"""Génère assets/vie.svg : MEDOUNE sert de première génération au Jeu de la vie.

Chaque image est réellement calculée avec les règles de Conway (B3/S23), puis la
simulation est rembobinée jusqu'au nom. Usage : python scripts/vie.py [MOT]
"""
import sys
from collections import Counter
from pathlib import Path

MOT = (sys.argv[1] if len(sys.argv) > 1 else "MEDOUNE").upper()
POLICE = {
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
}
if inconnues := set(MOT) - set(POLICE):
    sys.exit(f"Lettres absentes de POLICE : {', '.join(sorted(inconnues))}")

GENERATIONS = 36
PAUSE, AVANCE, FIN, RETOUR = 3.0, 0.16, 1.0, 0.03  # secondes
LARGEUR, HAUTEUR, BARRE = 818, 300, 44
PAS = 13
COLS, LIGNES = (LARGEUR - 20) // PAS, (HAUTEUR - BARRE - 14) // PAS
X0 = (LARGEUR - COLS * PAS) / 2
Y0 = BARRE + (HAUTEUR - BARRE - LIGNES * PAS) / 2


def graine():
    dx, dy = (COLS - (len(MOT) * 6 - 1)) // 2, (LIGNES - 7) // 2
    return {
        (dx + i * 6 + x, dy + y)
        for i, lettre in enumerate(MOT)
        for y, ligne in enumerate(POLICE[lettre])
        for x, c in enumerate(ligne)
        if c == "1"
    }


def suivante(vivantes):
    voisins = Counter(
        (x + i, y + j)
        for x, y in vivantes
        for i in (-1, 0, 1)
        for j in (-1, 0, 1)
        if i or j
    )
    return {
        (x, y)
        for (x, y), n in voisins.items()
        if (n == 3 or (n == 2 and (x, y) in vivantes)) and 0 <= x < COLS and 0 <= y < LIGNES
    }


def trace(cellules):
    c = PAS - 2
    return "".join(
        f"M{X0 + x * PAS + 1:g} {Y0 + y * PAS + 1:g}h{c}v{c}h-{c}z" for x, y in sorted(cellules)
    )


etats = [graine()]
for _ in range(GENERATIONS):
    etats.append(suivante(etats[-1]))

# Fenêtres d'affichage de chaque génération : une à l'aller, une au retour.
fenetres, t = [[] for _ in etats], 0.0
aller = [(i, PAUSE if i == 0 else FIN if i == GENERATIONS else AVANCE) for i in range(GENERATIONS + 1)]
for i, duree in aller + [(i, RETOUR) for i in range(GENERATIONS - 1, 0, -1)]:
    fenetres[i].append((t, t + duree))
    t += duree
total = t

css, groupes = [], []
for i, etat in enumerate(etats):
    points = {0: 0}
    for debut, fin in fenetres[i]:
        points[debut / total * 100] = 1
        points[fin / total * 100] = 0
    points[100] = 0
    cles = "".join(f"{p:.3f}%{{opacity:{o}}}" for p, o in sorted(points.items()))
    css.append(f"@keyframes k{i}{{{cles}}}#g{i}{{animation-name:k{i}}}")
    groupes.append(
        f'<g id="g{i}" class="f"><path d="{trace(etat)}"/>'
        f'<text x="{LARGEUR - 22}" y="29" text-anchor="end" fill="#8B949E">gen {i:02d} · pop {len(etat):03d}</text></g>'
    )

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{LARGEUR}" height="{HAUTEUR}" viewBox="0 0 {LARGEUR} {HAUTEUR}" role="img" aria-label="{MOT} évolue selon le Jeu de la vie de Conway, puis revient à son état de départ">
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:14px}}
.f{{opacity:0;animation:{total:.2f}s step-end infinite}}
{"".join(css)}
@media (prefers-reduced-motion:reduce){{.f{{animation:none}}#g0{{opacity:1}}}}
</style>
<defs><linearGradient id="d" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{LARGEUR}" y2="0"><stop offset="0" stop-color="#C850D8"/><stop offset="1" stop-color="#36BCF7"/></linearGradient></defs>
<rect x="1" y="1" width="{LARGEUR - 2}" height="{HAUTEUR - 2}" rx="14" fill="#0D1117" stroke="url(#d)" stroke-width="2"/>
<circle cx="26" cy="24" r="6" fill="#FF5F57"/><circle cx="46" cy="24" r="6" fill="#FEBC2E"/><circle cx="66" cy="24" r="6" fill="#28C840"/>
<text x="{LARGEUR / 2:g}" y="29" text-anchor="middle" fill="#8B949E">./vie --graine {MOT}</text>
<line x1="1" y1="{BARRE}" x2="{LARGEUR - 1}" y2="{BARRE}" stroke="#30363D"/>
<path d="{trace(etats[0])}" fill="url(#d)" opacity=".12"/>
<g fill="url(#d)">
{chr(10).join(groupes)}
</g>
</svg>
"""
sortie = Path(__file__).resolve().parent.parent / "assets" / "vie.svg"
sortie.write_text(svg, encoding="utf-8", newline="\n")
print(f"{sortie.name} : {len(svg) // 1024} Ko, boucle de {total:.1f} s, populations {[len(e) for e in etats][::10]}")
