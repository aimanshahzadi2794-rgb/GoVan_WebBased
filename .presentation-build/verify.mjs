import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const path='C:/Users/Hanan/Desktop/GoVan_WebBased/output/GoVan_Defence_Template.pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(path));
if(p.slides.items.length!==22) throw new Error(`Expected 22 slides, got ${p.slides.items.length}`);
const inspect=await p.inspect({select:'$.slides[*]',include:['index','elements.text']});
const headings={9:'Use Case Diagram',12:'Architecture Design',13:'Entity Relationship Diagram',14:'Class Diagram',15:'Sequence / Collaboration Diagram',16:'Activity Diagram'};
for(const [index,heading] of Object.entries(headings)){
 const slide=inspect.records.find(x=>x.index===Number(index));
 const texts=(slide.elements??[]).map(e=>e.text).filter(Boolean);
 if(texts.length!==1||texts[0]!==heading) throw new Error(`Diagram slide ${Number(index)+1} has unexpected content: ${texts.join(' | ')}`);
}
console.log(JSON.stringify({imported:true,slideCount:p.slides.items.length,diagramSlidesHeadingOnly:true}));
