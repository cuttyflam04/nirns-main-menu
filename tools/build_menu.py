"""Build the Nirn's Guts start menu patch.

1. inject tools/nirn_menu.as into the Untarnished UI StartMenu.as and recompile with JPEXS
2. turn every PNG of build/menu_assets into a small SWF (shape replaced by the bitmap)
3. write the MO2 mod folder "Nirn's Main Menu - Interface"
Usage: python build_menu.py
"""
import os, re, shutil, subprocess

ROOT = "E:/FDM/AI Projects/Claude/Projects/Nirn's Main Menu"
JAR = "E:/Softwares/JPEXS/ffdec.jar"
B = f"{ROOT}/build/swf"
ASSETS = f"{ROOT}/build/menu_assets"
MOD = "E:/Games/Nirn's Guts - Renaissance/mods/Nirn's Main Menu - Interface"

def ffdec(*args):
    r = subprocess.run(["java", "-jar", JAR, *args], capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    if r.returncode != 0 or "error" in out.lower():
        raise SystemExit(f"JPEXS: {' '.join(args[:2])}\n{out[-2000:]}")
    return out

sizes = {l.split()[0]: (int(l.split()[1]), int(l.split()[2])) for l in open(f"{ASSETS}/sizes.txt") if l.strip()}
from PIL import Image
tw, th = Image.open(f"{ASSETS}/title.png").size

k = 2 / 3                                   # 1080p -> 1280x720 stage
consts = {
    "TITLE_X": round(640 - tw * k / 2, 2), "TITLE_Y": round(0.20 * 720 - th * k / 2, 2),
    "RULE_X": round(70 * k, 2), "RULE_Y": round(945 * k, 2),
    "ROW_X": round(150 * k, 2), "ROW_Y": round((990 - sizes["lbl_continue_n"][1] / 2) * k, 2),
}
widths = "\n".join(f'      if(strKey == "{n}")\n      {{\n         return {sizes[f"lbl_{n}_n"][0]};\n      }}'
                   for n in ("continue", "new", "load", "quit"))
block = open(f"{ROOT}/tools/nirn_menu.as", encoding="utf-8").read()
for c, v in consts.items():
    block = block.replace(f"@{c}@", str(v))
block = block.replace("@WIDTHS@", widths)

# ---- 1. scripts
src = f"{B}/src_scripts"
shutil.rmtree(src, ignore_errors=True)
shutil.copytree(f"{B}/untarnished_export/scripts", src)
p = f"{src}/__Packages/StartMenu.as"
s = open(p, encoding="utf-8").read()

def once(old, new):
    global s
    assert s.count(old) == 1, f"motif introuvable ou multiple : {old[:60]!r}"
    s = s.replace(old, new)

once("      this.Logo_mc._y -= Y_OFFSET / 1.77;\n",
     "      this.Logo_mc._y -= Y_OFFSET / 1.77;\n      this.NirnInit();\n")
once("      this.MainList.InvalidateData();\n      if(this.currentState == undefined)",
     "      this.MainList.InvalidateData();\n      this.NirnBuild();\n      if(this.currentState == undefined)")
once("""   function handleInput(details, pathToFocus)
   {
""", """   function handleInput(details, pathToFocus)
   {
      if(this.strCurrentState == MAIN_STATE && (details.value == "keyDown" || details.value == "keyHold"))
      {
         this.nirnLast = getTimer();
         if(details.value == "keyDown" && !this.nirnOpen)
         {
            this.NirnSetOpen(true);
            return true;
         }
         if(details.value == "keyDown" && details.navEquivalent == gfx.ui.NavigationCode.TAB)
         {
            this.nirnOpen = false;
            gfx.io.GameDelegate.call("PlaySound",["UIMenuCancel"]);
            return true;
         }
         if(details.navEquivalent == gfx.ui.NavigationCode.LEFT)
         {
            details.navEquivalent = gfx.ui.NavigationCode.UP;
         }
         else if(details.navEquivalent == gfx.ui.NavigationCode.RIGHT)
         {
            details.navEquivalent = gfx.ui.NavigationCode.DOWN;
         }
         else if(details.navEquivalent == gfx.ui.NavigationCode.UP || details.navEquivalent == gfx.ui.NavigationCode.DOWN)
         {
            return true;
         }
      }
""")
end = s.rstrip().rfind("}")
s = s[:end] + block + "}\n"
open(p, "w", encoding="utf-8").write(s)

out_swf = f"{B}/startmenu_nirn.swf"
ffdec("-importScript", f"{B}/untarnished_startmenu.swf", out_swf, src)
# check the code really landed
chk = f"{B}/chk"; shutil.rmtree(chk, ignore_errors=True)
ffdec("-selectclass", "StartMenu", "-export", "script", chk, out_swf)
got = open(next(os.path.join(d, f) for d, _, fs in os.walk(chk) for f in fs if f == "StartMenu.as"), encoding="utf-8").read()
assert "NirnTick" in got and "this.NirnInit();" in got, "le code n'a pas ete compile dans le swf"
print("startmenu compile, code present")

# ---- 2. assets
adir = f"{B}/nirnmainmenu"; os.makedirs(adir, exist_ok=True)
dims = dict(sizes); dims["title"] = (tw, th)
for name, (w, h) in dims.items():
    tmp = f"{B}/tmp_asset.swf"
    ffdec("-replace", f"{B}/startmenu_logo.swf", tmp, "9", f"{ASSETS}/{name}.png")
    # -replace stretches the bitmap into the old logo's 619x290 box: resize the box to the image (1 px = 20 twips)
    ffdec("-swf2xml", tmp, f"{B}/tmp_asset.xml")
    x = open(f"{B}/tmp_asset.xml", encoding="utf-8").read()
    W, H = w * 20, h * 20
    x, n1 = re.subn(r'<shapeBounds type="RECT" Xmax="\d+" Xmin="0" Ymax="\d+" Ymin="0" nbits="\d+"/>',
                    f'<shapeBounds type="RECT" Xmax="{W}" Xmin="0" Ymax="{H}" Ymin="0" nbits="17"/>', x)
    x, n2 = re.subn(r'scaleX="[\d.]+" scaleY="[\d.]+"', 'scaleX="20.0" scaleY="20.0"', x)
    x = re.sub(r'deltaX="12375" generalLineFlag="false" numBits="\d+"', f'deltaX="{W}" generalLineFlag="false" numBits="15"', x)
    x = re.sub(r'deltaX="-12375" generalLineFlag="false" numBits="\d+"', f'deltaX="-{W}" generalLineFlag="false" numBits="15"', x)
    x = re.sub(r'deltaY="5800" generalLineFlag="false" numBits="\d+"', f'deltaY="{H}" generalLineFlag="false" numBits="15"', x)
    x = re.sub(r'deltaY="-5800" generalLineFlag="false" numBits="\d+"', f'deltaY="-{H}" generalLineFlag="false" numBits="15"', x)
    assert n1 == 1 and n2 == 1 and f'deltaX="{W}"' in x and f'deltaY="-{H}"' in x, f"forme inattendue pour {name}"
    open(f"{B}/tmp_asset.xml", "w", encoding="utf-8").write(x)
    ffdec("-xml2swf", f"{B}/tmp_asset.xml", f"{adir}/{name}.swf")
# check: rendered frame must contain the image at its own size
for name in ("rule", "title"):
    fr = f"{B}/chk_{name}"; shutil.rmtree(fr, ignore_errors=True)
    ffdec("-export", "frame", fr, f"{adir}/{name}.swf")
    im = Image.open(f"{fr}/1.png").convert("RGB")
    import numpy as np
    a = np.asarray(im, np.int16); bg = a[-1, -1]
    ys, xs = np.nonzero(np.abs(a - bg).sum(2) > 30)
    print(f"{name}: image {dims[name]}, rendu {xs.max() - xs.min() + 1}x{ys.max() - ys.min() + 1}")
print("assets:", len(os.listdir(adir)))

# ---- 3. MO2 mod
idir = f"{MOD}/interface"
shutil.rmtree(MOD, ignore_errors=True)
os.makedirs(f"{idir}/nirnmainmenu")
shutil.copy(out_swf, f"{idir}/startmenu.swf")
for f in os.listdir(adir):
    shutil.copy(f"{adir}/{f}", f"{idir}/nirnmainmenu/{f}")
shutil.copy(f"{ROOT}/sources/fonts/cinzel/OFL.txt", f"{MOD}/Cinzel-OFL.txt")
print("mod ecrit :", MOD, consts)
