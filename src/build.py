from pathlib import Path
import json,base64,io
from PIL import Image
W=Path(__file__).resolve().parents[1]/"build";O=W.parent/'outputs'
SRC = Path(__file__).resolve().parent
ASSETS = SRC.parent / 'assets'
def enc(b):return base64.b64encode(b).decode()
def thumb(p,size):
 im=Image.open(p).convert('RGB');im.thumbnail(size);b=io.BytesIO();im.save(b,format='JPEG',quality=82);return 'data:image/jpeg;base64,'+enc(b.getvalue())
cfg=json.loads((W/'layout.json').read_text()); cfg['sources']=json.loads((SRC/'sources.json').read_text())
cfg['roomSource']="https://commons.wikimedia.org/wiki/File:Mus%C3%A9e_de_L%27Orangerie_Water_Lilies_Room.jpg"
cfg['matinCredit']=' · catalogue Wildenstein, Wikimedia Commons'
if (W/'matin-hd.jpg').exists():
 cfg['sources'][5]=cfg['sources'][9];cfg['matinCredit']=' · photographie de Brady Brenot, redressée à partir du panorama de la salle II (CC BY-SA 4.0)'
cfg['thumbs']=[thumb(W/f'canvas{i}.jpg',(360,100)) for i in range(8)]
cfg['photos']=['data:image/jpeg;base64,'+enc((W/f'photo{i}.jpg').read_bytes()) for i in range(2)]
cfg['refs']=[thumb(W/f'pano{i}.jpg',(1600,300)) for i in (1,2)]
s=(SRC/'page.html').read_text().replace('__FONT__',enc((ASSETS/'title.ttf').read_bytes())).replace('__CONFIG__',json.dumps(cfg,ensure_ascii=False)).replace('__APP__',(W/'bundle.js').read_text().replace('</script','<\\/script')).replace('__MODEL__',enc((O/'Les-Nympheas.glb').read_bytes()))
(O/'Visiter-les-Nympheas.html').write_text(s)
