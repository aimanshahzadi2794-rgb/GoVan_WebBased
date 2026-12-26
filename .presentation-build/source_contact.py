from PIL import Image, ImageDraw
import glob, os
files = sorted(glob.glob('.presentation-build/render-govan/*.png'))
cols, cell_w, cell_h = 5, 256, 165
out = Image.new('RGB', (cols*cell_w, ((len(files)+cols-1)//cols)*cell_h), 'white')
d = ImageDraw.Draw(out)
for i,f in enumerate(files):
    im=Image.open(f).convert('RGB')
    im.thumbnail((cell_w,144))
    x,y=(i%cols)*cell_w,(i//cols)*cell_h
    out.paste(im,(x,y))
    d.text((x+4,y+146),os.path.basename(f),fill='black')
out.save('.presentation-build/source-contact.jpg',quality=90)
