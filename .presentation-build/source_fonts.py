import zipfile, re
p = r'C:\Users\Hanan\Desktop\FYP FALL 2026\working\GoVan_FYP.pptx'
with zipfile.ZipFile(p) as z:
    for n in ['ppt/slides/slide1.xml','ppt/slides/slide3.xml','ppt/slideMasters/slideMaster1.xml','ppt/theme/theme1.xml']:
        text = z.read(n).decode('utf-8')
        faces = sorted(set(re.findall(r'typeface="([^"]*)', text)))
        print(n, faces)
