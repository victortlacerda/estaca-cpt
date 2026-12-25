exec((R/'base.py').read_text(encoding='utf8')); c=caso(4)
P.ajustes(t,c); P.perfil(t,c); t.ir("Soils")
w=P._abre(t, lambda: t.ctrl("TEnvToolScroller")[0].click(coords=(93, 11)), "Add new soils"); ft('solos',w); dump(w)
