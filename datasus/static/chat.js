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
  const pageSize = 50;
  const panel = node("details", null, box);
  node("summary", "Resultado e SQL", panel);
  const wrap = node("div", null, panel);
  wrap.className = "scroll";
  const table = node("table", null, wrap), header = node("tr", null, table.createTHead());
  const cidColumn = data.colunas.indexOf("cid_principal");
  data.rotulos.forEach((name, i) => {
    node("th", name, header);
    if (i === cidColumn) node("th", "Diagnóstico", header);
  });
  const body = table.createTBody();
  function addRow(row) {
    const tr = node("tr", null, body);
    row.forEach((value, i) => {
      const numeric = typeof value === "number" && !/^(ano($|_)|codigo_)/.test(data.colunas[i]);
      node("td", numeric ? value.toLocaleString("pt-BR", {maximumFractionDigits: 6}) : value === null ? "Sem informação" : String(value), tr);
      if (i === cidColumn) {
        const info = data.diagnosticos?.[value ?? ""];
        const cell = node("td", info?.nome ?? "Descrição indisponível", tr);
        if (info) cell.title = info.fonte;
      }
    });
  }
  let offset = 0;
  const navigation = node("div", null, panel);
  const previous = node("button", "Anterior", navigation);
  const position = node("span", "", navigation);
  const next = node("button", "Próxima", navigation);
  function showPage() {
    body.replaceChildren();
    (data.linhas_formatadas ?? data.linhas).slice(offset, offset + pageSize).forEach(addRow);
    position.textContent = " " + (offset + 1) + "–" + Math.min(offset + pageSize, data.linhas.length) + " de " + data.linhas.length + " ";
    previous.hidden = offset === 0;
    next.hidden = offset + pageSize >= data.linhas.length;
  }
  previous.onclick = () => { offset -= pageSize; showPage(); };
  next.onclick = () => { offset += pageSize; showPage(); };
  navigation.hidden = data.linhas.length <= pageSize;
  showPage();
  if (!navigation.hidden) panel.open = true;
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
    if (response.status === 409) { turn = null; thread.querySelectorAll(".choices").forEach(el => el.remove()); throw Error("A conversa expirou. Reenvie a pergunta com os filtros desejados."); }
    if (!response.ok) throw Error("Falha na comunicação com a API local.");
    const data = await response.json();
    if (data.estado !== "erro") thread.querySelectorAll(".choices").forEach(el => el.remove());
    turn = data.turno;
    const titles = {respondido:"Resultado",esclarecer:"Esclarecimento",fora:"Cobertura da base",insuficiente:"Limitação dos dados",sem_registros:"Sem registros",erro:"Falha técnica"};
    const isLongTable = data.consulta?.linhas.length > 50;
    const reply = isLongTable ? (data.consulta.truncado ? "Resultado parcial" : "Resultado completo") + " na tabela abaixo." : data.resposta;
    const box = message(titles[data.estado], reply, "reply");
    if (data.contexto.length) node("small", data.contexto.join("\n"), box);
    if (data.opcoes?.length) {
      const choices = node("div", null, box);
      choices.className = "choices";
      data.opcoes.forEach((label, i) => {
        const button = node("button", (i + 1) + ". " + label, choices);
        button.type = "button";
        button.onclick = () => { input.value = label; form.requestSubmit(); };
      });
    }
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
