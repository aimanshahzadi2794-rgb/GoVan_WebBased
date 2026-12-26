import fs from 'node:fs/promises';
import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';

const inputs = [
  ['template', 'C:/Users/Hanan/AppData/Local/Packages/5319275A.WhatsAppDesktop_cv1g1gvanyjgm/LocalState/sessions/571DA850E06192C839A924FFEF076BC5ACA18566/transfers/2026-49/Template-06 - Project (Part-1) Defence Presentation(2).pptx'],
  ['govan', 'C:/Users/Hanan/Desktop/FYP FALL 2026/working/GoVan_FYP.pptx'],
];
await fs.mkdir('.presentation-build/render-template', { recursive: true });
await fs.mkdir('.presentation-build/render-govan', { recursive: true });
for (const [stem, path] of inputs) {
  const presentation = await PresentationFile.importPptx(await FileBlob.load(path));
  const snapshot = await presentation.inspect({select:'$.slides[*]',include:['id','index','elements.id','elements.name','elements.kind','elements.text','elements.position','notes']});
  await fs.writeFile(`.presentation-build/${stem.replaceAll(' ','-')}.json`, JSON.stringify({slideSize:presentation.slideSize,records:snapshot.records},null,2));
  const outDir = `.presentation-build/render-${stem.replaceAll(' ','-')}`;
  for (let i=0;i<presentation.slides.items.length;i++) {
    const blob = await presentation.export({slide:presentation.slides.getItem(i),format:'png',scale:1});
    await fs.writeFile(`${outDir}/slide-${String(i+1).padStart(2,'0')}.png`,new Uint8Array(await blob.arrayBuffer()));
  }
  console.log(stem, presentation.slides.items.length, presentation.slideSize, snapshot.records?.length);
}
