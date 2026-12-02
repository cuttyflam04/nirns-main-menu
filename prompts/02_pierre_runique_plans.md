# 02 · La pierre runique : tableau des plans

Style : un menhir de granit gravé, avec un serpent d'Urnes peint à l'ocre rouge et ses runes du futhark. Éclairage du feu par en bas, rendu en relief (carte de hauteur, normales, lumière qui bouge). Un seul style du début à la fin.

Couleurs : granit `#3a3632` / `#8a8275`, ocre `#9c3520`, suie `#141210`, braise `#ffb04a`.

Personnages : aucun. Le sujet, c'est la pierre et son serpent.

Musique : un morceau de *Bloodrush* (Nyghttones). Chaque geste tombe sur un temps.

| Temps | Ce qu'on voit | Ce qui se passe | Caméra | Texte | Technique |
|---|---|---|---|---|---|
| 0–3 | une braise | Une braise tombe dans le noir, rebondit sur le pied de la pierre et souffle une première lueur. | fixe | | pierre_runique.py |
| 3–7 | la tête du serpent, en gros plan | La lueur remonte et révèle l'œil gravé. L'ocre s'imbibe dans le creux de l'œil. | lent zoom avant | | pierre_runique.py |
| 7–12 | le flanc gauche du serpent | Les runes s'embrasent une à une, sur les temps, en remontant la bande. | panoramique vertical qui suit le feu | | pierre_runique.py |
| 12–16 | le menhir entier | Sur le temps fort, les runes du sommet s'embrasent en cascade et la pierre entière apparaît. | recul | | pierre_runique.py |
| 16–20 | la bande du serpent | Une vague de peinture fraîche court le long du serpent jusqu'à la tête, et l'œil s'allume. | fixe | | pierre_runique.py |
| 20– (boucle) | le menhir, avec le menu dans son inscription | Le feu vacille et déplace les ombres du relief. Les runes battent au rythme des tambours, les braises montent, la fumée passe. | fixe (le menu doit rester lisible) | | pierre_runique.py |

Vérifications :
- On ouvre sur un objet en action (la braise), pas sur un titre.
- Le même objet (la pierre et son serpent) tient du début à la fin.
- La caméra varie : fixe, zoom avant, panoramique, recul, fixe. Elle ne zoome pas trois fois de suite.
- Il y a un seul coup fort (la cascade du sommet).
