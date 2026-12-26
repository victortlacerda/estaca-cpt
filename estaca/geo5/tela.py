"""Passos comuns nas telas do Pile CPT: abrir um quadro, digitar e reler um campo, escolher numa lista."""
from __future__ import annotations

import time

from pywinauto.controls.hwndwrapper import InvalidWindowHandle

from . import driver as G

FIXOS = {"GeoClipboard™", "Frames", "Outputs", "Stage", "Edit", "File"}


def mostrado(campo):
    """Valor que a caixa mostra: o texto fica na moldura (TEnvTextInput) em volta do controle."""
    try:
        return float(campo.parent().window_text().replace(" ", "").replace(".", "").replace(",", "."))
    except ValueError:
        return None


class Tela:
    def __init__(self, g):
        self.g, self.raiz = g, None

    # ---------------------------------------------------------------- quadros
    def aberto(self):
        """Nome e painel do quadro aberto embaixo."""
        for _ in range(5):
            try:
                for c in self.g.main.descendants():
                    if c.class_name() == "TEnvToolPane" and c.is_visible() and c.window_text() not in FIXOS:
                        return c.window_text().strip(), c
            except InvalidWindowHandle:
                time.sleep(0.4)
        return "", None

    def quadro(self, menu, k, *nomes):
        """Abre o item k do menu e confere o nome do quadro; se o menu tiver mudado de ordem, procura em volta."""
        for i in (k, k, k - 1, k + 1, k - 2, k + 2, k - 3, k + 3, k - 4):
            if i < 1 or menu == "%i" and i == 3:             # 3 é Annotations: cobre os quadros
                continue
            if not self.g._menu([menu], self.g._popup_aberto):
                raise G.ErroGeo5(f"O menu do quadro {nomes[0]} não abriu")
            self.g.main.type_keys("{DOWN}" * i + "{ENTER}", set_foreground=True)
            t0 = time.time()
            while time.time() - t0 < 6:
                time.sleep(0.4)
                self.erro()
                nome, painel = self.aberto()
                if nome in nomes:
                    self.raiz = painel
                    self.assentar()
                    return
        raise G.ErroGeo5(f"O quadro {nomes[0]} não abriu (aberto: {self.aberto()[0]})")

    def ir(self, nome):
        """Abre o quadro pelo painel Frames, à direita, e confere o título."""
        for _ in range(4):
            w = self.janela(0.1)
            if w is not None:                                    # clicar com uma janela aberta derruba o GEO5
                self.erro()
                raise G.ErroGeo5(f"A janela {w.window_text()} ficou aberta")
            sc = [c for c in self.g.main.descendants() if c.class_name() == "TEnvToolPane" and c.window_text().strip() == "Frames"]
            sc = [c for p in sc for c in p.descendants() if c.class_name() == "TEnvToolScroller"]
            if sc:
                sc[0].click(coords=(40, FRAMES[nome]))
            t0 = time.time()
            while time.time() - t0 < 5:
                time.sleep(0.3)
                self.erro()
                aberto, painel = self.aberto()
                if aberto == nome:
                    self.raiz = painel
                    self.assentar()
                    return
        raise G.ErroGeo5(f"O quadro {nome} não abriu (aberto: {self.aberto()[0]})")

    def esperar_progresso(self, limite=25):
        """Espera a janela de progresso fechar: mexer na tela com ela aberta trava a importação dos ensaios."""
        t0 = quieto = time.time()
        while time.time() - quieto < 1.2:
            if self.g._visivel("TEnvProgressDlg") is not None:
                quieto = time.time()
            if time.time() - t0 > limite:
                raise G.ErroGeo5("A janela de progresso do GEO5 não fechou")
            time.sleep(0.2)

    def assentar(self, raiz=None, parado=0.8, limite=30):
        """Espera o quadro parar de mudar: com o PC lento, os controles aparecem aos poucos depois de cada escolha."""
        t0 = quieto = time.time()
        antes = None
        while time.time() - quieto < parado and time.time() - t0 < limite:
            try:
                agora = [(c.handle, c.is_enabled()) for c in (raiz or self.raiz).descendants() if c.is_visible()]
            except InvalidWindowHandle:
                agora = None
            if agora is None or agora != antes:
                antes, quieto = agora, time.time()
            time.sleep(0.2)

    # ---------------------------------------------------------------- controles
    def ctrl(self, classe, raiz=None):
        for tentativa in range(5):
            try:
                cs = [c for c in (raiz or self.raiz).descendants() if c.class_name() == classe and c.is_visible()]
                return sorted(cs, key=lambda c: (c.rectangle().top, c.rectangle().left))
            except InvalidWindowHandle:
                if tentativa == 4:
                    raise
                time.sleep(0.4)

    def campos(self, raiz=None, ativos=True):
        return [c for c in self.ctrl("TEnvTextInputControl", raiz) if c.is_enabled() or not ativos]

    def botao(self, texto, raiz=None):
        for _ in range(30):                                       # o quadro é redesenhado depois de cada escolha
            for c in self.ctrl("TEnvButton", raiz):
                if c.window_text().replace("&", "").strip() == texto:
                    return c
            time.sleep(0.3)
        raise G.ErroGeo5(f"Não achei o botão {texto}")

    def marcar(self, texto, ligado, raiz=None):
        """Caixa de marcar pelo texto: o estado sai da imagem (o controle do GEO5 não informa)."""
        t0, c = time.time(), None
        while c is None and time.time() - t0 < 20:
            c = next((x for x in self.ctrl("TEnvCheckBox", raiz) if x.window_text().strip() == texto), None)
            if c is None:
                time.sleep(0.4)
        if c is None:
            raise G.ErroGeo5(f"Não achei a opção {texto}")
        for _ in range(3):
            if marcada(c) == ligado:
                return
            c.set_focus()
            time.sleep(0.2)
            c.type_keys("{SPACE}", set_foreground=False)
            time.sleep(0.4)
            self.assentar()
        raise G.ErroGeo5(f"A opção {texto} não mudou")

    def lista(self, d, item):
        d.set_focus()
        time.sleep(0.2)
        for tecla in ["{HOME}"] + ["{DOWN}"] * item:
            d.type_keys(tecla, set_foreground=False)
            time.sleep(0.3)
        self.assentar(d.top_level_parent(), 0.6)

    def texto(self, campo, s):
        campo.click()
        time.sleep(0.15)
        campo.type_keys("{HOME}+{END}{DEL}" + G._escapar(s) + "{TAB}", set_foreground=True, with_spaces=True)
        time.sleep(0.3)

    def digitar(self, campo, v, casas=2):
        """Digita e relê a caixa: com o PC ocupado o GEO5 perde teclas e fica com o valor antigo."""
        x = None
        for k in range(4):
            campo.click()
            time.sleep(0.15)
            campo.type_keys("{HOME}+{END}{DEL}^a{BACKSPACE}" + f"{v:.{casas}f}".replace(".", ",") + "{TAB}", set_foreground=True)
            time.sleep(0.35)
            self.erro()
            x = mostrado(campo)
            if x is None or abs(x - round(v, casas)) < 0.51 * 10 ** -min(casas, 2):
                return
        raise G.ErroGeo5(f"O GEO5 ficou com {x} num campo em que o app digitou {v:.{casas}f}")

    # ---------------------------------------------------------------- janelas
    def janela(self, espera=8, titulo=None):
        t0 = time.time()
        while time.time() - t0 < espera:
            for w in self.g.janelas():
                try:
                    if w.is_visible() and w.handle != self.g.main.handle and w.class_name() != "TApplication" and (titulo is None or titulo in w.window_text()):
                        return w
                except InvalidWindowHandle:
                    pass
            time.sleep(0.2)
        return None

    def erro(self):
        m = self.g._visivel("TMsgBox")
        if m is not None:
            txt = " ".join(c.window_text() for c in m.descendants() if c.window_text()).strip()
            self.g._responder(m, ("OK",))
            raise G.ErroGeo5(f"O GEO5 mostrou uma mensagem: {txt[:300]}")


def marcada(c):
    from .foto import foto
    im = foto(c.handle).convert("L")
    h = min(im.height, 17)
    dentro = im.crop((3, 3, h - 4, h - 4))
    return min(dentro.getdata()) < 110


# posição (y) de cada quadro no painel Frames, com "Carry out soil classification" desligado
FRAMES = {"Project": 11, "Settings": 33, "CPT": 62, "GWT + NSF": 84, "Profile": 106, "Soils": 128, "Assign": 150, "Construction": 179,
          "Geometry": 201, "Bearing capacity": 230, "Settlement": 252}
