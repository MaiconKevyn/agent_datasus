const $ = selector => document.querySelector(selector);
const form = $("form"), input = $("#question"), thread = $("#thread"), statusLine = $("#status");
let turn = null, ready = "", busy = false;
function node(tag, text, parent) {
  const el = document.createElement(tag);
  if (text !== null) el.textContent = text;
  parent.append(el);
  return el;
}
function message(label, text, kind) {
  const box = node("article", null, thread);
  box.className = kind;
  node("h2", label, box);
  node("p", text, box);
  return box;
}
function details(box, data) {
  const panel = node("details", null, box);
  node("summary", "Resultado e SQL", panel);
  const wrap = node("div", null, panel);
  wrap.className = "scroll";
  const table = node("table", null, wrap), header = node("tr", null, table.createTHead());
  data.rotulos.forEach(name => node("th", name, header));
  const body = table.createTBody();
  data.linhas.forEach(row => {
    const tr = node("tr", null, body);
    row.forEach((value, i) => node("td", typeof value === "number" && !/^(ano($|_)|codigo_)/.test(data.colunas[i]) ? value.toLocaleString("pt-BR", {maximumFractionDigits: 6}) : value === null ? "Sem informação" : String(value), tr));
  });
  node("small", data.truncado ? "Exibição parcial dos grupos." : data.linhas.length + " linha(s) de resultado.", panel);
  node("pre", data.sql, panel);
  if (data.parametros.length) node("p", "Parâmetros na ordem do SQL: " + JSON.stringify(data.parametros), panel);
}
function lock(value) {
  busy = value;
  document.querySelectorAll("button").forEach(button => button.disabled = value);
  form.setAttribute("aria-busy", String(value));
}
form.addEventListener("submit", async event => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text || busy) return;
  $("#intro").hidden = true;
  message("Você", text, "user");
  input.value = "";
  lock(true);
  statusLine.textContent = "Analisando a pergunta…";
  try {
    const response = await fetch("/api/chat", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({pergunta:text,turno:turn})});
    if (response.status === 409) { turn = null; throw Error("A conversa expirou. Reenvie a pergunta com os filtros desejados."); }
    if (!response.ok) throw Error("Falha na comunicação com a API local.");
    const data = await response.json();
    turn = data.turno;
    const titles = {respondido:"Resultado",esclarecer:"Esclarecimento",fora:"Cobertura da base",insuficiente:"Limitação dos dados",sem_registros:"Sem registros",erro:"Falha técnica"};
    const box = message(titles[data.estado], data.resposta, "reply");
    if (data.contexto.length) node("small", data.contexto.join("\n"), box);
    if (data.consulta) details(box, data.consulta);
    if (data.estado === "erro") input.value = text;
    box.scrollIntoView({block:"start"});
  } catch (error) { message("Falha técnica", error.message, "reply"); input.value = text; }
  finally { lock(false); statusLine.textContent = ready; input.focus({preventScroll:true}); }
});
input.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); form.requestSubmit(); }
});
document.querySelectorAll(".examples button").forEach(button => button.onclick = () => {
  input.value = button.textContent; form.requestSubmit();
});
$("#reset").onclick = () => { turn = null; thread.replaceChildren(); $("#intro").hidden = false; input.value = ""; input.focus(); };
fetch("/api/status").then(r => r.json()).then(data => {
  ready = "Base local · " + data.modelo;
  if (!busy) statusLine.textContent = ready;
}).catch(() => { ready = "API local indisponível."; if (!busy) statusLine.textContent = ready; });
