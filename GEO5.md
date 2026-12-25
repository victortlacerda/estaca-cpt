# Como o programa conversa com o GEO5 (Pile CPT)

O GEO5 não tem API. O programa abre o Pile CPT instalado no computador e preenche as telas como uma pessoa faria, com a
biblioteca **pywinauto**.

1. Settings: parte da configuração **Brasil** e troca método, verificação e coeficientes pelos do caso.
2. Profile, Soils e Assign: camadas e solos.
3. CPT > Import > Format GEF: o programa grava um arquivo GEF por ensaio, já com o deslocamento da cota.
4. GWT, Construction e Geometry: água, atrito negativo, cargas e estaca.
5. Bearing capacity e Settlement calculam. File > Print document grava o relatório em texto.
6. O programa confere se os dados do relatório são os do caso e compara os resultados.

## Cuidados

* Não use o teclado nem o mouse enquanto o GEO5 trabalha.
* Só um programa usa o GEO5 por vez. O arquivo `geo5_testes\GEO5_EM_USO.lock`, na pasta do usuário, guarda a vez.
* O programa só fecha o GEO5 que ele mesmo abriu.

## O que o GEO5 faz, medido nos relatórios

* **Fuste:** trapézios entre as leituras, as mudanças de camada e os pontos em que qc cruza 2 MPa, com o αs da camada logo abaixo.
* **Base alargada:** o fuste usa o perímetro do fuste em todo o comprimento.
* **Terreno acabado:** a redução de qc pela escavação entra só na ponta. A memória reduz também no fuste, como diz a ajuda do
  GEO5, a favor da segurança; a comparação usa a regra do GEO5.
* **Schmertmann:** αp vem da tabela do LCPC.
* **Solos no Schmertmann:** o quadro Soils esconde OCR, grãos e αs; o programa preenche os solos com outro método e troca depois.
* **Cascalho fino:** sem redução de αs. Areia grossa 0,75 e cascalho 0,5.
* **Módulo da estaca:** fixo pelo material (concreto 20 GPa, aço 210, madeira 15). A comparação usa esse valor; a memória, o E informado.
* **Recalque:** as resistências são divididas por ξ3 (EN 1997-2), por 1/ξ (NEN 6743) e por k antes de entrar nos gráficos.
* **Atrito negativo:** entra na carga do recalque, não no fator de segurança. A memória soma nos dois.
* **Camada deslizante:** o atrito negativo é o menor entre K0·tan δ·σ'v e a coesão da camada.
* **Importação:** a janela Adding or updating tests às vezes não fecha. O programa prende o GEO5 a um núcleo do processador
  durante a importação e, se ainda assim travar, fecha a janela e importa de novo.
