"use strict";
const $ = id => document.getElementById(id);
let session = {key:"", controller:new AbortController(), busy:false};
let documents = null;
function notice(message, error=false) {
  $("notice").textContent = message;
  $("notice").dataset.error = String(error);
}
function view(name) {
  document.querySelectorAll("main section").forEach(s => s.hidden = s.id !== name);
  document.querySelectorAll("nav button").forEach(b => {
    if (b.dataset.view === name) {
      b.setAttribute("aria-current","page");
      $("crumb").textContent = b.textContent.trim().replace(/^[^\w]+\s*/, "");
    } else b.removeAttribute("aria-current");
  });
}
document.querySelectorAll("nav button").forEach(b => b.onclick = () => view(b.dataset.view));
$("connection-link").onclick = () => view("settings");
$("show-upload").onclick = () => {
  $("upload-panel").scrollIntoView({block:"nearest"});
  $("upload").elements.title.focus({preventScroll:true});
};
$("theme").onclick = () => {
  const dark = document.documentElement.dataset.theme !== "dark";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  $("theme").setAttribute("aria-pressed", String(dark));
  $("theme-label").textContent = dark ? "Light" : "Dark";
};
function connected(value) {
  $("connection-link").classList.toggle("connected", value);
  $("side-dot").classList.toggle("connected", value);
  $("side-status").textContent = $("connection-text").textContent = value ? "Connected" : "Disconnected";
}
function element(tag, value, className) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  el.textContent = value ?? "";
  return el;
}
function entry(parent, title, meta, text) {
  const e = element("article", "", "entry");
  e.append(element("strong",title), element("small",meta), element("p",text));
  parent.append(e);
  return e;
}
function resetResults(id, message) {
  $(id).replaceChildren();
  $(id).textContent = message;
  $(id).classList.add("empty");
}
function startSession(key="") {
  session.controller.abort();
  session = {key, controller:new AbortController(), busy:false};
  documents = null;
  document.querySelectorAll("form").forEach(f => f.reset());
  document.querySelectorAll("button[data-working]").forEach(b => {
    b.disabled = false;
    delete b.dataset.working;
  });
  $("filter").value = "";
  renderLibrary();
  resetResults("evidence", "No search performed.");
  resetResults("findings", "Run or load an investigation to review its evidence.");
  $("search-summary").textContent = "Retrieved passages and verified excerpts appear here.";
  $("audit-summary").textContent = "No investigation loaded.";
  connected(false);
  return session;
}
function assertSession(s) {
  if (s !== session || s.controller.signal.aborted) throw new DOMException("Session ended", "AbortError");
}
async function api(s, path, method="GET", body, raw=false) {
  assertSession(s);
  if (!s.key) throw Error("Connect a local API key in Connection first.");
  const headers = {"X-API-Key":s.key};
  if (body !== undefined) headers["Content-Type"] = raw ? "application/pdf" : "application/json";
  const response = await fetch(path, {method, headers, body:body===undefined?undefined:raw?body:JSON.stringify(body), cache:"no-store",signal:s.controller.signal});
  assertSession(s);
  if (!response.ok) {
    const messages = {401:"Invalid API key.", 404:"Record not found.", 409:"This finding has already been reviewed.", 413:"The uploaded PDF is too large.", 422:"Invalid input or unsupported PDF.", 503:"A local service is unavailable. Check the database and model setup."};
    throw Error(messages[response.status] || "Request failed (HTTP "+response.status+").");
  }
  const result = await response.json();
  assertSession(s);
  return result;
}
async function run(button, fn, s=session, success="Done.") {
  if (s.busy) {notice("A request is already running. Please wait.");return;}
  s.busy = true;
  button.disabled = true;
  button.dataset.working = "true";
  notice("Working…");
  try {
    await fn(s);
    if (s === session) notice(success);
  } catch(e) {
    if (s === session) notice(e.message || "Request failed.", true);
  } finally {
    if (s === session) {
      s.busy = false;
      button.disabled = false;
      delete button.dataset.working;
    }
  }
}
function form(id, fn, success) {
  $(id).onsubmit = e => {
    e.preventDefault();
    const f = e.currentTarget, d = new FormData(f);
    run(e.submitter || f.querySelector("button"), s => fn(s,d,f), session, success);
  };
}
function renderLibrary() {
  const table = $("library");
  table.replaceChildren();
  const query = $("filter").value.trim().toLowerCase();
  const rows = (documents || []).filter(d => (d.title+" "+d.digest).toLowerCase().includes(query));
  $("document-count").textContent = documents === null ? "—" : documents.length;
  $("chunk-count").textContent = documents === null ? "—" : documents.reduce((total,d)=>total+Number(d.chunks),0);
  $("library-summary").textContent = documents === null ? "Connect to load your evidence." : rows.length+" of "+documents.length+" documents";
  $("library-empty").hidden = rows.length > 0;
  $("library-empty").textContent = documents === null ? "No library loaded." : query ? "No matching documents." : "No indexed documents. Add your first policy to get started.";
  for (const d of rows) {
    const tr = element("tr");
    const title = element("td");
    const digest = element("small", d.digest.slice(0,12));
    digest.title = d.digest;
    title.append(element("strong", d.title), digest);
    const status = element("td");
    status.append(element("span","Indexed","tag"));
    tr.append(title, element("td",d.chunks), status);
    table.append(tr);
  }
}
async function refresh(s) {
  documents = await api(s,"/v2/documents");
  renderLibrary();
}
$("filter").oninput = renderLibrary;
$("refresh").onclick = e => run(e.currentTarget, refresh, session, "Library refreshed.");
$("connect").onsubmit = e => {
  e.preventDefault();
  const button = e.submitter || $("connect").querySelector("button");
  const key = new FormData(e.currentTarget).get("key");
  const s = startSession(key);
  run(button, async () => {
    try {
      await refresh(s);
      connected(true);
      view("documents");
    } catch (e) {
      if (s === session) {s.key = ""; connected(false);}
      throw e;
    }
  },s,"Workspace connected.");
};
$("disconnect").onclick = () => {
  startSession();
  notice("Disconnected. Local workspace data cleared.");
};
form("upload", async(s,d,f) => {
  const file = d.get("pdf"), title = d.get("title").trim(), content = d.get("content").trim();
  if (!title) throw Error("Enter a title.");
  if (file.size && content) throw Error("Choose a PDF or paste text, not both.");
  if (file.size) {
    if (file.size > 10000000) throw Error("PDF exceeds 10 MB.");
    await api(s,"/v2/pdf?title="+encodeURIComponent(title),"POST",file,true);
  } else {
    if (!content) throw Error("Enter policy text or choose a PDF.");
    await api(s,"/v2/documents","POST",{title,content});
  }
  f.reset();
  await refresh(s);
}, "Document indexed.");
form("query", async(s,d) => {
  const q = d.get("question").trim();
  if (!q) throw Error("Enter a question.");
  const result = await api(s,"/v2/"+d.get("mode"),"POST",{question:q});
  const parent = $("evidence"), rows = result.citations ?? result.evidence ?? [];
  parent.replaceChildren();
  parent.classList.remove("empty");
  $("search-summary").textContent = rows.length+" "+(d.get("mode")==="answer"?"verified citations":"retrieved passages · relevance not guaranteed");
  if (result.inference) {
    const m = result.inference;
    $("search-summary").textContent += " · "+m.provider+" · "+m.latency_ms+" ms inference · "+(m.input_tokens ?? "—")+" input / "+(m.output_tokens ?? "—")+" output tokens";
  }
  if (result.answer) entry(parent,"Grounded excerpts","Exact source quotes",result.answer);
  if (!rows.length) resetResults("evidence",result.status==="insufficient_evidence"?"Insufficient evidence for a grounded answer.":"No evidence returned.");
  for (const row of rows) entry(parent,row.title,"Page "+row.page+(row.offset_chars===undefined?"":" · Character "+row.offset_chars),row.quote??row.content);
}, "Search completed.");
const human = value => value.replaceAll("_"," ");
function renderAudit(a) {
  const parent = $("findings");
  parent.replaceChildren();
  parent.classList.remove("empty");
  $("audit-summary").textContent = a.findings.length+" findings · "+human(a.status);
  $("loadAudit").elements.id.value = a.id;
  entry(parent,"Investigation "+a.id,"Benchmark: "+a.minimum+" characters",a.scope);
  if (!a.findings.length) entry(parent,"No findings in retrieved scope","","This does not prove compliance.");
  for (const finding of a.findings) {
    const e = entry(parent,human(finding.kind),human(finding.review_status),finding.message);
    for (const c of finding.evidence) entry(e,c.title,"Page "+c.page,c.quote);
    if (finding.review_status === "pending") {
      const label = element("label","Review note"), note = element("textarea");
      note.maxLength = 1000;
      note.rows = 2;
      note.placeholder = "Explain your decision";
      label.append(note);
      e.append(label);
      const buttons = element("div","","buttons");
      for (const decision of ["accepted","dismissed"]) {
        const b = element("button",decision==="accepted"?"Accept finding":"Dismiss finding");
        b.onclick = () => run(b,async s => {
          if (!note.value.trim()) throw Error("A review note is required.");
          await api(s,"/v2/audits/"+encodeURIComponent(a.id)+"/findings/"+encodeURIComponent(finding.id),"PATCH",{decision,note:note.value.trim()});
          renderAudit(await api(s,"/v2/audits/"+encodeURIComponent(a.id)));
        },session,"Review saved.");
        buttons.append(b);
      }
      e.append(buttons);
    } else if (finding.review_note) e.append(element("p","Review note: "+finding.review_note));
  }
}
form("audit",async(s,d)=>renderAudit(await api(s,"/v2/audits","POST",{minimum:Number(d.get("minimum"))})),"Investigation completed.");
form("loadAudit",async(s,d)=>renderAudit(await api(s,"/v2/audits/"+encodeURIComponent(d.get("id").trim()))),"Investigation loaded.");
view("settings");
