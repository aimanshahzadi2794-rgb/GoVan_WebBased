from PIL import Image, ImageDraw
import glob, os

source_dir = '.presentation-build/final-render'
files = sorted(glob.glob(source_dir + '/*.png'))
out = Image.new('RGB', (1080, ((len(files) + 2) // 3) * 230), 'white')
draw = ImageDraw.Draw(out)
for i, filename in enumerate(files):
    im = Image.open(filename).convert('RGB')
    im.thumbnail((360, 203))
    x, y = (i % 3) * 360, (i // 3) * 230
    out.paste(im, (x, y))
    draw.text((x + 5, y + 204), os.path.basename(filename), fill='black')
out.save('.presentation-build/final-contact.jpg')
