# Verificador de Assinaturas (MVP)

Triagem automatizada de assinatura/rubrica em contratos bancários (CCB) em PDF.
O Gemini analisa **a página inteira** (os PDFs são scans, sem texto nativo) e dá
um sinal por página; um analista humano valida os casos duvidosos.

> Regra de ouro: na dúvida, revisão humana. **Falso positivo** (dizer que está
> assinado sem estar) é o pior erro. Requisito do cliente: **todas as páginas**
> precisam de marca para o documento ser `ASSINADO`.

## Estrutura

```
leitor_pdf/
├── config/config.yaml          # modelo, dpi, limites (sem hardcode)
├── prompts/analise_assinatura.txt   # prompt versionável (o que iteramos p/ "treinar")
├── verificador/                # pacote com a lógica
│   ├── config.py    # carrega config.yaml + .env
│   ├── rendering.py # PDF -> imagens de página
│   ├── gemini.py    # chamada ao Gemini + retry + parse JSON
│   ├── decision.py  # regra por página / por documento
│   ├── report.py    # grava resultados.json / .csv
│   └── pipeline.py  # orquestra tudo
├── scripts/
│   ├── fase0.py          # roda o pipeline
│   └── listar_modelos.py # lista modelos da sua API key
├── data/
│   ├── input/            # PDFs de entrada
│   └── gabarito/gabarito.csv   # "verdade" por página, p/ medir acurácia
├── output/
│   ├── paginas/          # imagens renderizadas (o analista abre p/ conferir)
│   ├── resultados.json
│   └── resultados.csv    # analista valida aqui (colunas validacao/correcao)
├── eval/avaliar.py       # compara resultado vs gabarito -> acurácia, FP/FN
├── .env / .env.example
└── requirements.txt
```

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # e cole sua GEMINI_API_KEY (formato AIza...)
```

Pegue a chave (grátis) em https://aistudio.google.com/apikey

## Uso

```bash
python scripts/fase0.py                     # processa data/input inteiro
python scripts/fase0.py data/input/arquivo.pdf
python scripts/fase0.py --modelo gemini-2.5-flash --dpi 200
python scripts/fase0.py --paralelo 8         # mais páginas em paralelo
python scripts/fase0.py --sem-cache          # reanalisa tudo (ignora o cache)
python scripts/listar_modelos.py            # ver modelos disponíveis
```

**Eficiência do processo:** as páginas são analisadas **em paralelo** (a chamada
é I/O-bound) com os disparos espaçados por `intervalo_entre_chamadas_seg` para
respeitar o limite/minuto. O resultado de cada página fica em **cache** por
`hash(imagem+prompt+modelo)`: ao iterar o prompt, só as páginas afetadas são
reenviadas. O relatório é salvo **a cada PDF**, então uma falha no meio não
perde o que já rodou. Ajuste `max_paralelo`, `intervalo_entre_chamadas_seg` e
`usar_cache` em `config/config.yaml`.

Saída: `output/resultados.csv` (um registro por página) + as imagens em
`output/paginas/`. O analista abre o CSV no Excel, confere cada página contra a
imagem e preenche `validacao_analista` (OK/CORRIGIR) e `correcao_analista`.

## Medir acurácia ("treino" do prompt)

Não há fine-tuning do Gemini aqui — "melhorar o modelo" = **iterar o prompt +
exemplos + medir**. Ciclo:

1. Preencha `data/gabarito/gabarito.csv` com o verdadeiro por página
   (`gabarito_assinatura_presente` = true/false).
2. `python scripts/fase0.py` para gerar os resultados.
3. `python eval/avaliar.py` — mostra acerto, **falsos positivos** (crítico) e
   falsos negativos.
4. Ajuste `prompts/analise_assinatura.txt` e repita, comparando os números.

## Notas

- Coordenadas de recorte **não são usadas**: manda-se a página inteira, mais
  robusto para scans tortos.
- Limitação conhecida: a **rubrica** (marca pequena) é o ponto fraco de acurácia
  — o Gemini pode marcá-la como "vazio" com alta confiança. É o foco da fase de
  iteração do prompt/avaliação.
- Dados desta fase são fictícios. Antes de dados reais: revisar PII/LGPD (mascarar
  ou migrar para infra própria/Vertex AI).
