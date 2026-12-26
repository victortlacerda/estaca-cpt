# Estaca por CPT · GEO5 2024 Pile CPT

Calcula a capacidade de carga e o recalque de uma estaca a partir de ensaios de cone (CPT), confere o resultado no GEO5 2024
(módulo Pile CPT) e gera a memória de cálculo em ABNT (PDF, Word e HTML).

## Como abrir

Dê dois cliques em `PROGRAMA_GEO5.bat`. A interface abre no navegador. Na primeira vez, instale as bibliotecas:

```
pip install -r requirements.txt
```

O cálculo manual e a memória funcionam sem o GEO5. A conferência precisa do GEO5 2024 instalado.

## O que faz

* **Métodos**: EN 1997-2, NEN 6743, LCPC (Bustamante) e Schmertmann.
* **Estacas**: os 13 tipos do Pile CPT, com seção circular ou retangular, com ou sem base alargada.
* **Ensaios CPT**: um ou vários, colados como tabela ou lidos de arquivo de texto ou GEF, ou importados da planilha
  padrão .xlsx (botão para baixar na aba Ensaios CPT; cada aba da planilha é um ensaio).
* **Verificação**: fator de segurança, estados limites ou EN 1997-2 com ξ3 e ξ4.
* **Recalque**: curva carga-recalque pelos gráficos da NEN 6743 mais o encurtamento da estaca.
* **Atrito negativo**, terreno acabado abaixo do terreno do ensaio, nível d'água e solo pré-adensado.
* **Desenho editável**: as medidas são digitadas direto no corte; a vista 3D acompanha.
* **GEO5 confere**: preenche o Pile CPT, lê o relatório e compara termo por termo.
* **Otimizador** (aba própria, opcional): calcula as estacas das faixas de seção e comprimento informadas e compara a econômica, a
  equilibrada e a conservadora, com volume, recalque e a folga de cada verificação. A estaca do caso só muda quando o usuário escolhe.

### Como o otimizador escolhe

Folga = 1 − solicitação ÷ limite. A folga da estaca é a da verificação mais apertada. Só entram estacas que passam em tudo.

* Econômica: menor volume.
* Conservadora: maior folga dentro das faixas.
* Equilibrada: entre as estacas em que só se ganha folga com mais volume (a fronteira), a mais afastada da reta que liga a econômica à
  conservadora, com os dois eixos entre 0 e 1. Dali em diante cada m³ a mais rende menos folga que a média.

Estacas com a ponta além do alcance dos ensaios são descartadas, a menos que o usuário aceite. A resistência estrutural só entra se
a tensão admissível no fuste for informada.

## Limites

* Uma estaca isolada. O grupo de estacas tem módulo próprio no GEO5.
* Não cobre SPT, NBN EN 1997-1 ANB, classificação automática do solo nem liquefação, que o Pile CPT também tem.
* A estaca tem de ter mais de 8 diâmetros de comprimento no solo, como o GEO5 exige.
