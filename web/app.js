"use strict";
let key="", currentAudit=null;
const $=id=>document.getElementById(id);
const notice=text=>{$("notice").textContent=text;};
function view(name){document.querySelectorAll("main section").forEach(s=>s.hidden=s.id!==name);document.querySelectorAll("nav button").forEach(b=>{if(b.dataset.view===name){b.setAttribute("aria-current","page");$("crumb").textContent=b.textContent;}else b.removeAttribute("aria-current");});}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>view(b.dataset.view));
$("theme").onclick=()=>{document.documentElement.dataset.theme=document.documentElement.dataset.theme==="dark"?"light":"dark";};
async function api(path,method="GET",body,raw=false){
 if(!key)throw Error("Connect a local API key in Connection first.");
 const headers={"X-API-Key":key};if(body!==undefined)headers["Content-Type"]=raw?"application/pdf":"application/json";
 const response=await fetch(path,{method,headers,body:body===undefined?undefined:raw?body:JSON.stringify(body),cache:"no-store"});
 if(!response.ok)throw Error("Request failed (HTTP "+response.status+"). Check local services and credentials.");
 return response.json();
}
function entry(parent,title,meta,text){const e=document.createElement("div");e.className="entry";for(const [tag,value] of [["strong",title],["small",meta],["p",text]]){const el=document.createElement(tag);el.textContent=value??"";e.append(el);}parent.append(e);return e;}
async function run(button,fn){button.disabled=true;notice("Working…");try{await fn();notice("Done.");}catch(e){notice(e.message||"Request failed.");}finally{button.disabled=false;}}
function bind(id,fn){$(id).onsubmit=e=>{e.preventDefault();run(e.submitter,()=>fn(new FormData(e.currentTarget),e.currentTarget));};}
// Capture form before awaiting: currentTarget is not retained after dispatch.
function form(id,fn){$(id).onsubmit=e=>{e.preventDefault();const f=e.currentTarget,d=new FormData(f);run(e.submitter,()=>fn(d,f));};}
function clear(){currentAudit=null;$("library").textContent="No library loaded.";$("evidence").textContent="No search performed.";$("findings").textContent="No investigation loaded.";document.querySelectorAll("form").forEach(f=>f.reset());}
form("connect",async(d,f)=>{key=d.get("key");clear();try{await refresh();view("documents");}catch(e){key="";clear();throw e;}});
$("disconnect").onclick=()=>{key="";clear();notice("Disconnected.");};
async function refresh(){const docs=await api("/v2/documents");$("library").replaceChildren();if(!docs.length)$("library").textContent="No indexed documents.";for(const d of docs)entry($("library"),d.title,d.digest,d.chunks+" indexed chunks");}
$("refresh").onclick=e=>run(e.currentTarget,refresh);
form("upload",async(d,f)=>{const file=d.get("pdf"),title=d.get("title");if(file.size){if(file.size>10000000)throw Error("PDF exceeds 10 MB.");await api("/v2/pdf?title="+encodeURIComponent(title),"POST",file,true);}else{if(!d.get("content").trim())throw Error("Enter policy text or choose a PDF.");await api("/v2/documents","POST",{title,content:d.get("content")});}f.reset();await refresh();});
form("query",async d=>{const result=await api("/v2/"+d.get("mode"),"POST",{question:d.get("question")});$("evidence").replaceChildren();if(result.answer)entry($("evidence"),"Grounded excerpts",result.status,result.answer);const rows=result.citations??result.evidence??[];if(!rows.length)$("evidence").textContent="No evidence returned.";for(const row of rows)entry($("evidence"),row.title,"Page "+row.page,row.quote??row.content);});
function renderAudit(a){currentAudit=a;$("findings").replaceChildren();entry($("findings"),"Audit "+a.id,a.status,a.scope);for(const finding of a.findings){const e=entry($("findings"),finding.kind,finding.review_status,finding.message);for(const c of finding.evidence)entry(e,c.title,"Page "+c.page,c.quote);if(finding.review_status==="pending"){const label=document.createElement("label"),note=document.createElement("input");label.textContent="Review note";note.maxLength=1000;label.append(note);e.append(label);for(const decision of ["accepted","dismissed"]){const b=document.createElement("button");b.textContent=decision;b.onclick=()=>run(b,async()=>{if(!note.value.trim())throw Error("A review note is required.");await api("/v2/audits/"+a.id+"/findings/"+finding.id,"PATCH",{decision,note:note.value});renderAudit(await api("/v2/audits/"+a.id));});e.append(b);}}}}
form("audit",async d=>renderAudit(await api("/v2/audits","POST",{minimum:Number(d.get("minimum"))})));
form("loadAudit",async d=>renderAudit(await api("/v2/audits/"+encodeURIComponent(d.get("id")))));
view("settings");