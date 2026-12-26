"use strict";
const $ = (id) => document.getElementById(id), $$ = (s) => [...document.querySelectorAll(s)];
const br = (v, c = 2) => v == null ? "–" : Number(v).toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const COLS = ["nome", "espessura", "tipo", "gamma", "gamma_sat", "phi", "ocr", "alfa_s"];
const DICAS = { "EN 1997-2": "Ponta pela média 0,7D a 4D abaixo e 8D acima da ponta; atrito αs·qc.", "NEN 6743": "Mesma ponta da EN 1997-2, com αs da norma holandesa.", LCPC: "Ponta pela média de ±1,5D com cortes em 0,7 e 1,3; atrito com teto por solo.", Schmertmann: "Ponta pela média de qc1 e qc2; atrito pelo fs medido na luva." };
let cat = null, caso = null, exemplos = [], pedido = 0, relogio = null;

async function api(url, corpo) {
  const r = await fetch(url, corpo === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });
  const d = await r.json(); if (!r.ok || d.erro && url !== "/api/estado") throw new Error(d.erro || r.statusText); return d;
}
const ler = (o, p) => p.split(".").reduce((x, k) => x?.[k], o);
function gravar(o, p, v) { const ks = p.split("."), u = ks.pop(); ks.reduce((x, k) => (x[k] ??= {}), o)[u] = v; }
const valor = (el) => el.type === "number" ? (el.value === "" ? null : Number(el.value)) : el.value === "true" ? true : el.value === "false" ? false : el.value;
const campos = () => $$('[id^="f_"]').filter((e) => !e.dataset.fora);

