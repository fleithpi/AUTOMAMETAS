AutomaMetas — Auditoria Automatizada de Metas Assistenciais (CAF)

O AutomaMetas é uma ferramenta CLI desenvolvida em Python para automatizar a conferência e auditoria mensal das metas quantitativas do Contrato de Gestão do Município de Garopaba/SC junto ao Instituto Maria Schmitt (IMAS), apoiando os trabalhos da Comissão de Avaliação e Fiscalização (CAF).

O sistema realiza a leitura inteligente dos PDFs da prestação de contas (Boletim Consolidado, Ofícios de Oferta e relatórios extraídos dos sistemas CELK Saúde e Bitlab), cruza os dados informados com os comprovantes originais e gera uma planilha Excel consolidada pronta para emissão do parecer técnico.

Escopo de Auditoria (Metas Contratuais)

O pipeline audita as metas assistenciais mensais estabelecidas no instrumento contratual:

Atendimentos de Urgência e Emergência: Extraído do sistema CELK Saúde (UPA), filtrando estritamente o atendimento clínico geral de urgência e emergência e desconsiderando registros de classificação de risco.

Exames Laboratoriais: Consolidado a partir da capa mestre unificada do sistema Bitlab (Comprovação Laboratorial), com validação cruzada contra o arquivo analítico BPA (SIGTAP) e extração de absenteísmo via CELK Saúde nos pontos de coleta do Campo D'una e do Centro Histórico.

Ultrassonografia: Soma das agendas eletivas regulares e autorizações extras da Policlínica Municipal no CELK Saúde.

Eletrocardiograma (ECG): Soma das agendas eletivas da Policlínica Municipal com os atendimentos de emergência realizados na UPA.

Pequenas Cirurgias: Extraído do Resumo de Agendamentos da Policlínica Municipal no CELK Saúde.

Regras de Negócio e Prevenção de Dupla Contagem

Para evitar distorções comuns em prestações de contas hospitalares, o motor de consolidação (src/consolidador.py) aplica as seguintes travas:

Deduplicação por Hash Criptográfico: Como o mesmo ofício de disponibilização de agendas (OFICIO_ELETIVAS) costuma ser replicado dentro de múltiplas subpastas, o sistema calcula o hash binário de cada PDF localmente e processa apenas uma única instância.

Hierarquia Laboratorial (Sem Soma Indevida):

A Comprovação Laboratorial (Bitlab) atua como fonte mestre unificada.

O arquivo BPA é validado à parte para conferência financeira e detalhamento por procedimento SIGTAP, sem ser somado ao total geral.

Os relatórios do CELK Saúde dos pontos de coleta alimentam os indicadores de absenteísmo e permitem deduzir os pacientes oriundos da urgência.

Filtro de Escopo e Arquivos Extensos: Documentos fora do escopo das metas avaliadas (como relatórios de Radiologia / Optix PACS) e listagens nominais extensas de pacientes cobertas pela capa mestre são identificados localmente via pypdf e ignorados antes de qualquer chamada externa.

Segurança, LGPD e Boas Práticas

Proteção de Dados Sensíveis (LGPD): Listagens nominais de pacientes são bloqueadas na triagem local e nunca são enviadas para APIs externas. Os arquivos enviados via Google GenAI File API são excluídos imediatamente dos servidores após a extração (garantido via bloco finally).

Gestão Segura de Credenciais: A chave de API não fica armazenada no código-fonte. O módulo src/config.py prioriza o cofre criptografado do sistema operacional (Windows Credential Manager / Linux SecretService via keyring), com fallback seguro via pydantic-settings (SecretStr) em arquivo .env.

Processamento Paralelo e Resiliente: Utiliza asyncio com controle de concorrência (asyncio.Semaphore) e retentativas com backoff exponencial (tenacity), processando um lote mensal completo em poucos segundos.

Estrutura do Projeto

automametas/
├── entradas/              # Pasta de entrada (aceita subpastas organizadas por meta)
├── saidas/                # Planilhas Excel (.xlsx) geradas pela auditoria
├── src/
│   ├── __init__.py
│   ├── config.py          # Gestão segura de API Key (keyring + pydantic-settings)
│   ├── schema.py          # Modelos Pydantic para Structured Outputs
│   ├── extrator.py        # Triagem local (hash/pypdf) e extração assíncrona Gemini
│   └── consolidador.py    # Regras de negócio, batimento e exportação Excel
├── main.py                # Orquestrador CLI
├── requirements.txt       # Dependências do projeto
├── .gitignore             # Proteção contra commit de .env, entradas e saídas
└── README.md

Instalação e Configuração

Pré-requisitos

Interpretador Python atualizado (versão moderna compatível com tipagem nativa e asyncio).

Uma chave de API válida do Google Gemini.

Instalação das Dependências

python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt

Configuração da API Key (Recomendado: Cofre do Sistema)

Armazene sua chave no cofre nativo do sistema operacional executando o comando abaixo uma única vez:

python -c "import keyring; keyring.set_password('automametas', 'gemini_api_key', 'SUA_CHAVE_API_AQUI')"

(Opcional) Caso prefira utilizar arquivo .env local (certifique-se de que .env conste no .gitignore):

GEMINI_API_KEY="SUA_CHAVE_API_AQUI"
GEMINI_MODEL="gemini-flash-latest"

Como Executar

Coloque os arquivos PDF da prestação de contas do mês (incluindo o Boletim Consolidado, Ofícios e subpastas dos sistemas CELK e Bitlab) dentro da pasta entradas/.

Execute o script principal:

python main.py

Ao término da execução, abra a planilha consolidada gerada automaticamente na pasta saidas/.

Abas Geradas na Planilha Excel

Auditoria_Metas: Quadro comparativo entre Previsto, Ofertado (Boletim e Ofício), Realizado (Boletim), Total Comprovado (Anexos), Diferença, Percentual de Atingimento, Faltas e Status de Auditoria.

Arquivos_Lidos: Trilha de auditoria listando cada PDF processado, seu papel documental e o quantitativo extraído.

Detalhamento_BPA: Abertura por procedimento SIGTAP, quantidade e valor financeiro dos exames laboratoriais.

Justificativas_IMAS: Compilação das justificativas técnicas apresentadas no boletim para metas abaixo do esperado.
