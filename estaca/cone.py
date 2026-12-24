"""Resistência de ponta equivalente do cone (qc) na zona da ponta da estaca, por método do GEO5 Pile CPT.

Cada ensaio é uma poligonal (z, qc) com z em metros a partir do terreno do ensaio; entre leituras o valor é interpolado em linha reta.
"""
from __future__ import annotations

from bisect import bisect_right


class Curva:
    """Poligonal z → valor; fora do ensaio devolve o valor da leitura mais próxima."""

    def __init__(self, zs, vs):
        self.z, self.v = list(zs), list(vs)

    def __call__(self, z):
        if z <= self.z[0]:
            return self.v[0]
        if z >= self.z[-1]:
            return self.v[-1]
        i = bisect_right(self.z, z) - 1
        a, b = self.z[i], self.z[i + 1]
        return self.v[i] if b == a else self.v[i] + (self.v[i + 1] - self.v[i]) * (z - a) / (b - a)

    def media(self, a, b):
        """Média exata da poligonal entre a e b."""
        if b <= a:
            return self(a)
        ps = [a] + [z for z in self.z if a < z < b] + [b]
        return sum((self(p) + self(q)) / 2 * (q - p) for p, q in zip(ps, ps[1:])) / (b - a)


def _malha(a, b, passo):
    n = max(1, round((b - a) / passo))
    return [a + (b - a) * i / n for i in range(n + 1)]


def _media(vs):
    """Média pela regra dos trapézios em malha uniforme."""
    return vs[0] if len(vs) == 1 else (sum(vs) - (vs[0] + vs[-1]) / 2) / (len(vs) - 1)


def koppejan(qc, zb, D, n=100, acima=None, limite_iii=None):
    """EN 1997-2 (D.7) e NEN 6743: qc,I e qc,II na zona de 0,7D a 4D abaixo da ponta, qc,III em 8D acima.

    Procura a profundidade crítica d_crit que dá a menor pressão de ponta. acima: altura da zona III (padrão 8D);
    limite_iii: teto de qc,III (2 MPa na estaca hélice com ensaio feito antes da execução)."""
    passo = D / n
    zs = _malha(zb, zb + 4 * D, passo)
    q = [qc(z) for z in zs]
    ha = min(8 * D if acima is None else acima, zb)
    zu = _malha(zb, zb - ha, passo) if ha <= 0 else [zb - ha * i / max(1, round(ha / passo)) for i in range(max(1, round(ha / passo)) + 1)]
    qu = [qc(z) for z in zu]
    if limite_iii is not None:
        qu = [min(v, limite_iii) for v in qu]
    melhor, soma = None, 0.0
    for k in range(1, len(zs)):
        soma += (q[k - 1] + q[k]) / 2
        if k < round(0.7 * n):
            continue
        qi = soma / k
        m, env = q[k], [q[k]]
        for j in range(k - 1, -1, -1):          # de d_crit para cima, só vale o menor valor já encontrado
            m = min(m, q[j])
            env.append(m)
        qii = _media(env)
        e3 = []
        for v in qu:                             # começa no menor valor de qc,II e segue acima da ponta
            m = min(m, v)
            e3.append(m)
        qiii = _media(e3)
        p = 0.5 * ((qi + qii) / 2 + qiii)
        if melhor is None or p < melhor["media"] - 1e-12:
            melhor = {"qI": qi, "qII": qii, "qIII": qiii, "media": p, "dcrit": zs[k] - zb, "z_acima": zu[-1],
                      "env_baixo": list(zip(zs[k::-1], env)), "env_cima": list(zip(zu, e3))}
    return melhor


def lcpc(qc, zb, D, n=200):
    """Bustamante e Gianeselli: média em ±1,5D, corte fora de 0,7 a 1,3 da média e nova média do que sobrou."""
    a, b = max(0.0, zb - 1.5 * D), zb + 1.5 * D
    qm = qc.media(a, b)
    vs = [qc(z) for z in _malha(a, b, 3 * D / n)]
    ficam = [v for v in vs if 0.7 * qm <= v <= 1.3 * qm]
    return {"qm": qm, "qeq": sum(ficam) / len(ficam) if ficam else qm, "de": a, "ate": b, "cortados": len(vs) - len(ficam), "total": len(vs)}
