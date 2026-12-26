import zipfile, re
path = r'C:\Users\Hanan\AppData\Local\Packages\5319275A.WhatsAppDesktop_cv1g1gvanyjgm\LocalState\sessions\571DA850E06192C839A924FFEF076BC5ACA18566\transfers\2026-49\Template-06 - Project (Part-1) Defence Presentation(2).pptx'
with zipfile.ZipFile(path) as z:
    p = z.read('ppt/presentation.xml').decode('utf-8')
    t = z.read('ppt/theme/theme1.xml').decode('utf-8')
    print(re.findall(r'<p:sldSz[^>]*', p))
    print(re.findall(r'<a:(?:latin|ea|cs)[^>]*typeface="([^"]*)', t)[:10])
