from PIL import Image, ImageDraw, ImageFilter
from pathlib import Path
p=Path("assets"); p.mkdir(exist_ok=True)
N=1024
im=Image.new("RGBA",(N,N)); m=Image.new("L",(N,N)); md=ImageDraw.Draw(m)
md.rounded_rectangle((92,76,932,916), radius=191, fill=255)
shadow=m.filter(ImageFilter.GaussianBlur(30))
sh=Image.new("RGBA",(N,N),(0,0,0,0)); sh.putalpha(shadow.point(lambda a:int(a*.53)))
im.alpha_composite(sh,(0,27))
base=Image.new("RGBA",(N,N)); d=ImageDraw.Draw(base)
for y in range(N):
    t=y/N
    d.line((0,y,N,y),fill=(int(22+11*t),int(25+29*t),int(53+36*t),255))
d.rounded_rectangle((101,85,922,908),radius=178,outline="#42568b",width=8)
base.putalpha(m); im.alpha_composite(base)
d=ImageDraw.Draw(im)
d.rounded_rectangle((245,250,779,714),radius=101,fill="#202f58",outline="#536ca6",width=7)
# A simple play glyph paired with a teal download tray.
d.polygon(((448,327),(448,525),(619,426)), fill="#f0f4ff")
d.line((512,502,512,625),fill="#7bf0d8",width=27)
d.line((454,570,512,625,570,570),fill="#7bf0d8",width=27,joint="curve")
d.line((393,613,393,656,632,656,632,613),fill="#7bf0d8",width=23,joint="curve")
im.save(p/"HixDownloader.png"); im.resize((64,64),Image.Resampling.LANCZOS).save(p/"icon64.png")
im.save(p/"HixDownloader.ico", sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
folder=p/"HixDownloader.iconset";folder.mkdir(exist_ok=True)
for px in (16,32,128,256,512):
    for factor in (1,2):
        im.resize((px*factor,px*factor),Image.Resampling.LANCZOS).save(folder/f"icon_{px}x{px}{'@2x' if factor==2 else ''}.png")

