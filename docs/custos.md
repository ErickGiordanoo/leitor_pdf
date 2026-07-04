# Custos do Projeto — Verificador de Assinaturas

> Estimativa de custo da API do Gemini para o pipeline de verificação de
> assinatura por **página inteira** (1 chamada de API por página do PDF).
>
> Base de medição: **743 tokens de entrada por página** (imagem renderizada a
> 150 DPI + prompt), medido com `count_tokens` em um PDF real. Saída JSON
> estimada em ~180 tokens por página.
>
> Última atualização: 2026-07-03.

---

## 1. Preços da API (tier pago, por 1M de tokens)

Fonte: https://ai.google.dev/gemini-api/docs/pricing

| Modelo | Entrada (imagem) | Saída | Batch (–50%) |
|---|---|---|---|
| `gemini-3.5-flash` ⭐ | $1.50 | $9.00 | metade do valor |
| `gemini-2.5-flash` | $0.30 | $2.50 | metade do valor |
| `gemini-2.5-flash-lite` | $0.10 | $0.40 | metade do valor |
| `gemini-2.0-flash` | $0.10 | $0.40 | metade do valor |

> ⭐ `gemini-3.5-flash` é o mais **preciso** nos testes (pegou rubrica pequena que
> o 2.5-flash perdeu), mas é **~5× mais caro** na entrada e **~3,6× na saída**.
> Além disso é um modelo **"thinking"**: gera tokens de raciocínio que **contam
> na saída** (a parte cara), então o custo real por página tende a ser MAIOR que
> a conta simples abaixo. Medir o uso real de tokens antes de fechar volume.

> **Tier gratuito**: custo $0, porém com limite de requisições por dia (RPD).
> Foi o limite gratuito que travou os testes. O custo abaixo só passa a valer
> quando o billing (cobrança) for ativado na conta.

---

## 2. Custo por página e por PDF

Cálculo por página = (743 × preço_entrada + 180 × preço_saída) / 1.000.000

| Modelo | Por página | PDF 2 pág | PDF 4 pág | **Média (3 pág)** |
|---|---|---|---|---|
| `gemini-3.5-flash` (saída ~180 tok) | ~$0.0027 | ~$0.0054 | ~$0.0108 | **~$0.0081** |
| `gemini-3.5-flash` (saída ~500 tok c/ thinking) | ~$0.0056 | ~$0.011 | ~$0.022 | **~$0.017** |
| `gemini-2.5-flash` | ~$0.00068 | ~$0.0014 | ~$0.0027 | **~$0.0020** |
| `gemini-2.5-flash-lite` | ~$0.00015 | ~$0.0003 | ~$0.0006 | **~$0.0005** |

> Para o 3.5-flash mostro duas linhas porque o custo depende de quantos tokens de
> raciocínio ("thinking") ele gera. O valor real fica entre elas — por isso o
> próximo passo é medir o uso de tokens de verdade.

Em reais (câmbio de referência **R$5,50/USD**):

| Modelo | Por PDF (média 3 pág) |
|---|---|
| `gemini-3.5-flash` | **~R$0,04 a R$0,09** (depende do thinking) |
| `gemini-2.5-flash` | **~R$0,011** (≈ 1 centavo) |
| `gemini-2.5-flash-lite` | **~R$0,003** (≈ 0,3 centavo) |

---

## 3. Projeção por volume mensal (`gemini-2.5-flash`, média 3 pág/PDF)

| Volume/mês | Custo (USD) | ≈ BRL |
|---|---:|---:|
| 1.000 PDFs | ~$2 | ~R$11 |
| 10.000 PDFs | ~$20 | ~R$110 |
| 50.000 PDFs | ~$100 | ~R$550 |
| 100.000 PDFs | ~$200 | ~R$1.100 |

Com `flash-lite` os valores caem ~4×; com **Batch tier**, mais 50%.

---

## 4. O que aumenta ou diminui o custo

| Fator | Efeito no custo | Observação |
|---|---|---|
| Nº de páginas do PDF | Linear (1 chamada/página) | Requisito do cliente: todas as páginas |
| DPI de renderização | Baixo | 743 tok/página a 150 DPI; subir DPI aumenta pouco |
| **Tamanho da saída JSON** | **Alto por token** | Saída custa ~8× a entrada — manter JSON enxuto |
| Few-shot (imagens de exemplo) | Sobe a entrada p/ ~2.000 tok/pág | Ainda ~$0.001/pág; entrada é barata |
| Abordagem **agêntica** (multi-passo) | Multiplica nº de chamadas | Encarece — deixar pós-MVP |
| `flash-lite` em vez de `flash` | ~4× mais barato | Só se a acurácia aguentar |
| Batch tier | –50% | Processamento assíncrono |
| Idempotência (não reprocessar hash) | Evita custo duplicado | Já previsto no plano |

---

## 5. Premissas e ressalvas

- Valores **estimados**; o custo real depende do tamanho exato da saída e do
  número de páginas de cada documento.
- Medição feita em `gemini-2.5-flash`; a contagem de tokens da imagem pode
  variar levemente por modelo.
- Câmbio USD/BRL é volátil — recalcular na data de uso.
- `antigravity` foi **descartado**: não aceita imagem (erro 400
  `Image input modality`), logo não serve para esta tarefa de visão.
- Antes de dados reais em produção: revisar PII/LGPD (o tier gratuito pode usar
  os dados para treino; migrar para tier pago/Vertex AI se necessário).
