# 03 · Disposition du menu principal : prompt ChatGPT

Joindre les deux images de `prompts/refs/` (fond_pierre_runique.png, fond_hunt_vulture.png), puis coller :

```
I'm designing the main menu layout for a Skyrim Special Edition UI mod. Make a single 16:9 mockup (1920x1080) of the start screen. Use the first attached image as the full-screen background exactly as it is (an animated video plays there in game). The second image is another background from the same rotation: the layout must work on both.

Vision: the menu reads like an inscription cut into the bottom edge of a stone, not like a floating game menu. The background artwork owns the centre of the screen; the menu never covers it.

Layout:
- One horizontal row of menu items along the bottom of the screen, centred, sitting about 9% above the bottom edge: CONTINUE · NEW · LOAD · SETTINGS · CREDITS · QUIT
- Small, widely tracked capitals in a classic engraved serif (Trajan / Cinzel family), about 22 px high, warm bone white (#E8DFC8) at 75% opacity.
- Items separated by small hand-cut diamond marks, not by boxes or buttons. No panels, no frames, no background rectangles.
- A single thin hand-cut horizontal rule above the row, fading out at both ends, about 60% of the screen width.
- The selected item (CONTINUE) glows like an ember: full opacity, warm orange-gold (#FFB04A) with a soft glow, and two tiny rune-like ticks on either side of it. All other items stay quiet.
- A soft dark gradient rises from the bottom 20% of the screen so the text stays readable over bright frames; the rest of the image is untouched.
- Top-left corner, very small and faint (40% opacity): "NIRN'S GUTS — RENAISSANCE" in the same serif. Bottom-right corner, tiny and faint: the version number "1.5.97".
- No Skyrim dragon logo, no extra icons, no HUD elements, no character.

Style: minimal, dark, hand-made, like the Untarnished UI mod: restraint first, every element thin and quiet, so the animated background stays the star. Keep the background image recognisable and unchanged outside the bottom gradient.
```

## Pourquoi cette disposition
- Les sujets des vidéos (icônes Hunt, pierre runique) occupent le centre de l'écran. Une rangée en bas les laisse visibles.
- Le bas des fonds est presque toujours noir. Le léger dégradé suffit pour les images claires.
- Le style « inscription gravée » reprend la direction A (pierre runique) sans contredire Untarnished.

## Publication sur Nexus (à garder en tête)
- **La disposition** sera un `startmenu.swf` modifié à partir de celui d'Untarnished UI. On la publie comme un patch qui nécessite Untarnished, après avoir vérifié les permissions de son auteur.
- **Les vidéos Hunt** (Crytek) et les musiques de Nyghttones et de Nyghtfall ne sont pas publiables.
  - Pour une version publique : la pierre runique et Alduin, sur des images à nous, avec une musique libre de droits ou faite pour le mod.
