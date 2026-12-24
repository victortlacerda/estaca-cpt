t.quadro('%i',2,'Settings'); t.marcar('Carry out soil classification',False)
t.botao('Select\rsettings').click(); w=t.janela(); time.sleep(.5); gr=t.ctrl('TEnvDataGrid',w)[0]; gr.click_input(coords=(120,29)); time.sleep(.4); t.botao('OK',w).click(); time.sleep(1)
t.botao('Edit').click(); w=t.janela(); time.sleep(.8)
def dd(k): return t.ctrl('TEnvDropDown',w)[k]
for a in (2,1,0):
    t.lista(dd(0),a); ft(f'met{a}',w)
    if a==2: dump(w)
t.lista(dd(1),0); t.botao('OK',w).click(); time.sleep(1); print(jan())
t.marcar('Consider negative skin friction',True); dump(); ft('settings_nsf'); t.marcar('Consider negative skin friction',False)
