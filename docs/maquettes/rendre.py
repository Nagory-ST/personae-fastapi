import sys,glob,os
from playwright.sync_api import sync_playwright
from PIL import Image; import io
d=sys.argv[1]; noms=sys.argv[2:]
with sync_playwright() as pw:
    p=pw.chromium.launch().new_page()
    for f in sorted(glob.glob(d+'/*.svg')):
        b=os.path.basename(f)[:-4]
        if noms and b.rsplit('-',1)[0] not in noms: continue
        W,H=(1600,560) if b.endswith('large') else (600,880)
        p.set_viewport_size({'width':W,'height':H}); p.set_content(f'<body style="margin:0">{open(f).read()}')
        i=Image.open(io.BytesIO(p.screenshot())).convert('RGB')
        if W==600: i=i.resize((450,660),Image.LANCZOS)
        i.save(f[:-4]+'.webp',quality=76,method=6)
