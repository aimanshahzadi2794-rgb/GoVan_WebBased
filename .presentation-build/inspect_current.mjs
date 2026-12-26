import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/Hanan/Desktop/GoVan_WebBased/output/GoVan_Defence_Template.pptx'));
const info=await p.inspect({select:'$.slides[*]',include:['id','index','elements.id','elements.name','elements.kind','elements.text','elements.position']});
for(const s of info.records){console.log(s.index+1,JSON.stringify((s.elements??[]).map(e=>({id:e.id,name:e.name,kind:e.kind,text:e.text,position:e.position}))));}
