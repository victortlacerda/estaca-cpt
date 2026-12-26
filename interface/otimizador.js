"use strict";
// Aba Otimizador: compara estacas nas faixas do usuário. Usa $, $$, br, esc, api, caso, cat, campos, condicoes e mudou do app.js.
const Otimizador = (() => {
  const MED = { circular: ["d", "L"], circular_alargada: ["d", "db", "L"], retangular: ["a", "b", "L"], retangular_alargada: ["a", "b", "ab", "bb", "L"] };
  const NOME = { d: "d", a: "a", b: "b", db: "base", ab: "base a", bb: "base b", L: "l" };
  const TITULO = { "econômica": "Econômica", equilibrada: "Equilibrada", conservadora: "Conservadora" };
  const POR = { "econômica": "menor volume", equilibrada: "último ponto em que o volume a mais rende folga acima da média", conservadora: "maior folga nas faixas" };
  const COR = ["#b45309", "#155a8a", "#1b7a3d"];
  const pct = (v) => v == null ? "–" : br(100 * v, 1) + "\u00a0%";
  const med = (e) => Object.keys(e).map((k) => `${NOME[k]} = ${br(e[k])} m`).join(" · ");
  let vez = 0, foto = null;
  // o caso sem as medidas procuradas: se mudar depois da busca, a comparação ficou velha
  function retrato() {
    const o = caso.otimizador, e = { ...caso.estaca };
    MED[e.secao].forEach((k) => { if (o[k + "_min"] != null || o.iguais && (k === "b" || k === "bb")) delete e[k]; });
    return JSON.stringify({ ...caso, estaca: e, nome: 0, obra: 0, autor: 0 });
  }
  function conferir() { if (foto) $("otim-velho").hidden = foto === retrato(); }

  function condicoes() {
    const s = caso.estaca.secao, ret = s.startsWith("retangular"), ig = ret && caso.otimizador.iguais;
    $$("#faixas [data-med]").forEach((l) => { const k = l.dataset.med; l.hidden = !MED[s].includes(k) || ig && (k === "b" || k === "bb"); });
    $$("[data-iguais]").forEach((l) => { l.hidden = !ret; }); $$("[data-concreto]").forEach((l) => { l.hidden = caso.estaca.material === "aco"; });
  }
  function limpar() { vez++; foto = null; $("otim-velho").hidden = true; $("otim").innerHTML = ""; $("msg-otim").textContent = ""; $("otimizar").disabled = false; }

  function usar(e) {
    Object.assign(caso.estaca, e);
    campos().filter((c) => c.id.startsWith("f_estaca.")).forEach((c) => { const v = ler(caso, c.id.slice(2)); c.value = v == null ? "" : String(v); });
    condicoes(); mudou(); $("msg-otim").textContent = "Estaca do caso trocada: " + med(e) + ".";
  }

  function grafico(r) {
    const W = 560, H = 270, m = { e: 46, d: 14, t: 26, b: 36 }, xs = r.pontos.map((p) => p[0]), ys = r.pontos.map((p) => 100 * p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), dx = (x1 - x0) * 0.06 || x1 * 0.1, a = x0 - dx, b = x1 + dx, y1 = Math.max(...ys) * 1.12 || 1;
    const X = (v) => m.e + (v - a) / (b - a) * (W - m.e - m.d), Y = (v) => H - m.b - v / y1 * (H - m.t - m.b);
    const passo = (t) => { const p = 10 ** Math.floor(Math.log10(t / 4)), k = t / 4 / p; return (k > 5 ? 10 : k > 2 ? 5 : k > 1 ? 2 : 1) * p; };
    const px = passo(b - a), py = passo(y1), casas = Math.max(0, -Math.floor(Math.log10(px) + 1e-9)); let g = "";
    for (let v = Math.ceil(a / px) * px; v <= b; v += px) g += `<line x1="${X(v)}" x2="${X(v)}" y1="${m.t}" y2="${H - m.b}" stroke="#e6e6e6"/><text x="${X(v)}" y="${H - m.b + 14}" text-anchor="middle">${br(v, casas)}</text>`;
    for (let v = 0; v <= y1; v += py) g += `<line x1="${m.e}" x2="${W - m.d}" y1="${Y(v)}" y2="${Y(v)}" stroke="#e6e6e6"/><text x="${m.e - 6}" y="${Y(v) + 4}" text-anchor="end">${br(v, py < 1 ? 1 : 0)}</text>`;
    const f = r.pontos.filter((p) => p[2]);
    g += `<polyline points="${f.map((p) => X(p[0]).toFixed(1) + "," + Y(100 * p[1]).toFixed(1)).join(" ")}" fill="none" stroke="#5b6875" stroke-width="1.5"/>`;
    g += r.pontos.map((p) => `<circle cx="${X(p[0]).toFixed(1)}" cy="${Y(100 * p[1]).toFixed(1)}" r="${p[2] ? 3.5 : 2.5}" fill="${p[2] ? "#5b6875" : "#b9c2cb"}"><title>${med(p[3])}: ${br(p[0])} m³, folga ${pct(p[1])}</title></circle>`).join("");
    g += r.opcoes.map((o) => `<circle cx="${X(o.estaca.volume)}" cy="${Y(100 * o.estaca.folga)}" r="7" fill="${COR[cor(o)]}" stroke="#fff" stroke-width="2"><title>${o.nomes.map((n) => TITULO[n]).join(" e ")}: ${med(o.estaca.estaca)}</title></circle>`).join("");
    const leg = r.opcoes.map((o) => `<span><i style="background:${COR[cor(o)]}"></i>${o.nomes.map((n) => TITULO[n]).join(" e ")}</span>`).join("") + '<span><i style="background:#5b6875"></i>fronteira</span><span><i style="background:#b9c2cb"></i>outras que passam</span>';
    return `<div class="legenda">${leg}</div><svg viewBox="0 0 ${W} ${H}" font-size="11" fill="#5b6875" font-family="Segoe UI, Arial" role="img" aria-label="Volume e folga das estacas que passam">${g}<text x="4" y="12">folga da verificação mais apertada (%)</text><text x="${W - m.d}" y="${H - 6}" text-anchor="end">volume (m³)</text></svg>`;
  }
  const cor = (o) => o.nomes.includes("equilibrada") ? 1 : o.nomes.includes("conservadora") && !o.nomes.includes("econômica") ? 2 : 0;
  const lista = (o) => Object.entries(o).map(([k, n]) => `${esc(k)}: ${n}`).join("; ");

  function mostrar(r) {
    const cont = `${r.combinacoes} estacas calculadas; ${r.passam} passam em tudo.` + (Object.keys(r.falhas).length ? ` Não passam em: ${lista(r.falhas)}.` : "") + (Object.keys(r.fora).length ? ` Descartadas antes: ${lista(r.fora)}.` : "");
    if (!r.passam) { $("otim").innerHTML = `<p class="nok">Nenhuma estaca das faixas passa em tudo.</p><p>${cont}</p>`; return; }
    const ts = r.opcoes.map((o) => o.estaca), v0 = ts[0].volume, L = [];
    const linha = (n, f) => L.push(`<tr><td>${n}</td>${r.opcoes.map((o) => `<td>${f(o.estaca, o)}</td>`).join("")}</tr>`);
    r.medidas.forEach((k) => linha(esc(document.querySelector(`#faixas [data-med="${k}"] td`).textContent), (t) => br(t.estaca[k])));
    linha(r.aco ? "Volume externo (m³)" : "Volume da estaca (m³)", (t) => br(t.volume) + (t.volume > v0 ? ` (+${br(100 * (t.volume / v0 - 1), 0)} %)` : ""));
    if (ts[0].FS != null) linha("Fator de segurança", (t) => br(t.FS));
    linha("Resistência de projeto Rd (kN)", (t) => br(t.Rd, 0));
    linha("Recalque (mm)", (t) => t.w == null ? "sem equilíbrio" : br(t.w, 1));
    if (!r.aco) linha("Tensão no fuste (MPa)", (t) => br(t.tensao));
    Object.keys(ts[0].folgas).forEach((k) => linha("Folga: " + k, (t) => t.governa === k ? `<b>${pct(t.folgas[k])}</b>` : pct(t.folgas[k])));
    if (ts[0].folga_fraco != null) linha("Folga da capacidade só com o ensaio mais fraco", (t) => `<span class="${t.folga_fraco < 0 ? "nok" : ""}">${pct(t.folga_fraco)}</span>`);
    linha("", (t, o) => `<button type="button" data-op="${r.opcoes.indexOf(o)}">Usar esta estaca</button>`);
    const notas = [];
    if (!r.opcoes.some((o) => o.nomes.includes("equilibrada"))) notas.push("Não há opção equilibrada: nestas faixas nenhuma estaca intermediária rende mais folga por m³ que a média.");
    r.opcoes.forEach((o) => { if (o.limite.length) notas.push(`A conservadora está no máximo da faixa de ${o.limite.join(" e de ")}: ampliar a faixa muda essa opção.`); if (!o.estaca.alcance) notas.push(`${TITULO[o.nomes[0]]}: a ponta passa do alcance de algum ensaio, e o cálculo repete a última leitura.`); });
    if (r.sem_recalque) notas.push("O recalque admissível está vazio na aba Configurações: o recalque aparece, mas não entra na folga.");
    if (r.aco) notas.push("Em estaca de aço o volume é o externo, não o consumo de aço. O caso não informa a espessura da parede.");
    if (!r.tensao_adm) notas.push("A resistência estrutural da estaca não entrou na comparação.");
    $("otim").innerHTML = `<p>${cont}</p><div class="rolar"><table id="opcoes"><thead><tr><th></th>${r.opcoes.map((o) => `<th>${o.nomes.map((n) => TITULO[n]).join(" e ")}<span class="dica">${o.nomes.map((n) => POR[n]).join("; ")}</span></th>`).join("")}</tr></thead><tbody>${L.join("")}</tbody></table></div>
      ${notas.map((n) => `<p class="dica">${esc(n)}</p>`).join("")}
      <p class="dica">Folga = 1 − solicitação ÷ limite; em negrito, a verificação mais apertada, que vale como folga da estaca. A equilibrada é o ponto da fronteira mais afastado da reta entre a econômica e a conservadora.</p>
      <h2>Volume e folga</h2>${r.passam > 1 ? grafico(r) + '<p class="dica">Passe o mouse em um ponto para ler as medidas.</p>' : '<p class="dica">Só uma estaca passa.</p>'}
      <h2>Menor comprimento que passa em cada seção</h2><div class="rolar"><table><thead><tr>${r.medidas.map((k) => `<th>${NOME[k]} (m)</th>`).join("")}<th>volume (m³)</th><th>recalque (mm)</th><th>folga</th><th>governa</th><th></th></tr></thead><tbody>${r.por_secao.map((t, i) => `<tr>${r.medidas.map((k) => `<td>${br(t.estaca[k])}</td>`).join("")}<td>${br(t.volume)}</td><td>${br(t.w, 1)}</td><td>${pct(t.folga)}</td><td>${esc(t.governa)}</td><td><button type="button" data-sec="${i}">Usar</button></td></tr>`).join("")}</tbody></table></div>`;
    $$("#otim [data-op]").forEach((b) => { b.onclick = () => usar(r.opcoes[b.dataset.op].estaca.estaca); });
    $$("#otim [data-sec]").forEach((b) => { b.onclick = () => usar(r.por_secao[b.dataset.sec].estaca); });
  }
  async function buscar() {
    limpar(); const n = vez, f = retrato(); $("otimizar").disabled = true; $("msg-otim").textContent = "Calculando…";
    try { const r = await api("/api/otimizar", { caso }); if (n === vez) { $("msg-otim").textContent = ""; mostrar(r); foto = f; conferir(); } }
    catch (e) { if (n === vez) { $("msg-otim").textContent = ""; $("otim").innerHTML = `<p class="nok">${esc(e.message)}</p>`; } }
    finally { if (n === vez) $("otimizar").disabled = false; }
  }
  return { condicoes, limpar, buscar, conferir };
})();
