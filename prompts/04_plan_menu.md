# 04 · Menu principal : plan de construction

Décisions (2026-11-03) :
- **Base** : patch du `startmenu.swf` d'Untarnished UI, qui vient de Dear Diary DM. Pour publier, il faut la permission des auteurs d'Untarnished et de Dear Diary DM.
- **Tiroir** : au départ, seul le trait vertical en bas à gauche est visible.
  - Il s'ouvre de gauche à droite à la première touche, au premier clic, ou quand la souris passe sur le trait.
  - Il se referme vers la gauche après 15 s sans action.
- **Titre** : placé dans le tiers supérieur, au-dessus du sujet des vidéos. Il passe à 20 % d'opacité quand le menu s'ouvre et revient quand il se referme.
- Le reste suit le cahier des charges : couleurs froides (#E5F0F5), séparateurs fins, gouttes uniquement sous « NIRN'S GUTS », version 1.5.97 en bas à droite.

## Étapes
1. **Titre en image** (PNG transparent, puis bitmap dans le swf) :
   - « NIRN'S GUTS » en capitales serif espacées, avec une lueur de brume et de longues gouttes de givre fines ;
   - « RENAISSANCE » plus petit, encadré de deux traits fins, sans gouttes.
   - Police : **Cinzel** (licence libre OFL, donc publiable).
2. **Liste horizontale** : dans `Shared.CenteredScrollingList.UpdateList`, les boutons sont placés en `_x` (largeur du texte plus une marge) au lieu de `_y`, avec un séparateur « | » entre eux.
   - Les touches gauche et droite remplacent haut et bas.
   - L'entrée sélectionnée est blanc glacé avec un léger halo bleu ; les autres sont bleu-blanc atténué.
3. **Tiroir** : un trait vertical permanent, et un masque qui découvre la rangée de gauche à droite (environ 0,45 s, avec un ralenti à la fin).
   - L'état « Appuyez sur une touche » du jeu sert d'état fermé.
   - Une minuterie de 15 s referme le menu.
4. **Police du menu** : Cinzel est intégrée au swf. Les noms des boutons (`$CONTINUE`…) restent ceux du jeu, donc ils s'affichent dans sa langue.
5. **Tests en jeu** : clavier, manette, souris, écran des sauvegardes, confirmation « Nouvelle partie ».
6. **Paquet Nexus** : le `startmenu.swf` du patch, le titre et un fichier lisez-moi. Les vidéos Hunt et les musiques sous copyright sont exclues.

Outils : JPEXS FFDec (`E:/Softwares/JPEXS`), Java 17, Python/PIL pour le titre. Copie de travail dans `build/swf/`.
