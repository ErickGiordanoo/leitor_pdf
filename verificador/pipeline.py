"""
Orquestracao do pipeline de verificacao de assinaturas.

Fluxo por PDF:
  renderiza cada pagina -> Gemini analisa a pagina inteira ->
  regra por pagina -> regra por documento -> registro no relatorio.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace

from . import config as cfgmod
from . import decision, rendering, report
from .cache import CacheDisco
from .gemini import GeminiAnalyzer, ModeloNaoAceitaImagem
from .ratelimit import RateLimiter


def processar_pdf(analyzer: GeminiAnalyzer, cfg: SimpleNamespace, pdf_path: Path):
    print("=" * 78)
    print(f"PDF: {pdf_path.name}")

    pasta_paginas = cfgmod.caminho(cfg, cfg.paths.paginas)
    imagens = rendering.renderizar_paginas(pdf_path, cfg.renderizacao.dpi, pasta_paginas)
    total = len(imagens)
    max_par = max(1, int(getattr(cfg.ia, "max_paralelo", 1)))
    print(f"  paginas: {total}   dpi: {cfg.renderizacao.dpi}   paralelo: {max_par}")
    print("-" * 78)

    limite = cfg.regras_decisao.limite_confianca

    def trabalho(indice: int, img: Path):
        num = indice + 1
        registro = report.novo_registro(
            pdf_path.name, num, total, img, cfg.ia.modelo, cfg.renderizacao.dpi
        )
        obj, bruto = analyzer.analisar_imagem(img)
        if obj is None:
            registro["status_pagina"] = "ERRO_ANALISE"
            registro["erro"] = str(bruto)[:300]
            return num, "ERRO_ANALISE", registro, obj, bruto
        st = decision.status_pagina(obj, limite)
        registro.update({
            "status_pagina": st,
            "assinatura_presente": obj.get("assinatura_presente"),
            "tipo_marcacao": obj.get("tipo_marcacao"),
            "confianca": obj.get("confianca"),
            "localizacao": obj.get("localizacao"),
            "o_que_vejo": obj.get("o_que_vejo"),
            "observacao_gemini": obj.get("observacao"),
        })
        return num, st, registro, obj, bruto

    # Paginas sao I/O-bound (esperam a rede): rodam em paralelo, com o disparo
    # das chamadas espacado pelo rate limiter compartilhado no analyzer.
    resultados: dict[int, tuple[str, dict]] = {}
    with ThreadPoolExecutor(max_workers=max_par) as executor:
        futuros = [executor.submit(trabalho, i, img) for i, img in enumerate(imagens)]
        try:
            for fut in as_completed(futuros):
                num, st, registro, obj, bruto = fut.result()
                resultados[num] = (st, registro)
                if st == "ERRO_ANALISE":
                    print(f"  pag {num}: [ERRO_ANALISE] -> {str(bruto)[:100]}")
                else:
                    print(f"  pag {num}: {st:14s} "
                          f"presente={str(obj.get('assinatura_presente')):5s} "
                          f"conf={obj.get('confianca')} tipo={obj.get('tipo_marcacao')}")
                    print(f"          obs={obj.get('observacao')}")
        except ModeloNaoAceitaImagem:
            for f in futuros:
                f.cancel()
            raise

    status_paginas = [resultados[n][0] for n in sorted(resultados)]
    linhas = [resultados[n][1] for n in sorted(resultados)]

    veredito = decision.status_documento(
        status_paginas, cfg.regras_decisao.exige_marca_em_todas_paginas
    )
    for linha in linhas:
        linha["status_documento"] = veredito
    print("-" * 78)
    print(f"  >>> DOCUMENTO: {veredito}")
    return veredito, linhas


def rodar(cfg: SimpleNamespace, alvo: Path | None = None):
    """Processa um PDF ou uma pasta; grava o relatorio e retorna o resumo."""
    api_key = cfgmod.carregar_api_key()
    prompt = cfgmod.caminho(cfg, cfg.paths.prompt).read_text(encoding="utf-8")

    json_path = cfgmod.caminho(cfg, cfg.paths.resultados_json)
    csv_path = cfgmod.caminho(cfg, cfg.paths.resultados_csv)

    rate_limiter = RateLimiter(getattr(cfg.ia, "intervalo_entre_chamadas_seg", 0))
    cache = CacheDisco(json_path.parent / ".cache",
                       ativo=bool(getattr(cfg.ia, "usar_cache", True)))
    analyzer = GeminiAnalyzer(
        api_key=api_key,
        modelo=cfg.ia.modelo,
        prompt=prompt,
        temperatura=cfg.ia.temperatura,
        max_tentativas=cfg.ia.max_tentativas,
        backoff_base_seg=cfg.ia.backoff_base_seg,
        cache=cache,
        rate_limiter=rate_limiter,
    )

    alvo = Path(alvo) if alvo else cfgmod.caminho(cfg, cfg.paths.input)
    pdfs = rendering.listar_pdfs(alvo)
    print(f"Modelo: {cfg.ia.modelo} | DPI: {cfg.renderizacao.dpi} | "
          f"paralelo: {getattr(cfg.ia, 'max_paralelo', 1)} | "
          f"intervalo: {getattr(cfg.ia, 'intervalo_entre_chamadas_seg', 0)}s | "
          f"cache: {'on' if cache.ativo else 'off'} | PDFs: {len(pdfs)}\n")

    resumo = {}
    try:
        for pdf in pdfs:
            veredito, linhas = processar_pdf(analyzer, cfg, pdf)
            resumo[pdf.name] = veredito
            # Salva a cada PDF: se algo falhar adiante, o ja processado nao se perde.
            report.salvar(linhas, json_path, csv_path)
    except ModeloNaoAceitaImagem as e:
        # aborta imediatamente para nao gastar quota nas demais paginas
        print("\n" + "!" * 78)
        print(f"ABORTADO: {e}")
        print("!" * 78)
        return resumo

    print("\n" + "=" * 78)
    print("RESUMO GERAL")
    for nome, veredito in resumo.items():
        print(f"  {nome:30s} -> {veredito}")
    print("-" * 78)
    print("RELATORIO (para o analista validar):")
    print(f"  JSON: {json_path}")
    print(f"  CSV : {csv_path}")
    print(f"  Imagens: {cfgmod.caminho(cfg, cfg.paths.paginas)}")
    return resumo