function icone(id) {
  const circ = id.startsWith("circular"), al = id.endsWith("alargada"), f = 'fill="#bfc3c9" stroke="#222"';
  return `<svg viewBox="0 0 70 64">${circ ? `<circle cx="35" cy="11" r="8" ${f}/>` : `<rect x="26" y="4" width="18" height="13" ${f}/>`}` +
    (al ? `<path d="M29 24V46H23V60H47V46H41V24Z" ${f}/>` : `<rect x="28" y="24" width="14" height="36" ${f}/>`) + '<path d="M6 29H26M44 29H64" stroke="#6b4e1e" stroke-width="1.6"/></svg>';
}
function condicoes() {
  const s = caso.estaca.secao, v = caso.verificacao;
  $$("[data-se]").forEach((l) => { l.hidden = !l.dataset.se.split(" ").includes(s); });
  $$("[data-v]").forEach((l) => { l.hidden = !l.dataset.v.split(" ").includes(v.tipo) || "xi" in l.dataset && v.xi_modo !== "informado"; });
  $$("[data-neg]").forEach((l) => { l.hidden = !caso.negativo.usar; });
  Otimizador.condicoes();
  $("campo-K").hidden = caso.metodo !== "Schmertmann"; $("dica-metodo").textContent = DICAS[caso.metodo];
  $$("#secoes button").forEach((b) => b.classList.toggle("ativa", b.dataset.id === s));
  $("secao-nome").textContent = cat.secoes[s][1] + " (" + cat.secoes[s][0] + ")";
}
function linhaCamada(cm, i) {
  const tr = document.createElement("tr");
  tr.innerHTML = COLS.map((k) => k === "tipo" ? `<td><select aria-label="tipo de solo" data-k="tipo">${Object.entries(cat.solos).map(([id, n]) => `<option value="${id}">${n[1]} (${n[0]})</option>`).join("")}</select></td>`
    : `<td><input ${k === "nome" ? 'type="text"' : 'type="number" step="any"'} aria-label="${k}" data-k="${k}" ${k === "espessura" ? `id="f_esp${i}" data-fora="1"` : ""} value="${esc(cm[k] ?? "")}"></td>`).join("") + '<td><button type="button" aria-label="tirar camada">×</button></td>';
  tr.querySelector("select").value = cm.tipo;
  tr.querySelectorAll("input,select").forEach((e) => e.addEventListener("input", () => { cm[e.dataset.k] = valor(e); mudou(); }));
  tr.querySelector("button").onclick = () => { if (caso.camadas.length > 1) { caso.camadas.splice(caso.camadas.indexOf(cm), 1); mostrarCamadas(); mudou(); } };
  return tr;
}
const mostrarCamadas = () => document.querySelector("#camadas tbody").replaceChildren(...caso.camadas.map(linhaCamada));
const textoPts = (p) => Array.isArray(p) ? p.map((q) => q.map((v) => v ?? "").join("\t")).join("\n").replace(/\./g, ",") : p || "";
// planilha .xlsx: o servidor lê e devolve um ensaio por aba preenchida
async function importarPlanilha(arq) {
  const av = $("aviso-planilha"), diz = (t, c) => { av.textContent = t; av.className = c; };
  try {
    const b64 = await new Promise((ok, falha) => { const l = new FileReader(); l.onload = () => ok(l.result.split(",")[1] || ""); l.onerror = () => falha(l.error); l.readAsDataURL(arq); });
    const es = (await api("/api/ler_planilha", { arquivo: b64 })).ensaios;
    if (!confirm(`Trocar os ensaios que estão na tela pelos ${es.length} da planilha (${es.map((e) => e.nome).join(", ")})?`)) return;
    caso.cpts = es.map((e) => ({ nome: e.nome, dh: e.dh, pontos: e.pontos })); mostrarCpts(); mudou();
    diz("Importado: " + es.map((e) => `${e.nome} (${e.pontos.length} leituras)`).join(", ") + ".", "ok");
  } catch (e) { diz(e.message, "nok"); }
}
function mostrarCpts() {
  $("cpts").replaceChildren(...caso.cpts.map((c, i) => {
    const d = document.createElement("div"); d.className = "ensaio";
    d.innerHTML = `<div class="campos"><div class="campo"><label>Nome do ensaio (Test name)<input type="text" data-p="nome" value="${esc(c.nome || "CPT" + (i + 1))}"></label></div>
      <div class="campo"><label>dh: boca do ensaio (m)<input type="number" step="any" data-p="dh" value="${c.dh ?? 0}"></label><span class="dica">Offset of the origin: profundidade da boca abaixo do terreno; negativo se estava acima.</span></div></div>
      <label>z (m), qc (MPa), fs (kPa)<textarea data-p="pontos" spellcheck="false"></textarea></label>
      <div class="acoes"><button type="button" class="ler">Carregar arquivo</button><button type="button" class="tirar">Tirar ensaio</button><input type="file" accept=".txt,.csv,.gef,.dat" hidden></div>`;
    const t = d.querySelector("textarea"), a = d.querySelector("input[type=file]"); t.value = textoPts(c.pontos);
    d.querySelectorAll("[data-p]").forEach((e) => e.addEventListener("input", () => { c[e.dataset.p] = valor(e); mudou(); }));
    d.querySelector(".ler").onclick = () => a.click();
    a.onchange = async () => { const f = a.files[0]; if (!f) return; try { const r = await api("/api/ler_cpt", { texto: await f.text() }); c.pontos = r.pontos; c.nome = f.name.replace(/\.[^.]+$/, "").slice(0, 30); mostrarCpts(); mudou(); } catch (e) { erro(e.message); } };
    d.querySelector(".tirar").onclick = () => { if (caso.cpts.length > 1) { caso.cpts.splice(i, 1); mostrarCpts(); mudou(); } };
    return d;
  }));
}
function abrir(c) {
  caso = structuredClone(c); caso.estaca ??= {}; caso.estaca.secao ??= "circular"; caso.carga ??= {}; caso.verificacao ??= { tipo: "FS" }; caso.negativo ??= { usar: false }; caso.otimizador ??= {}; caso.otimizador.iguais ??= caso.estaca.a != null && caso.estaca.a === caso.estaca.b; caso.otimizador.alem_cpt ??= false; caso.cpts ??= [{ nome: "CPT1", dh: 0, pontos: "" }]; caso.camadas ??= [{ nome: "Camada 1", tipo: "areia" }];
  if (caso.verificacao.xi_modo == null) caso.verificacao.xi_modo = "padrao"; if (caso.cpt_antes == null) caso.cpt_antes = true; caso.verificacao.rigida = !!caso.verificacao.rigida;
  campos().forEach((e) => { const v = ler(caso, e.id.slice(2)); e.value = v == null ? "" : String(v); });
  Otimizador.limpar(); mostrarCamadas(); mostrarCpts(); condicoes(); mudou();
}
const erro = (t) => { $("erro").hidden = !t; $("erro").textContent = t || ""; };
let espera = null;
function mudou() { Otimizador.conferir(); clearTimeout(espera); espera = setTimeout(calcular, 120); }
async function calcular() {
  const n = ++pedido;
  try {
    const r = await api("/api/calcular", { caso }); if (n !== pedido) return;
    erro(""); Cotas.desenhar($("secao"), r.croqui, r.cotas); Vista3D.desenhar($("v3d"), r.m3d);
    $("veredito").className = r.ok ? "ok" : "nok"; $("veredito").textContent = r.ok ? "atende" : "não atende";
    $("resultado").innerHTML = '<div class="rolar"><table><thead><tr><th>Verificação</th><th>calculado</th><th>exigido</th><th>resultado</th></tr></thead><tbody>' + r.quadro.map((l) => `<tr><td>${esc(l[0])}</td><td>${l[1]}</td><td>${l[2]}</td><td class="${l[3] == null ? "" : l[3] ? "ok" : "nok"}">${l[3] == null ? "–" : l[3] ? "atende" : "não atende"}</td></tr>`).join("") + "</tbody></table></div>" +
      '<div class="rolar"><table><thead><tr><th>Ensaio</th><th>ponta (kN)</th><th>fuste (kN)</th><th>total (kN)</th></tr></thead><tbody>' + r.ensaios.map((l) => `<tr><td>${esc(l[0])}</td><td>${br(l[1], 1)}</td><td>${br(l[2], 1)}</td><td>${br(l[3], 1)}</td></tr>`).join("") + "</tbody></table></div>" + r.avisos.map((a) => `<p class="dica">${esc(a)}</p>`).join("");
    curva(r.curva);
  } catch (e) { if (n === pedido) { erro(e.message); $("veredito").textContent = ""; } }
}
function curva(d) {
  const W = 560, H = 300, m = { e: 52, d: 16, t: 34, b: 14 }, P = d.pontos, fx = P[P.length - 1][0] * 1.02, wy = P[P.length - 1][1] * 1.03;
  const X = (f) => m.e + f / fx * (W - m.e - m.d), Y = (w) => m.t + w / wy * (H - m.t - m.b);
  const passo = (t) => { const b = 10 ** Math.floor(Math.log10(t / 4)), k = t / 4 / b; return (k > 5 ? 10 : k > 2 ? 5 : k > 1 ? 2 : 1) * b; };
  let g = ""; const px = passo(fx), py = passo(wy);
  for (let v = 0; v <= fx; v += px) g += `<line x1="${X(v)}" x2="${X(v)}" y1="${m.t}" y2="${H - m.b}" stroke="#e6e6e6"/><text x="${X(v)}" y="${m.t - 6}" text-anchor="middle">${br(v, 0)}</text>`;
  for (let v = 0; v <= wy; v += py) g += `<line x1="${m.e}" x2="${W - m.d}" y1="${Y(v)}" y2="${Y(v)}" stroke="#e6e6e6"/><text x="${m.e - 6}" y="${Y(v) + 4}" text-anchor="end">${br(v, 0)}</text>`;
  const s = d.servico;
  if (s) g += `<path d="M${X(s[0])} ${m.t}V${Y(s[1])}H${m.e}" fill="none" stroke="#666" stroke-dasharray="4 3"/>`;
  $("curva").innerHTML = `<svg viewBox="0 0 ${W} ${H}" font-size="11" fill="#666" font-family="Segoe UI, Arial" role="img" aria-label="Curva carga-recalque">${g}<text x="${W - m.d}" y="12" text-anchor="end">carga (kN)</text><text x="4" y="12">recalque (mm)</text>
    <polyline points="${P.map((p) => X(p[0]).toFixed(1) + "," + Y(p[1]).toFixed(1)).join(" ")}" fill="none" stroke="#257de0" stroke-width="2"/>${s ? `<circle cx="${X(s[0])}" cy="${Y(s[1])}" r="5" fill="#257de0" stroke="#fff" stroke-width="2"/>` : ""}<g id="mira" hidden><line stroke="#999" y1="${m.t}" y2="${H - m.b}"/><circle r="4.5" fill="#257de0" stroke="#fff" stroke-width="2"/></g><rect x="${m.e}" y="${m.t}" width="${W - m.e - m.d}" height="${H - m.t - m.b}" fill="transparent"/></svg><div class="leitura"></div>`;
  const svg = $("curva").firstElementChild, mira = $("mira"), texto = $("curva").lastElementChild;
  const base = s ? `Carga de serviço ${br(s[0], 0)} kN: recalque de ${br(s[1], 1)} mm.` : "A carga de serviço passa da capacidade da estaca: não há recalque de equilíbrio."; texto.textContent = base;
  mira.style.display = "none";
  svg.onpointermove = (e) => { const r = svg.getBoundingClientRect(), f = ((e.clientX - r.left) / r.width * W - m.e) / (W - m.e - m.d) * fx; if (f < 0 || f > P[P.length - 1][0]) return svg.onpointerleave(); let i = P.findIndex((p) => p[0] >= f); i = Math.max(1, i); const [a, b] = [P[i - 1], P[i]], w = a[1] + (b[1] - a[1]) * (f - a[0]) / (b[0] - a[0] || 1); mira.style.display = ""; mira.children[0].setAttribute("x1", X(f)); mira.children[0].setAttribute("x2", X(f)); mira.children[1].setAttribute("cx", X(f)); mira.children[1].setAttribute("cy", Y(w)); texto.textContent = `${br(f, 0)} kN: ${br(w, 1)} mm`; };
  svg.onpointerleave = () => { mira.style.display = "none"; texto.textContent = base; };
}
async function rodar(geo5) {
  try { await api("/api/rodar", { caso, geo5 }); } catch (e) { $("msg-rodar").textContent = e.message; return; }
  $("so-memoria").disabled = $("com-geo5").disabled = true; $("log").hidden = false; $("arquivos").innerHTML = $("comparacao").innerHTML = ""; $("msg-rodar").textContent = "Calculando…";
  clearInterval(relogio); relogio = setInterval(acompanhar, 700);
}
async function acompanhar() {
  let e; try { e = await api("/api/estado"); } catch { return; }
  $("log").textContent = e.log.join("\n"); $("log").scrollTop = 1e9; if (e.rodando) return;
  clearInterval(relogio); $("so-memoria").disabled = $("com-geo5").disabled = false;
  if (e.erro) { $("msg-rodar").innerHTML = `<span class="nok">${esc(e.erro)}</span>`; return; }
  const r = e.resultado; $("msg-rodar").textContent = "Pronto. Pasta: " + r.pasta;
  $("arquivos").innerHTML = Object.keys(r.arquivos).map((k) => `<a href="${r.arquivos[k]}" target="_blank">Memória em ${k.toUpperCase()}</a>`).join(" · ");
  if (r.comparacao) $("comparacao").innerHTML = '<h2>Comparação com o GEO5</h2><div class="rolar"><table><thead><tr><th>Grandeza</th><th>este cálculo</th><th>GEO5</th><th>diferença</th></tr></thead><tbody>' + r.comparacao.linhas.map((l) => `<tr><td>${esc(l.nome)}</td><td>${br(l.app, l.casas)}</td><td>${br(l.geo5, l.casas)}</td><td class="${l.ok ? "ok" : "nok"}">${br(l.dif, 1)} %</td></tr>`).join("") + "</tbody></table></div>";
}
(async function () {
  [cat, exemplos] = await Promise.all([api("/api/catalogo"), api("/api/exemplos")]);
  $("f_estaca.tipo").innerHTML = Object.entries(cat.estacas).map(([k, n]) => `<option value="${k}">${n[1]} (${n[0]})</option>`).join("");
  $("f_estaca.material").innerHTML = Object.entries(cat.materiais).map(([k, n]) => `<option value="${k}">${n[1]} (${n[0]})</option>`).join("");
  Object.keys(cat.secoes).forEach((id) => { const b = document.createElement("button"); b.type = "button"; b.dataset.id = id; b.title = cat.secoes[id][1]; b.setAttribute("aria-label", cat.secoes[id][1]); b.innerHTML = icone(id); b.onclick = () => { caso.estaca.secao = id; condicoes(); mudou(); }; $("secoes").append(b); });
  campos().forEach((e) => e.addEventListener("input", () => { gravar(caso, e.id.slice(2), valor(e)); condicoes(); mudou(); }));
  $$("#abas button").forEach((b) => { b.onclick = () => { $$("#abas button").forEach((x) => x.classList.toggle("ativa", x === b)); $$(".aba").forEach((a) => { a.hidden = a.id !== "aba-" + b.dataset.aba; }); }; });
  $("importar-planilha").onclick = () => $("arq-planilha").click(); $("arq-planilha").onchange = async (e) => { const f = e.target.files[0]; if (f) await importarPlanilha(f); e.target.value = ""; };
  $("mais-cpt").onclick = () => { caso.cpts.push({ nome: "CPT" + (caso.cpts.length + 1), dh: 0, pontos: "" }); mostrarCpts(); };
  $("mais-camada").onclick = () => { const u = caso.camadas[caso.camadas.length - 1]; caso.camadas.push({ ...u, nome: "Camada " + (caso.camadas.length + 1), espessura: null }); mostrarCamadas(); mudou(); };
  $("exemplo").innerHTML = exemplos.map((e, i) => `<option value="${i}">${esc(e.caso.nome)}</option>`).join(""); $("exemplo").onchange = (e) => abrir(exemplos[e.target.value].caso);
  $("salvar").onclick = () => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(caso, null, 1)], { type: "application/json" })); a.download = (caso.nome || "estaca") + ".json"; a.click(); };
  $("abrir").onclick = () => $("arquivo").click(); $("arquivo").onchange = async (e) => { try { abrir(JSON.parse(await e.target.files[0].text())); } catch (x) { erro("O arquivo não é um caso deste programa: " + x.message); } };
  $("otimizar").onclick = Otimizador.buscar;
  $("so-memoria").onclick = () => rodar(false); $("com-geo5").onclick = () => rodar(true);
  abrir(exemplos[0].caso);
})();
