import zipfile, re
p = r'C:\Users\Hanan\AppData\Local\Packages\5319275A.WhatsAppDesktop_cv1g1gvanyjgm\LocalState\sessions\571DA850E06192C839A924FFEF076BC5ACA18566\transfers\2026-49\Template-06 - Project (Part-1) Defence Presentation(2).pptx'
with zipfile.ZipFile(p) as z:
    names = [n for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml')][:3]
    names += ['ppt/slideMasters/slideMaster1.xml', 'ppt/slideLayouts/slideLayout1.xml', 'ppt/theme/theme1.xml']
    for n in names:
        text = z.read(n).decode('utf-8')
        print(n, sorted(set(re.findall(r'typeface="([^"]*)', text))))
