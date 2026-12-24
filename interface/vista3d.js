// Vista 3D: bloco de solo cortado em dois planos de fundo, camadas coloridas, nível d'água e a estaca inteira. Canvas 2D sem biblioteca.
"use strict";
(function () {
  const st = { giro: 35, alt: 20, zoom: 1, m: null, cv: null };
  function desenhar(cv, m) {
    if (!st.cv) {
      st.cv = cv; let ant = null;
      cv.addEventListener("pointerdown", (e) => { ant = [e.clientX, e.clientY]; cv.setPointerCapture(e.pointerId); });
      cv.addEventListener("pointermove", (e) => { if (!ant) return; st.giro += (e.clientX - ant[0]) * 0.4; st.alt = Math.max(2, Math.min(80, st.alt + (e.clientY - ant[1]) * 0.4)); ant = [e.clientX, e.clientY]; render(); });
      cv.addEventListener("pointerup", () => { ant = null; });
      cv.addEventListener("wheel", (e) => { e.preventDefault(); st.zoom = Math.max(0.5, Math.min(6, st.zoom * (e.deltaY < 0 ? 1.1 : 0.9))); render(); }, { passive: false });
      cv.addEventListener("dblclick", () => { Object.assign(st, { giro: 35, alt: 20, zoom: 1 }); render(); });
      new ResizeObserver(render).observe(cv);
    }
    st.m = m; render();
  }
  const tom = (cor, f) => "rgb(" + [1, 3, 5].map((i) => Math.min(255, Math.round(parseInt(cor.slice(i, i + 2), 16) * f))).join(",") + ")";
  function render() {
    const m = st.m, cv = st.cv; if (!m || !cv.clientWidth) return;
    const W = cv.clientWidth, H = cv.clientHeight, dpr = window.devicePixelRatio || 1; cv.width = W * dpr; cv.height = H * dpr;
    const g = cv.getContext("2d"); g.scale(dpr, dpr); g.lineJoin = "round";
    const gr = st.giro * Math.PI / 180, al = st.alt * Math.PI / 180, c = Math.cos(gr), s = Math.sin(gr), ca = Math.cos(al), sa = Math.sin(al);
    const zf = m.zf, lado = Math.max(zf * 0.24, m.lado * 2);
    // câmera em (−s, −c) no plano: profundidade cresce para o fundo
    const P = ([x, y, z]) => [x * c - y * s, z * ca + (-(x * s + y * c)) * sa], fundo = ([x, y, z]) => (x * s + y * c) * ca + z * sa;
    const lim = [[-lado, -lado], [lado, -lado], [lado, lado], [-lado, lado]].flatMap(([x, y]) => [[x, y, -Math.max(m.topo, 0)], [x, y, zf]]).map(P);
    const X = lim.map((p) => p[0]), Y = lim.map((p) => p[1]), x0 = Math.min(...X), x1 = Math.max(...X), y0 = Math.min(...Y), y1 = Math.max(...Y);
    const k = st.zoom * Math.min((W - 30) / (x1 - x0), (H - 20) / (y1 - y0));
    const S = (p) => { const [x, y] = P(p); return [W / 2 + (x - (x0 + x1) / 2) * k, H / 2 + (y - (y0 + y1) / 2) * k]; };
    const pol = (pts, cor, borda, lw) => { g.beginPath(); pts.forEach((p, i) => { const q = S(p); i ? g.lineTo(...q) : g.moveTo(...q); }); g.closePath(); g.fillStyle = cor; g.fill(); if (borda) { g.strokeStyle = borda; g.lineWidth = lw || 0.8; g.stroke(); } };
    const xf = s >= 0 ? lado : -lado, yf = c >= 0 ? lado : -lado;           // planos do fundo
    const zt = m.h;
    pol([[-lado, -lado, zf], [lado, -lado, zf], [lado, lado, zf], [-lado, lado, zf]], "#cdbd92", "#8a6d3b");
    for (const cm of m.camadas) {
      const a = Math.max(cm.a, zt), b = Math.min(cm.b, zf); if (b <= a) continue;
      pol([[xf, -lado, a], [xf, lado, a], [xf, lado, b], [xf, -lado, b]], tom(cm.cor, 0.94), "#8a6d3b");
      pol([[-lado, yf, a], [lado, yf, a], [lado, yf, b], [-lado, yf, b]], cm.cor, "#8a6d3b");
    }
    if (m.na != null && m.na < zf && m.na >= zt) pol([[-lado, -lado, m.na], [lado, -lado, m.na], [lado, lado, m.na], [-lado, lado, m.na]], "rgba(37,125,224,0.22)", "#257de0");
    const corpo = (pts, a, b) => {                                          // prisma: faces laterais visíveis e topo
      const n = pts.length;
      const fs = pts.map((p, i) => { const q = pts[(i + 1) % n], nx = q[1] - p[1], ny = -(q[0] - p[0]), t = Math.hypot(nx, ny); return { p, q, v: (nx * s + ny * c) / t, d: fundo([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0]) }; }).filter((f) => f.v < 0).sort((u, w) => w.d - u.d);
      for (const f of fs) pol([[...f.p, a], [...f.q, a], [...f.q, b], [...f.p, b]], tom(m.cor, 0.72 + 0.32 * -f.v), n > 8 ? tom(m.cor, 0.72 + 0.32 * -f.v) : "#444", 0.8);
      pol(pts.map((p) => [...p, a]), tom(m.cor, 1.08), "#444", 1);
      const vis = fs.map((f) => [f.p, f.q]).flat(); g.strokeStyle = "#444"; g.lineWidth = 1;
      g.beginPath(); fs.slice().sort((u, w) => pts.indexOf(u.p) - pts.indexOf(w.p)).forEach((f) => { g.moveTo(...S([...f.p, b])); g.lineTo(...S([...f.q, b])); }); g.stroke();
      return vis;
    };
    const forma = (q) => q.circ ? Array.from({ length: 40 }, (_, i) => [q.a / 2 * Math.cos(i * Math.PI / 20), q.a / 2 * Math.sin(i * Math.PI / 20)]) : [[-q.a / 2, -q.b / 2], [q.a / 2, -q.b / 2], [q.a / 2, q.b / 2], [-q.a / 2, q.b / 2]];
    for (const q of m.corpos.slice().sort((u, w) => w.z0 - u.z0)) corpo(forma(q), q.z0, q.z1);
    // terreno acabado: contorno do topo
    g.setLineDash([5, 3]); g.strokeStyle = "#6b4e1e"; g.lineWidth = 1; g.beginPath();
    [[-lado, -lado], [lado, -lado], [lado, lado], [-lado, lado], [-lado, -lado]].forEach((p, i) => { const q = S([...p, zt]); i ? g.lineTo(...q) : g.moveTo(...q); }); g.stroke(); g.setLineDash([]);
    g.font = "12px Segoe UI, Arial"; g.fillStyle = "#1c2733";
    const [ax, ay] = S([0, 0, m.corpos[0].z0]); const f = m.Fsd;
    g.strokeStyle = g.fillStyle = "#b3261e"; g.lineWidth = 2; g.beginPath(); g.moveTo(ax, ay - 34); g.lineTo(ax, ay - 7); g.stroke(); g.beginPath(); g.moveTo(ax, ay - 2); g.lineTo(ax - 5, ay - 11); g.lineTo(ax + 5, ay - 11); g.fill();
    g.fillStyle = "#1c2733"; g.fillText(`Fs,d = ${String(f).replace(".", ",")} kN`, ax + 9, ay - 22);
  }
  window.Vista3D = { desenhar };
})();
