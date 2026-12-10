import asyncio
import hashlib
from pathlib import Path
from pypdf import PdfReader
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from src.config import settings
from src.schema import ExtracaoDocumento

# Cliente assíncrono oficial do google-genai
_client = genai.Client(api_key=settings.obter_api_key())

PROMPT_AUDITORIA = """
Você é um auditor técnico da Comissão de Avaliação e Fiscalização (CAF) do Contrato de Gestão 093/2025 (Garopaba/SC).
Extraia os dados do PDF seguindo rigorosamente estas regras:

1. ESCOPO DAS 5 METAS (Ignore Radiologia/Raio-X):
   - '1. Atendimentos Urgência/Emergência' (CELK código 118594 - UE ATENDIMENTO CLÍNICO GERAL. NÃO confundir com 171180 Classificação de Risco).
   - '2. Exames Laboratoriais'
   - '3. Ultrassonografia' (Grupo Ultrassonografia 178531 e Autorização Extra 15780215).
   - '4. Eletrocardiograma' (Eletivo 176886 e Emergência UPA 170192).
   - '5. Pequenas Cirurgias' (código 371691).
   - Qualquer outro serviço (ex: Radiografia/Raio-X, Optix PACS) -> 'Outro (Não faz parte das 5 metas)'.

2. CLASSIFICAÇÃO DO DOCUMENTO:
   - 'boletim_consolidado': Relatório Assistencial Mensal do IMAS (Tabelas 01, 03 e seção 2.2).
   - 'oficio_oferta': Ofício de Disponibilização das Agendas Eletivas. Use os totais gerais de cada seção (Ultrassonografia = 1000; Laboratoriais = 39347; ECG = 865; Pequenas Cirurgias = 126).
   - 'comprovacao_mestre_unificada': Capa de faturamento Bitlab ('Comprovação Laboratorial'). Capture 'Quantidade Exames', 'Qtdade Requisições' e 'Total a Pagar'.
   - 'detalhamento_bpa': Relatório 'B.P.A' com lista de códigos SIGTAP e subtotais por página. Capture o 'Total' geral da última página e os itens.
   - 'producao_celk_eletivo': Relatório CELK 'Resumo dos Agendamentos'. Use estritamente 'Atendidos' do 'Total Geral' e 'Faltas'.
   - 'producao_celk_emergencia': Relatório CELK 'Relação Atendimentos' (UPA 24H). Extraia o 'Total geral' da última página.
   - 'declaracao_atestado': Declarações de veracidade sem tabela numérica nova.
"""


def inspecionar_pdf_local(caminho_pdf: Path) -> tuple[int, str, str]:
    """Lê metadados, hash SHA-256 e texto da 1ª página localmente antes de gastar API."""
    sha256 = hashlib.sha256(caminho_pdf.read_bytes()).hexdigest()[:12]
    try:
        reader = PdfReader(str(caminho_pdf))
        num_paginas = len(reader.pages)
        texto_p1 = (reader.pages[0].extract_text() or "").upper()
        return num_paginas, texto_p1, sha256
    except Exception:
        return 0, "", sha256


def deve_pular_arquivo(caminho_pdf: Path, num_paginas: int, texto_p1: str) -> str | None:
    """Filtro local de segurança (LGPD) e economia de tokens."""
    nome_upper = caminho_pdf.name.upper()

    # 1. Ignora Radiologia / Optix PACS (fora das 5 metas avaliadas e contém nomes de pacientes)
    termos_fora_escopo = ("OPTIX", "RADIOGRAFIA", "RAIO-X", "RAIO X")
    if any(t in nome_upper or t in texto_p1 for t in termos_fora_escopo):
        return "Fora do escopo das 5 metas (Radiologia/PACS)"

    # 2. Ignora listagens nominais extensas (ex: 978 págs laboratório) cobertas pela capa mestre
    if num_paginas > 35 and ("PACIENTE" in nome_upper or "RELACAO" in nome_upper):
        return f"Listagem nominal extensa ({num_paginas} págs) coberta pela capa mestre"

    return None


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=2, max=15),
    retry=retry_if_exception_type(Exception),
    reraise=True,
)
async def _chamar_gemini_com_retry(arquivo_api) -> ExtracaoDocumento:
    response = await _client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=[arquivo_api, PROMPT_AUDITORIA],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExtracaoDocumento,
            temperature=0.0,
        ),
    )
    return ExtracaoDocumento.model_validate_json(response.text)


async def processar_pdf_async(
    caminho_pdf: Path,
    semaforo: asyncio.Semaphore,
    hashes_vistos: set[str],
) -> ExtracaoDocumento | None:
    num_paginas, texto_p1, sha256 = await asyncio.to_thread(inspecionar_pdf_local, caminho_pdf)

    # 1. Deduplicação binária instantânea (evita processar 'Cópia de OFICIO_ELETIVAS...' 4 vezes!)
    if sha256 in hashes_vistos:
        print(f"   [DUPLICADO] {caminho_pdf.name} (mesmo hash {sha256} já processado)")
        return None
    hashes_vistos.add(sha256)

    # 2. Triagem local (LGPD + escopo)
    motivo_pulo = deve_pular_arquivo(caminho_pdf, num_paginas, texto_p1)
    if motivo_pulo:
        print(f"   [IGNORADO]  {caminho_pdf.name} -> {motivo_pulo}")
        return None

    # 3. Processamento paralelo controlado na API com remoção imediata após leitura
    async with semaforo:
        print(f"   [LENDO]     {caminho_pdf.name} ({num_paginas} págs)...")
        arquivo_api = await _client.aio.files.upload(file=caminho_pdf)
        try:
            dados = await _chamar_gemini_com_retry(arquivo_api)
            dados.arquivo_origem = caminho_pdf.name
            return dados
        finally:
            # Garante exclusão do PDF dos servidores do Google mesmo se ocorrer erro
            await _client.aio.files.delete(name=arquivo_api.name)
