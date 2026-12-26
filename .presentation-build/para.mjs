import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const src='C:/Users/Hanan/AppData/Local/Packages/5319275A.WhatsAppDesktop_cv1g1gvanyjgm/LocalState/sessions/571DA850E06192C839A924FFEF076BC5ACA18566/transfers/2026-49/Template-06 - Project (Part-1) Defence Presentation(2).pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(src));
const sh=p.resolve('sh/hsn2l4bu'); sh.text='Flutter app\nReact site\nFastAPI\nSQLAlchemy\nJWT\nHTTPS';
for(const para of sh.text.paragraphs.items){
  para.paragraphStyle = {bulletCharacter:'•',marginLeft:285750,indent:-152400};
}
const png=await p.export({slide:p.slides.getItem(17),format:'png',scale:1});
import fs from 'node:fs/promises';
await fs.writeFile('.presentation-build/para-test.png',new Uint8Array(await png.arrayBuffer()));
