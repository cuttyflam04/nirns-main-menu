# Nirn's Main Menu — notes

## But
Refonte du menu principal de Skyrim SE : boutons minimalistes d'Untarnished UI, avec derrière une série de vidéos animées façon gravure (encre blanche sur noir, rai de lumière, touches de rouge), inspirées des animations d'atouts de Hunt: Showdown, mais sur le thème de Mundus et Nirn.

## Outils
- **Main Menu Video** (160238, powerofthree, [code source](https://github.com/powerof3/MainMenuVideo)) : c'est l'outil retenu le 2026-11-02.
  - Les vidéos vont dans `Data/MainMenuVideo`. Mod MO2 préparé : `mods/Nirn's Main Menu - Videos`.
  - Le réglage `iPlaybackMode` est dans `SKSE/Plugins/po3_MainMenuVideo.ini` : 0 = jouer une fois, 1 = vidéo suivante, 2 = boucle. Garder **2 (boucle)**. En mode « une fois », la vidéo disparaît à la fin : il ne garde pas la dernière image.
  - La vidéo démarre dès le premier écran de chargement, avant que le menu n'apparaisse. L'intro peut donc être déjà passée en partie : c'est pour ça que la longue pause finale sert.
  - Il dessine par-dessus `MainMenu::PostDisplay`, tout comme Start NG : ne pas activer les deux en même temps.
- **Start NG** (193187) : abandonné.
  - Les fonds personnalisés ont été refusés parce que Main Menu Save Game Background (168366) intercepte déjà le dessin du fond. Voir `StartNG.log` : « Background installation refused ».
  - Les boutons principaux ne se déplacent qu'en bloc, c'est voulu par l'auteur.
- **Boutons un par un** : aucun mod ne le permet. Il faut modifier `Untarnished UI/interface/startmenu.swf` avec JPEXS FFDec.
- Les dessins seront générés par IA par l'utilisateur (ChatGPT Go). Je m'occupe de l'animation et de l'export.

## Recette « animation puis pause »
On ne connaît pas la durée du chargement, donc chaque vidéo est faite de deux parties :
1. l'animation (10 à 30 s) ;
2. sa dernière image, tenue environ 20 minutes, avec une lumière qui « respire » (±2 % de luminosité sur un cycle de 7 s) et un grain léger.

Si Start NG relance la vidéo en boucle, l'animation ne recommence qu'au bout de 20 minutes.

Coût : environ 20 Mo pour 6 minutes de pause. Ne pas monter le grain : avec `noise=alls=5`, la vidéo de 6 minutes pesait 170 Mo.

```bash
ffmpeg -i intro.mp4 -loop 1 -framerate 30 -t 1200 -i last.png -filter_complex "[0:v]fps=30,format=yuv420p,setsar=1[a];[1:v]format=yuv420p,eq=brightness='0.02*sin(2*PI*t/7)':eval=frame,noise=alls=2:allf=t,setsar=1[b];[a][b]concat=n=2:v=1:a=0[v]" -map "[v]" -an -c:v libx264 -preset medium -crf 22 -g 60 -pix_fmt yuv420p -movflags +faststart out.mp4
```

La dernière image s'extrait avec : `ffmpeg -sseof -0.1 -i intro.mp4 -frames:v 1 -update 1 last.png`

## Recette v2 « pause vivante » (remplace la v1, le 2026-11-02)
Test en jeu de la v1 : 30 images/s réelles pour 30 attendues, donc la lecture n'est pas en cause. Mais une image figée juste après une animation coupée en plein mouvement donne l'impression que le jeu rame.

Nouvelle pause : une boucle sans couture de 10 s rendue par `tools/idle_loop.py`, avec de la poussière qui monte dans le rai de lumière et une lumière qui respire. Assemblage par le démultiplexeur concat de ffmpeg, en `-c copy` : intro + fondu d'entrée (`--fade-in`) + boucle ×118. Durée 20 min, 124 Mo.

Lancer le script avec `PYTHONPATH=E:/FDM/AI Projects/Claude/outils/pylibs` (numpy et Pillow sont installés là, car C: est plein). Encoder l'intro avec les mêmes réglages que le script (crf 18, profil high, level 4.1, g 60) pour que la concaténation en copie fonctionne.

Son : Main Menu Video ne coupe la musique du menu de Skyrim que si la vidéo a une piste son (`bPlayAudio = true`). Toujours ajouter une piste, même silencieuse :
`ffmpeg -i v.mp4 -f lavfi -i anullsrc=r=48000:cl=stereo -map 0:v -map 1:a -c:v copy -c:a aac -b:a 64k -shortest out.mp4`

Bande son du test (dans `build/`) : le son d'origine sur l'animation, puis un bourdon sombre tiré du même son.
- Fabrication du bourdon : 4 s du son, ralenties 8 fois (`atempo` ×3), filtrées en passe-bas, avec de l'écho, puis bouclées sur 24 s en fondant les 6 s suivantes dans le début.
- v2 (coupure sèche à 15 s corrigée) :
  - le son d'origine s'éteint en fondu entre 14,4 et 15,02 s ;
  - une queue de réverbération (les 3 dernières secondes avec des échos multiples, `tail.wav`, +4 dB) démarre à 12 s ;
  - un « pont » (14,3–15,02 s ralenties 8 fois, `bridge.wav`, +6 dB) démarre à 14,5 s ;
  - le bourdon (+7 dB) entre en fondu de 8 s dès 10 s.
  
  Mesure : −15 dB à 14,5 s, −19 à 15 s, −22 à 16 s, −25 à 17 s, puis stable autour de −25/−26.
  
  Pour un pont, prendre le son **après** le dernier impact : sinon l'impact ralenti fait un nouveau pic.

Pour les vraies vidéos : l'animation doit finir sur une pose au repos, sinon le passage à la pause ressemble à un gel de l'image.

## Vidéo 01 : Alduin, version 2 « marionnette » (2026-11-02)
Retour en jeu sur la v1 (une image avec une simple apparition à l'encre) :
- elle paraît figée, parce que Main Menu Video démarre au premier chargement (environ 36 s) et que l'animation de 21 s est finie avant le menu ;
- les boutons d'Untarnished sont **centrés**, donc par-dessus le dragon.

L'utilisateur refuse la vidéo IA (trop incohérente) : seules les **images** IA sont acceptées. Il garde Main Menu Video. Le placement des boutons sera fait plus tard.

Méthode v2 : des pièces découpées animées en code, comme les animations de Hunt.
- **Pièces** demandées à ChatGPT dans la même conversation, pour garder le style :
  - un segment de corps droit (`nirn_body.png`) ;
  - la tête de profil, tournée vers la gauche (`nirn_head.png`) ;
  - une aile, attachée en bas à gauche (`nirn_wing.png`) ;
  - le gros plan de l'œil.
- **`tools/prep_layers.py`** :
  - `body` : trouve la longueur de répétition (1232 px), puis coud la bande le long du chemin le moins visible. Le raccord est invisible.
  - `piece` : masque de silhouette plein (seuil, fermeture des trous, remplissage depuis le bord), pour que le noir entre les hachures cache bien ce qui est derrière.
- **`tools/puppet_alduin.py`** : toute la scène est une fonction du temps.
  - L'anneau est la bande enroulée en cercle (5 longueurs de bande sur le tour). Le corps glisse dans le sens horaire vers la gueule.
  - Les ailes se déploient avec un dépassement, puis respirent en se pliant (les pointes suivent en retard).
  - La tête mord à 5,8 s, puis respire. L'œil pulse et cligne à 17 s dans la boucle.
  - Fumée gravée : lignes de contour d'un bruit périodique de basse fréquence.
  - Braises, et rai de lumière en fines lignes.
  - Ouverture : le gros plan de l'œil rétrécit et se pose sur l'œil de la tête.
  - Ouverture de 22 s, puis boucle de 30 s parfaite (images à 22 s et à 52 s identiques au pixel près).
- **Son** : *Nox Eterna* à partir de 21,5 s, pour que son entrée tombe sur la morsure. Le bourdon de *Descend* entre à 10,5 s.

## Vidéo 02 : La pierre runique (2026-11-03), `output/02_pierre_runique.mp4`, 2 min 01, 115 Mo, installée dans MO2
Avis sur Alduin v2 : réussi, mais le style, la mise en scène et la musique restent « banals ». L'utilisateur a ajouté les skills huashu-art-motion et anthropic-art, et le dossier de musique *Bloodrush* (Nyghttones, dark folk).

Méthode :
- Trois directions proposées en image fixe (`output/directions/`, script `tools/directions.py`) : A pierre runique, B théâtre d'ombres, C encre tremblée (anthropic-art avec une palette nordique). **L'utilisateur a choisi A.**
- Tableau des plans : `prompts/02_pierre_runique_plans.md`.
- Analyse musicale : `tools/beats.py`. *Bloodrush* est à 75,2 BPM (un temps toutes les 0,798 s, une mesure toutes les 3,19 s), et les tambours entrent à 12,77 s (début de la mesure 5).
- Moteur `tools/pierre_runique.py` :
  - le relief est calculé en double résolution (carte de hauteur, normales, albédo du granit avec ses cristaux) ;
  - le serpent d'Urnes est un tube qui s'affine vers la queue, avec un ornement d'Urnes et un œil en amande ;
  - les runes du futhark sont gravées en creux, chacune avec son identifiant ;
  - la caméra se déplace par images-clés en suivant les mesures.
- Réaction à la musique : l'enveloppe des basses (35 à 170 Hz) du vrai morceau donne 198 coups détectés. Chaque coup après 12,77 s lance une pulsation de feu qui court le long du serpent, de la queue à la tête. La lumière du feu vacille et réagit aux coups. L'œil s'allume à 19,15 s.
- Une tache de suie au centre de la pierre garde le menu Untarnished lisible. Le cadrage final est à ×1,12.
- Le fichier se termine par un fondu au noir : Main Menu Video le relance et le cycle repart sur la braise qui tombe. La musique est la piste d'origine en continu de 0 à 121 s (pas de boucle audio).

### Pierre runique v2 (demande de l'utilisateur après avoir vu la v1 : « fucking excellent »)
- Le serpent démarre tout de suite, sans la braise. La tête sort du bout de la queue et fait le tour du bord de la pierre. Le corps gravé apparaît derrière elle comme une traînée. La caméra suit la tête.
- La morsure tombe sur l'entrée des tambours (12,77 s), puis la caméra recule.
- Les runes s'allument une par une, de la queue à la tête, entre 13 et 18,6 s, avec un petit éclat chacune. L'œil s'allume à 19,15 s. Les pulsations des tambours ne commencent qu'après.
- Technique :
  - deux jeux de cartes, la pierre nue (`N0`, `alb0`) et la pierre gravée (`N1`, `alb1`) ;
  - un masque de traînée calculé depuis la carte de longueur le long du chemin ;
  - la tête est une pièce en relief à part, posée sur le chemin avec un angle égal à la tangente moins π, et ses normales tournent avec elle.
- Défauts de la v2, corrigés en v3 (`output/02_pierre_runique_v3.mp4`) :
  - le bout de cou ajouté à la tête faisait une couture : il est retiré, et la traînée se prolonge de 20 px sous la tête ;
  - la lueur au bout de la traînée faisait un rectangle orange : elle passe à 0,45, est placée 45 px derrière la tête et s'éteint à l'arrivée ;
  - le grain du relief de la tête passe de 0,30 à 0,12, pour une tête lisse et peinte comme le corps.

## Série Hunt (2026-11-03), `output/hunt/`, usage privé, script `tools/hunt_batch.sh`
- **Sources** : 19 clips en 1080p30, à 1,8–3,7 Mbit/s en H.264. YouTube ne propose rien au-dessus de 1080p.
  - Les débits affichés par `yt-dlp -F` pour les formats m3u8 sont des estimations gonflées. Le 614 est en fait le même VP9 que le 248 (environ 2,5 Mbit/s), et le 270 le même H.264 que le 137.
  - 12 clips existent en VP9 : ils sont retéléchargés dans `sources/hunt_vp9/` et refaits avec `SRC=… OUT=… bash tools/hunt_batch.sh <id>`. Le gain est léger (hachures un peu plus nettes).
  - Les 7 autres (01, 02, 03, 07, 10, 12, 16) n'existent qu'en H.264, déjà au meilleur débit : on garde les anciens fichiers.
  - Le chemin passé à ffmpeg doit commencer par `E:/`, pas par `/e/`.
- **Structure des clips** : l'animation de l'icône, puis un fondu vers une carte « Traits », puis du gameplay sous-titré. On coupe au début du fondu.
  - Le point de coupe est repéré par le creux de luminosité (YAVG), car le fondu n'est pas vu comme un changement de plan.
  - Seul #12 ne contient que l'animation.
- **Pause** :
  - les 150 dernières images de l'animation, bouclées sans couture : les 36 dernières images se fondent dans les 36 premières ;
  - la boucle dure 3,8 s ;
  - l'intro s'arrête 36 images avant la coupe, pour enchaîner sans saut sur la boucle.
  - Vérification : aucun pic de différence entre images aux raccords.
- **Cycle** : environ 5 min (`IDLE=300`), puis Main Menu Video relance le fichier.
- **Son** : la recette du test, qui place le bourdon, la queue de réverbération et le pont par rapport à la durée de l'intro.
- **Fichier** : environ 64 Mo par vidéo, pour 35 s de calcul.
- Utiliser `ffmpeg -nostdin` dans une boucle `while read`, sinon ffmpeg avale la liste.
- **Installé dans MO2 le 2026-11-03** : 20 vidéos (la pierre runique et les 19 Hunt), 3,0 Go.
  - `iPlaybackMode` passe à 1, « vidéo suivante ». Main Menu Video mélange la liste à chaque lancement (`std::ranges::shuffle` dans `Manager.cpp`).
  - La touche Tab passe à la vidéo suivante.

## Menu principal v1 (2026-11-03), mod MO2 « Nirn's Main Menu - Interface »
- Cahier des charges : la maquette ChatGPT, plus les choix de l'utilisateur (voir `prompts/04_plan_menu.md`) : patch d'Untarnished, tiroir qui se referme après 15 s, titre placé haut et estompé à 20 % quand le menu est ouvert.
- **Titre** : `tools/title.py` (police Cinzel OFL, dans `sources/fonts/cinzel/`). Les gouttes partent seulement des lettres de « NIRN'S GUTS » et sont arrêtées avant la seconde ligne.
- **Images du menu** : `tools/menu_assets.py` (libellés normal et sélectionné, trait, séparateur), dessinées en 1080p puis réduites à 2/3 dans le menu, dont la scène fait 1280×720.
- **Construction** : `tools/build_menu.py`.
  - Le code `tools/nirn_menu.as` est injecté dans le `StartMenu.as` d'Untarnished, puis recompilé avec `ffdec -importScript`. Le script vérifie ensuite en décompilant que le code est bien là.
  - Chaque PNG devient un petit swf avec `ffdec -replace startmenu_logo.swf … 9 image.png`.
  - Le tout est écrit dans le mod MO2, avec `interface/startmenu.swf` et `interface/nirnmainmenu/*.swf`.
- **Principe** : la liste d'origine (`MainList`) reste active mais hors de l'écran (x = −5000). Elle gère toujours la sélection, les sons et les appels au jeu.
  - Notre rangée copie seulement son état : `selectedIndex`, et `disabled` pour griser.
  - Gauche et droite sont converties en haut et bas dans `handleInput`, puis haut et bas sont ignorées.
  - Une première touche ouvre le tiroir sans rien déclencher, et Tab (Échap) le referme.
  - Le clic, ou la souris près du trait (x < 170, y > 590), ouvre aussi le tiroir.
- **Priorité MO2** : le mod doit gagner sur Untarnished (ligne 171 de modlist.txt) et sur Dear Diary Dark Mode (ligne 191).
- Pas encore testé en jeu. Les libellés sont en images anglaises, donc pas traduits.

## Enquête « qualité basse en jeu » (2026-11-16)
- **Décodage du jeu** : Main Menu Video passe par OpenCV et Media Foundation, avec accélération matérielle (DXVA), puis copie l'image sans la redimensionner. Le jeu et l'écran sont en 1920×1080, et le journal ne contient aucune ligne « Scaling ».
- **Reproduction** : `tools/msmf_check.py` décode comme le jeu et compare avec ffmpeg (opencv-python, dans `outils/pylibs`).
  - Hunt Shadow : 51–52 dB avant et après le raccord. Le mélange d'en-têtes entre l'intro et la boucle (`pic_init_qp` −8 / −5) est donc sans effet.
  - Pierre runique : 38–44 dB, environ 1 niveau sur 255 plus sombre. Le fichier n'est pas balisé, mais BT.601 et BT.709 donnent le même écart. Invisible.
- **Mes réencodages** face aux sources : 50–51 dB, une perte négligeable.
- ReShade est présent dans le dossier du jeu, mais `dxgi.dll` est désactivé.
- **Conclusion provisoire** : le jeu montre fidèlement les fichiers. Si certaines vidéos paraissent mauvaises, c'est la compression YouTube des sources (2,5–3,8 Mbit/s) qui se voit en plein écran 1080p. Reste à savoir quelles vidéos et quel défaut voit l'utilisateur.
- **À faire pour les prochains encodages** : baliser les couleurs (`-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv`) et garder les mêmes réglages pour l'intro et la boucle.

## Tests (`tests/`, usage privé, faits à partir d'un clip de Hunt)
- `test_idle_vivant_20min.mp4` : la recette v2, installée dans le mod MO2.
- `test_fin_25s.mp4` : 15 s d'animation, puis 10 s de pause. Sert à voir ce que Start NG affiche à la fin d'une vidéo quand la boucle est coupée.
- `test_pause_20min.mp4` : 15 s d'animation, puis 20 minutes de pause (73 Mo).
