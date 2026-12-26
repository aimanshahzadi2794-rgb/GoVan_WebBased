import fs from 'node:fs/promises';
import path from 'node:path';
import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';

const input='C:/Users/Hanan/Desktop/GoVan_WebBased/output/GoVan_Defence_Template.pptx';
const draft=path.resolve('.presentation-build/GoVan_Defence_Themed_Candidate.pptx');
const renderDir=path.resolve('.presentation-build/themed-render');
await fs.mkdir(renderDir,{recursive:true});
const goVanLogo=await fs.readFile('.presentation-build/source-logos/image2.jpeg');
const cridsLogo=await fs.readFile('.presentation-build/source-logos/image75.png');
const p=await PresentationFile.importPptx(await FileBlob.load(input));
const overview=await p.inspect({select:'$.slides[*]',include:['id','index','elements.id','elements.name','elements.kind','elements.text']});
const BLUE='#0877B0', PALE='#F2FAFC', NAVY='#173752', GOLD='#F2B52B', WHITE='#FFFFFF';

function addLogoCard(slide,cover=false){
  if(cover){
    slide.shapes.add({geometry:'rect',name:'cover-logo-cleanup',position:{left:545,top:24,width:190,height:238},fill:BLUE,line:{style:'solid',fill:'none',width:0}});
    slide.images.add({blob:goVanLogo,contentType:'image/jpeg',alt:'GoVan logo',fit:'contain',position:{left:54,top:38,width:172,height:172}});
    slide.shapes.add({geometry:'roundRect',name:'CRIDS logo background',position:{left:922,top:42,width:306,height:126},fill:WHITE,line:{style:'solid',fill:'#D7EAF1',width:1},borderRadius:'rounded-xl'});
    slide.images.add({blob:cridsLogo,contentType:'image/png',alt:'CRIDS logo',fit:'contain',position:{left:938,top:54,width:274,height:102}});
  }else{
    slide.shapes.add({geometry:'roundRect',name:'GoVan and CRIDS logo card',position:{left:1041,top:21,width:202,height:60},fill:WHITE,line:{style:'solid',fill:'#C6E2EC',width:1},borderRadius:'rounded-lg'});
    slide.images.add({blob:goVanLogo,contentType:'image/jpeg',alt:'GoVan logo',fit:'contain',position:{left:1051,top:28,width:44,height:46}});
    slide.images.add({blob:cridsLogo,contentType:'image/png',alt:'CRIDS logo',fit:'contain',position:{left:1112,top:28,width:119,height:46}});
  }
}

function addText(slide,name,text,position,style){
  const shape=slide.shapes.add({geometry:'textbox',name,position,fill:'none',line:{style:'solid',fill:'none',width:0}});
  shape.text=text;
  shape.text.style=style;
  shape.text.insets=0;
  return shape;
}

for(let i=0;i<p.slides.items.length;i++){
  const slide=p.slides.getItem(i);
  const record=overview.records.find(x=>x.index===i);
  const elements=record.elements??[];
  const titleInfo=elements.find(e=>e.name==='Title 1');
  if(i===0){
    slide.background.fill=BLUE;
    const title=p.resolve(titleInfo.id);
    title.text='GoVan';
    title.position={left:210,top:270,width:860,height:88};
    title.text.style={typeface:'Georgia',fontSize:'46pt',bold:true,color:WHITE,alignment:'center',verticalAlignment:'middle'};
    const subtitleInfo=elements.find(e=>e.name==='Subtitle 2');
    const subtitle=p.resolve(subtitleInfo.id);
    subtitle.text='Smart Transport Coordination, Tracking & Service Discovery Platform';
    subtitle.position={left:190,top:365,width:900,height:44};
    subtitle.text.style={typeface:'Arial',fontSize:'18pt',italic:true,color:'#E6F5FA',alignment:'center',verticalAlignment:'middle'};
    subtitle.text.insets=0;
    addLogoCard(slide,true);
    slide.shapes.add({geometry:'rect',name:'cover-accent-rule',position:{left:566,top:435,width:148,height:2},fill:GOLD,line:{style:'solid',fill:'none',width:0}});
    addText(slide,'Cover submitted by','SUBMITTED BY',{left:0,top:463,width:1280,height:26},{typeface:'Arial',fontSize:'11pt',color:'#D5EDF7',alignment:'center',verticalAlignment:'middle',characterSpacing:150});
    addText(slide,'Cover team names','Aiman Shahzadi (57228)     ·     Alishba Akbar (58109)',{left:110,top:492,width:1060,height:38},{typeface:'Arial',fontSize:'17pt',bold:true,color:WHITE,alignment:'center',verticalAlignment:'middle'});
    addText(slide,'Cover supervisor label','SUPERVISED BY',{left:0,top:555,width:1280,height:24},{typeface:'Arial',fontSize:'11pt',color:'#D5EDF7',alignment:'center',verticalAlignment:'middle',characterSpacing:150});
    addText(slide,'Cover supervisor','Dr. Sheheryar Malik',{left:150,top:582,width:980,height:36},{typeface:'Arial',fontSize:'16pt',bold:true,color:WHITE,alignment:'center',verticalAlignment:'middle'});
    addText(slide,'Cover affiliation','Department of Computer Science  |  Riphah International University  |  Fall 2026',{left:70,top:674,width:1140,height:24},{typeface:'Arial',fontSize:'10.5pt',color:'#D5EDF7',alignment:'center',verticalAlignment:'middle'});
    continue;
  }

  const isContents=i===2;
  slide.background.fill=isContents?BLUE:PALE;
  const title=p.resolve(titleInfo.id);
  title.position={left:58,top:34,width:944,height:82};
  title.text.style={typeface:'Georgia',fontSize:'30pt',bold:true,color:isContents?WHITE:BLUE,verticalAlignment:'middle'};
  for(const element of elements){
    if(element.name==='Title 1'||element.kind!=='textbox'||!element.text) continue;
    const shape=p.resolve(element.id);
    shape.text.style={typeface:'Arial',fontSize:'20pt',color:isContents?WHITE:NAVY};
  }
  addLogoCard(slide,false);
  addText(slide,'GoVan footer brand','GoVan  ·  Riphah International University',{left:48,top:682,width:700,height:20},{typeface:'Arial',fontSize:'9pt',color:isContents?'#D9EDF6':'#607887',verticalAlignment:'middle'});
  addText(slide,'Slide number',String(i+1).padStart(2,'0'),{left:1180,top:682,width:48,height:20},{typeface:'Arial',fontSize:'9pt',color:isContents?'#D9EDF6':'#607887',alignment:'right',verticalAlignment:'middle'});
}

for(let i=0;i<p.slides.items.length;i++){
  const png=await p.export({slide:p.slides.getItem(i),format:'png',scale:1});
  await fs.writeFile(path.join(renderDir,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
const pptx=await PresentationFile.exportPptx(p);
await pptx.save(draft);
console.log(JSON.stringify({draft,slides:p.slides.items.length,coverLogos:['GoVan left','CRIDS right'],removedLogo:'Riphah cover logo'}));
