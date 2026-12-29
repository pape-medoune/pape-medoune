"""Génère assets/carte.svg : l'avatar et MEDOUNE pris dans un même Jeu de la vie.

Chaque image est réellement calculée avec les règles de Conway (B3/S23) ; une cellule
qui naît prend la couleur majoritaire de ses trois parents. La simulation est ensuite
rembobinée jusqu'au départ. Usage : python scripts/carte.py
"""
from collections import Counter
from html import escape
from pathlib import Path

MOT = "MEDOUNE"
# (texte, taille, graisse, couleur)
INFOS = [
    ("Mouhamedoune FALL", 20, 600, "#E6EDF3"),
    ("Développeur Full-Stack Web & Mobile", 15, 400, "#36BCF7"),
    ("Ingénieur Logiciel & DevOps", 15, 400, "#8B949E"),
    ("@ Marketing SAMBE · ElectroQC Longueuil", 15, 400, "#8B949E"),
]

POLICE = {
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
}

# Avatar : # contour | H cheveux | . peau | p pupille | o oeil | $ chaîne en or
# N : lettres du nom, en dégradé
COULEURS = {"#": "#E6EDF3", "H": "#B34FD1", ".": "#7A4522", "o": "#FFFFFF", "$": "#FFD43B", "N": "url(#d)"}
AVATAR = """
         H     H
    HH    H   H
      H #######
       #HHHHHHH#
    HH#HHHHHHHHH#
   H  #HHHHHHHHH#H
      #HH..H..H.# H
     H#.H..H..H.# H
    H #.HHHH..HH# H
     #...poH..po#
     #.....H....#
      #.........#
      #.....##..#
      #.........#
      #.........#
      #....###..#
      #.........#
      #........#
      #$..#####
      #.$.#
      #..$#
""".strip("\n").split("\n")

GENERATIONS = 40
PAUSE, AVANCE, FIN, RETOUR = 4.0, 0.15, 1.0, 0.035  # secondes
LARGEUR, HAUTEUR = 818, 272
PAS, COLS, LIGNES = 10, 79, 25
X0, Y0 = 14, 11
AVATAR_X, AVATAR_Y = 7, 2  # en cellules
NOM_X, NOM_Y = 30, 5
TEXTE_Y = 14  # à partir de cette ligne, la zone du texte reste vide


def graine():
    cellules = {
        (AVATAR_X + x, AVATAR_Y + y): c
        for y, ligne in enumerate(AVATAR)
        for x, c in enumerate(ligne)
        if c in COULEURS
    }
    for i, lettre in enumerate(MOT):
        for y, ligne in enumerate(POLICE[lettre]):
            for x, c in enumerate(ligne):
                if c == "1":
                    cellules[(NOM_X + i * 6 + x, NOM_Y + y)] = "N"
    return cellules


def dans_la_grille(x, y):
    return 0 <= x < COLS and 0 <= y < LIGNES and not (x >= NOM_X - 1 and y >= TEXTE_Y)


def suivante(vivantes):
    parents = {}
    for (x, y), couleur in vivantes.items():
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                if i or j:
                    parents.setdefault((x + i, y + j), []).append(couleur)
    return {
        c: vivantes[c] if c in vivantes else Counter(sorted(p)).most_common(1)[0][0]
        for c, p in parents.items()
        if dans_la_grille(*c) and (len(p) == 3 or (len(p) == 2 and c in vivantes))
    }


def trace(cellules, cote):
    return "".join(
        f"M{X0 + x * PAS} {Y0 + y * PAS}h{cote}v{cote}h-{cote}z" for x, y in sorted(cellules)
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
    par_couleur = {}
    for cellule, couleur in etat.items():
        par_couleur.setdefault(couleur, []).append(cellule)
    # Au départ, l'avatar est plein ; ensuite, un liseré sépare les cellules
    chemins = "".join(
        f'<path fill="{COULEURS[c]}" d="{trace(cellules, PAS if i == 0 and c != "N" else PAS - 1)}"/>'
        for c, cellules in sorted(par_couleur.items())
    )
    groupes.append(f'<g id="g{i}" class="f">{chemins}</g>')

texte_x, y, infos = X0 + NOM_X * PAS, 146, []
for contenu, taille, graisse, couleur in INFOS:
    y += taille + 7
    infos.append(
        f'<text x="{texte_x}" y="{y}" font-size="{taille}" font-weight="{graisse}" fill="{couleur}">{escape(contenu)}</text>'
    )

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{LARGEUR}" height="{HAUTEUR}" viewBox="0 0 {LARGEUR} {HAUTEUR}" role="img" aria-label="{escape(', '.join(i[0] for i in INFOS))}">
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}}
.f{{opacity:0;animation:{total:.2f}s step-end infinite}}
{"".join(css)}
@media (prefers-reduced-motion:reduce){{.f{{animation:none}}#g0{{opacity:1}}}}
</style>
<defs><linearGradient id="d" gradientUnits="userSpaceOnUse" x1="{texte_x}" y1="0" x2="{texte_x + (len(MOT) * 6 - 1) * PAS}" y2="0"><stop offset="0" stop-color="#C850D8"/><stop offset="1" stop-color="#36BCF7"/></linearGradient></defs>
<rect width="{LARGEUR}" height="{HAUTEUR}" rx="14" fill="#0D1117"/>
{chr(10).join(groupes)}
{chr(10).join(infos)}
</svg>
"""
sortie = Path(__file__).resolve().parent.parent / "assets" / "carte.svg"
sortie.write_text(svg, encoding="utf-8", newline="\n")
print(f"{sortie.name} : {len(svg) // 1024} Ko, boucle de {total:.1f} s")
