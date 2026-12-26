import zipfile, pathlib
src = r'C:\Users\Hanan\Desktop\FYP FALL 2026\working\GoVan_FYP.pptx'
out = pathlib.Path('.presentation-build/source-logos')
out.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(src) as z:
    for name in ['image1.png', 'image2.jpeg', 'image75.png']:
        data = z.read('ppt/media/' + name)
        (out / name).write_bytes(data)
        print(name, len(data))
