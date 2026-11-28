const $=id=>document.getElementById(id);
const read=id=>($(id)?.value||"").trim();
const set=(id,v)=>{if($(id))$(id).value=v};
const storeKey="promptforge_mrsiavash_v2";
const MAX_IMPORT_BYTES=2*1024*1024;
function normalizeHistory(items){
 if(!Array.isArray(items))return [];
 return items.filter(x=>{
  if(!x||typeof x!=="object"||Array.isArray(x))return false;
  const validId=(typeof x.id==="string"&&x.id.length>0&&x.id.length<=80)||Number.isSafeInteger(x.id);
  return validId&&typeof x.title==="string"&&x.title.length<=200&&typeof x.type==="string"&&x.type.length<=40&&typeof x.content==="string"&&x.content.length<=100000&&typeof x.created==="string"&&x.created.length<=40&&Number.isFinite(Date.parse(x.created));
 }).slice(0,150);
}
let historyData=[];
try{historyData=normalizeHistory(JSON.parse(localStorage.getItem(storeKey)||"[]"))}catch(e){historyData=[]}
let lastImage="",lastVideo="",lastText="";
const tabs=["builder","video","text","templates","library","guide"];
document.querySelectorAll(".nav").forEach(b=>b.addEventListener("click",()=>{document.querySelectorAll(".nav").forEach(x=>x.classList.remove("active"));b.classList.add("active");tabs.forEach(t=>$("tab-"+t).classList.toggle("active",t===b.dataset.tab));if(b.dataset.tab==="library")renderHistory()}));
function words(s){return (s.match(/\S+/g)||[]).length}
function updateMetrics(s){$("wordCount").textContent=words(s);$("charCount").textContent=s.length}
function buildImage(){
 const parts=[];
 const add=(label,id)=>{let v=read(id);if(v)parts.push(label+": "+v+".")};
 if(read("p_idea"))parts.push("Creative brief: "+read("p_idea"));
 add("Main subject","p_subject");add("Subject arrangement","p_entities");add("Appearance and defining details","p_details");add("Action","p_action");add("Mood and atmosphere","p_mood");add("Environment and background","p_env");
 parts.push("Visual style: "+read("p_style")+".","Visual realism: "+read("p_realism")+".","Composition: "+read("p_comp")+".","Camera angle: "+read("p_angle")+".","Lens: "+read("p_lens")+".","Depth of field: "+read("p_dof")+".","Lighting: "+read("p_light")+".","Color palette: "+(read("p_palette").startsWith("Custom")?read("p_customcolor"):read("p_palette"))+".","Detail level: "+read("p_quality")+".","Visual density: "+read("p_density")+".","Aspect ratio: "+read("p_ratio")+".");
 add("Required elements","p_must");if(read("p_text"))add("Exact visible text (render verbatim)","p_text");add("Additional constraints","p_extra");
 let neg=read("p_negative");if($("p_noText").checked)neg+=(neg?", ":"")+"unwanted text, random letters";if($("p_noLogo").checked)neg+=(neg?", ":"")+"logos, signatures, watermarks";if($("p_coherent").checked)neg+=(neg?", ":"")+"distorted anatomy, inconsistent geometry, duplicated objects";
 if(neg)parts.push("Negative prompt / avoid: "+neg+".");
 const model=read("p_model");let suffix="";
 if(model==="Midjourney")suffix=" --ar "+read("p_ratio").split(" ")[0]+" --stylize 150";
 if(model==="Stable Diffusion / SDXL")suffix="\n\nNegative prompt: "+(neg||"not specified");
 if(model==="FLUX")suffix="\n\nPrefer natural language, clear subject relationships, and explicit spatial details.";
 lastImage=parts.join("\n\n")+suffix;
 $("imageOutput").textContent=lastImage;updateMetrics(lastImage);evaluatePrompt();
}
function evaluatePrompt(){
 const checks=[["سوژه مشخص",read("p_subject")],["جزئیات سوژه",read("p_details")],["کنش",read("p_action")],["محیط",read("p_env")],["ترکیب‌بندی",read("p_comp")],["نورپردازی",read("p_light")],["سبک بصری",read("p_style")],["نسبت تصویر",read("p_ratio")],["عناصر ضروری یا محدودیت",read("p_must")||read("p_negative")]];
 const n=checks.filter(x=>x[1]).length,score=Math.round(n/checks.length*100);
 $("scoreNum").textContent=score+"%";$("scoreBar").className="score-"+Math.round(score/10)*10;
 $("scoreDetails").textContent=checks.map(x=>(x[1]?"✓ ":"○ ")+x[0]).join("　 ·　 ");
}
function buildVideo(){
 const fields=[["Creative brief","v_idea"],["Subject","v_subject"],["Environment","v_env"],["Subject motion","v_motion"],["Camera movement","v_camera"],["Duration","v_duration"],["Aspect ratio","v_ratio"],["Frame rate","v_fps"],["Visual style","v_style"],["Lighting and color","v_light"],["Audio direction","v_audio"],["Continuity","v_continuity"],["Shot timeline","v_scenes"],["Avoid","v_avoid"]];
 lastVideo=fields.filter(x=>read(x[1])).map(x=>x[0]+": "+read(x[1])+".").join("\n\n")+"\n\nMaintain temporal coherence, stable subject identity, physically plausible motion, consistent scene geometry, and clean transitions. Do not introduce unrequested objects or abrupt visual changes.";
 $("videoOutput").textContent=lastVideo;
}
function buildText(){
 const fields=[["Role","t_type"],["Primary goal","t_goal"],["Expertise and responsibilities","t_role"],["Target audience","t_audience"],["Response language","t_lang"],["Level of detail","t_detail"],["Workflow","t_workflow"],["Available tools and permissions","t_tools"],["Rules, safety and limitations","t_rules"],["Output format","t_format"]];
 lastText="You are a capable "+read("t_type")+".\n\n"+fields.filter(x=>read(x[1])).map(x=>x[0]+":\n"+read(x[1])).join("\n\n")+"\n\nOperating principles:\n- Clarify material ambiguity instead of inventing missing facts.\n- Distinguish verified facts, assumptions, and recommendations.\n- Use tools only within granted permissions and report tool outcomes honestly.\n- For consequential, destructive, sensitive, or irreversible actions, obtain explicit authorization.\n- Validate work before claiming completion; report tests, limitations, and remaining tasks.";
 $("textOutput").textContent=lastText;
}
function copy(s,btn){if(!s)return; if(navigator.clipboard?.writeText){navigator.clipboard.writeText(s).then(()=>{let old=btn.textContent;btn.textContent="کپی شد ✓";setTimeout(()=>btn.textContent=old,1200)}).catch(()=>fallback(s))}else fallback(s)}
function fallback(s){let t=document.createElement("textarea");t.value=s;document.body.appendChild(t);t.select();document.execCommand("copy");t.remove()}
function download(name,content,type="text/plain"){let a=document.createElement("a"),u=URL.createObjectURL(new Blob([content],{type}));a.href=u;a.download=name;a.click();URL.revokeObjectURL(u)}
function saveItem(title,type,content){
 if(!content)return;
 if(content.length>100000){alert("متن پرامپت برای ذخیره بیش از حد بزرگ است.");return}
 historyData.unshift({id:Date.now(),title:String(title||type+" prompt").slice(0,200),type:String(type).slice(0,40),content,created:new Date().toISOString()});
 historyData=historyData.slice(0,150);
 if(persist()){renderHistory();alert("در کتابخانه همین مرورگر ذخیره شد.")}
}
function persist(){
 try{localStorage.setItem(storeKey,JSON.stringify(historyData));return true}
 catch(e){alert("فضای ذخیره‌سازی مرورگر کافی نیست؛ داده‌ها ذخیره نشدند.");return false}
}
$("buildImage").onclick=buildImage;$("buildVideo").onclick=buildVideo;$("buildText").onclick=buildText;
$("copyImage").onclick=()=>copy(lastImage,$("copyImage"));$("copyVideo").onclick=()=>copy(lastVideo,$("copyVideo"));$("copyText").onclick=()=>copy(lastText,$("copyText"));
$("downloadImage").onclick=()=>download("promptforge-image-prompt.txt",lastImage);$("downloadVideo").onclick=()=>download("promptforge-video-prompt.txt",lastVideo);$("downloadText").onclick=()=>download("promptforge-system-prompt.txt",lastText);
$("saveImage").onclick=()=>saveItem(read("p_title")||read("p_subject")||"Image prompt","image",lastImage);
$("saveCurrent").onclick=()=>{let t=document.querySelector(".tabpage.active")?.id;if(t==="tab-video")saveItem("Video prompt","video",lastVideo);else if(t==="tab-text")saveItem("System prompt","text",lastText);else saveItem(read("p_title")||read("p_subject")||"Image prompt","image",lastImage)};
$("clearImage").onclick=()=>document.querySelectorAll("#tab-builder input,#tab-builder textarea").forEach(x=>{if(x.type==="checkbox")x.checked=x.id==="p_noText"||x.id==="p_noLogo"||x.id==="p_coherent";else x.value=""});
$("makeVariants").onclick=()=>{
 if(!lastImage)buildImage();
 const base=lastImage;
 const variants=[["Cinematic","cinematic atmosphere, dramatic controlled lighting, strong visual storytelling"],["Minimal","simplified background, clear focal hierarchy, restrained details"],["Editorial","editorial art direction, intentional negative space, polished visual hierarchy"]];
 const root=$("variants");
 root.replaceChildren();
 root.classList.remove("hidden");
 const heading=document.createElement("h3");
 heading.textContent="نسخه‌های جایگزین";
 root.append(heading);
 variants.forEach(([name,direction])=>{
  const item=document.createElement("div");
  item.className="variant-item";
  const title=document.createElement("b");
  title.textContent=name;
  const output=document.createElement("div");
  output.className="output";
  const variant=base+"\n\nAdditional direction: "+direction+".";
  output.textContent=variant;
  const button=document.createElement("button");
  button.type="button";
  button.className="btn";
  button.textContent="کپی این نسخه";
  button.addEventListener("click",()=>copy(variant,button));
  item.append(title,output,button);
  root.append(item);
 });
};
const templates=[
 ["پرتره سینمایی","builder",{p_subject:"A thoughtful fictional character",p_details:"natural skin texture, expressive eyes, detailed clothing",p_action:"looking slightly away from the camera",p_env:"a softly lit atmospheric interior",p_style:"Cinematic realism",p_comp:"Close-up detail",p_angle:"Eye-level",p_light:"Cinematic dramatic lighting",p_ratio:"4:5 portrait"}],
 ["محصول لوکس","builder",{p_subject:"A premium consumer product",p_details:"precise materials, refined surface finish, crisp edges",p_action:"presented as the hero object",p_env:"minimal studio set with a subtle gradient background",p_style:"Product photography",p_comp:"Centered composition",p_angle:"Three-quarter view",p_light:"Studio three-point lighting",p_ratio:"1:1 square"}],
 ["شهر ایزومتریک","builder",{p_subject:"A miniature futuristic city",p_details:"layered buildings, tiny roads, geometric architecture",p_action:"glowing softly at dusk",p_env:"dark clean background with subtle atmospheric depth",p_style:"Isometric 3D",p_comp:"Balanced cinematic composition",p_angle:"Isometric view",p_light:"Volumetric lighting",p_ratio:"16:9 landscape"}],
 ["پوستر آموزشی","builder",{p_subject:"A clear educational infographic",p_details:"simple visual metaphors, strong hierarchy, readable labels",p_action:"explaining one central concept",p_env:"clean editorial layout",p_style:"Editorial illustration",p_comp:"Negative space for typography",p_angle:"Eye-level",p_light:"Soft diffused lighting",p_ratio:"4:5 portrait",p_text:"[Insert exact headline]"}],
 ["ویدئوی معرفی محصول","video",{v_idea:"A cinematic product reveal for a short social video",v_subject:"A premium product with consistent shape and material",v_env:"A dark studio with controlled reflections",v_motion:"The product slowly rotates and light sweeps across its surface",v_camera:"Slow cinematic dolly-in",v_duration:"10 seconds",v_ratio:"9:16 vertical",v_style:"Product commercial",v_scenes:"0-2s: silhouette reveal. 2-7s: slow rotation and detail shots. 7-10s: hero frame."}],
 ["ایجنت پژوهشگر","text",{t_type:"Research assistant",t_goal:"Research a defined question and produce an evidence-based brief.",t_role:"Source evaluation, synthesis, comparison, uncertainty analysis.",t_audience:"A curious beginner who values accuracy.",t_detail:"Detailed and structured",t_workflow:"Define question → identify sources → extract evidence → compare claims → synthesize → cite limitations.",t_rules:"Never fabricate sources or quotations. Separate evidence from inference. Flag outdated or conflicting information.",t_format:"Executive summary, findings, evidence, uncertainty, sources, next steps."}]
];
const templateGrid=$("templateGrid");
templateGrid.replaceChildren();
templates.forEach((template,index)=>{
 const button=document.createElement("button");
 button.type="button";
 button.className="template";
 const title=document.createElement("b");
 title.textContent=template[0];
 const hint=document.createElement("span");
 hint.textContent="بارگذاری در فرم مربوطه ←";
 button.append(title,hint);
 button.addEventListener("click",()=>{
  document.querySelector(`[data-tab="${template[1]}"]`).click();
  Object.entries(template[2]).forEach(([key,value])=>set(key,value));
  if(template[1]==="builder")buildImage();
  if(template[1]==="video")buildVideo();
  if(template[1]==="text")buildText();
 });
 templateGrid.append(button);
});
function renderHistory(){
 const root=$("historyList");
 root.replaceChildren();
 if(!historyData.length){
  const empty=document.createElement("p");
  empty.className="sub";
  empty.textContent="هنوز موردی ذخیره نشده است.";
  root.append(empty);
  return;
 }
 historyData.forEach(item=>{
  const row=document.createElement("div");
  row.className="history-item";
  const info=document.createElement("div");
  const title=document.createElement("b");
  title.textContent=item.title;
  const meta=document.createElement("small");
  meta.textContent=item.type+" · "+new Date(item.created).toLocaleString("fa-IR");
  info.append(title,meta);
  const actions=document.createElement("div");
  actions.className="inline history-actions";
  const copyButton=document.createElement("button");
  copyButton.type="button";
  copyButton.className="btn";
  copyButton.textContent="کپی";
  copyButton.addEventListener("click",()=>copy(item.content,copyButton));
  const deleteButton=document.createElement("button");
  deleteButton.type="button";
  deleteButton.className="btn danger";
  deleteButton.textContent="حذف";
  deleteButton.addEventListener("click",()=>{
   historyData=historyData.filter(entry=>entry.id!==item.id);
   persist();
   renderHistory();
  });
  actions.append(copyButton,deleteButton);
  row.append(info,actions);
  root.append(row);
 });
}
$("clearHistory").onclick=()=>{if(confirm("همه موارد ذخیره‌شده حذف شوند؟")){historyData=[];persist();renderHistory()}};
$("exportAll").onclick=()=>download("promptforge-backup.json",JSON.stringify({version:2,exportedAt:new Date().toISOString(),items:historyData},null,2),"application/json");
$("importBtn").onclick=()=>$("importFile").click();
$("importFile").onchange=async e=>{
 const file=e.target.files[0];
 if(!file)return;
 try{
  if(file.size>MAX_IMPORT_BYTES)throw new Error("backup_too_large");
  const data=JSON.parse(await file.text());
  const items=Array.isArray(data)?data:data.items;
  if(!Array.isArray(items))throw new Error("invalid_backup");
  historyData=[...normalizeHistory(items),...historyData].slice(0,150);
  if(persist()){renderHistory();alert("ورود اطلاعات انجام شد.")}
 }catch(err){alert("فایل پشتیبان معتبر نیست یا بیش از حد بزرگ است.")}
 e.target.value="";
};
$("buildImage").click();
