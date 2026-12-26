import fs from 'node:fs/promises';
import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const src='C:/Users/Hanan/AppData/Local/Packages/5319275A.WhatsAppDesktop_cv1g1gvanyjgm/LocalState/sessions/571DA850E06192C839A924FFEF076BC5ACA18566/transfers/2026-49/Template-06 - Project (Part-1) Defence Presentation(2).pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(src));
const body=p.resolve('sh/0ba143al');
body.text='GoVan connects parents, drivers, schools and fleet operators through one transport platform.';
const png=await p.export({slide:p.slides.getItem(3),format:'png',scale:1});
await fs.writeFile('.presentation-build/test-edit.png',new Uint8Array(await png.arrayBuffer()));
console.log(body.text.toString());
