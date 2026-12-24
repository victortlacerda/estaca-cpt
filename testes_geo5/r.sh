#!/bin/bash
# uso: r.sh N < codigo ; manda o passo N e mostra a resposta
D=/c/Users/User/estaca-cpt/testes_geo5
S=$D/sessoes/$(cat $D/sessao.txt)
cat > $S/$1.t && mv $S/$1.t $S/$1.py
for i in $(seq 1 330); do [ -f $S/$1.out ] && break; sleep .3; done; cat $S/$1.out
