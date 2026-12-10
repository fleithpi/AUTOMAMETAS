import asyncio
import time
from datetime import datetime
from pathlib import Path

from src.config import settings
from src.extrator import processar_pdf_async
from src.consolidador import gerar_relatorio_excel


async def executar_auditoria():
    inicio = time.perf_counter()
    pasta_entrada = Path("entradas")
    pasta_saida = Path("saidas")
    pasta_entrada.mkdir(exist_ok=True)
    pasta_saida.mkdir(exist_ok=True)

    pdfs = sorted(pasta_entrada.rglob("*.pdf"))
    if not pdfs:
        print("Nenhum PDF encontrado em 'entradas/'.")
        return

    print(f"Encontrados {len(pdfs)} PDFs. Concorrência máxima: {settings.max_concurrency} workers.\n")

    semaforo = asyncio.Semaphore(settings.max_concurrency)
    hashes_vistos: set[str] = set()

    tarefas = [processar_pdf_async(pdf, semaforo, hashes_vistos) for pdf in pdfs]
    resultados = await asyncio.gather(*tarefas, return_exceptions=True)

    extracoes = []
    for pdf, res in zip(pdfs, resultados):
        if isinstance(res, Exception):
            # Sanitiza mensagem para nunca exibir detalhes sensíveis
            print(f"   [ERRO]      {pdf.name}: {type(res).__name__}")
        elif res is not None:
            extracoes.append(res)

    if not extracoes:
        print("\nNenhum dado válido extraído.")
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    arquivo_excel = pasta_saida / f"Auditoria_AutomaMetas_{timestamp}.xlsx"
    gerar_relatorio_excel(extracoes, str(arquivo_excel))

    duracao = time.perf_counter() - inicio
    print(f"\nConcluído em {duracao:.1f}s! Planilha salva em: {arquivo_excel}")


if __name__ == "__main__":
    asyncio.run(executar_auditoria())
