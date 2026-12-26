import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/Hanan/Desktop/GoVan_WebBased/output/GoVan_Defence_Themed.pptx'));
if(p.slides.items.length!==22) throw new Error(`Expected 22 slides, got ${p.slides.items.length}`);
const v=await p.inspect({select:'$.slides[*]',include:['index','elements.kind','elements.text','elements.alt','elements.name']});
const first=v.records.find(s=>s.index===0);
const logos=(first.elements??[]).filter(e=>e.kind==='image').length;
const coverText=(first.elements??[]).map(e=>e.text).filter(Boolean);
if(logos!==2) throw new Error(`Expected two visible cover logos, found ${logos}`);
if(!coverText.includes('GoVan')) throw new Error('Cover is missing the GoVan title');
const diagrams={9:'Use Case Diagram',12:'Architecture Design',13:'Entity Relationship Diagram',14:'Class Diagram',15:'Sequence / Collaboration Diagram',16:'Activity Diagram'};
for(const [idx,title] of Object.entries(diagrams)){
  const slide=v.records.find(s=>s.index===Number(idx));
  const texts=(slide.elements??[]).map(e=>e.text).filter(Boolean).filter(t=>t!=='GoVan  ·  Riphah International University'&&/^\d{2}$/.test(t)===false);
  if(texts.length!==1||texts[0]!==title) throw new Error(`Diagram slide ${Number(idx)+1} content changed`);
}
console.log(JSON.stringify({imported:true,slides:22,coverLogoCount:logos,coverText,diagramSlidesHeadingOnly:true}));
