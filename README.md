# AutomaMetas

Ferramenta de auditoria automatizada para extração, triagem e consolidação de indicadores assistenciais em arquivos PDF, projetada para apoiar a fiscalização de contratos de gestão em saúde.

## Visão Geral

O **AutomaMetas** processa lotes de relatórios mensais de produção médica, ofícios de oferta de vagas e comprovantes de faturamento, cruzando os dados extraídos por meio de inteligência artificial estruturada e gerando uma planilha Excel consolidada pronta para análise.

## Principais Funcionalidades

- **Processamento Paralelo Controlado:** Leitura simultânea de múltiplos arquivos PDF utilizando execução assíncrona com controle de concorrência e retentativas automáticas em caso de oscilação de rede.
- **Deduplicação Binária Local:** Cálculo de assinatura criptográfica antes do envio para a nuvem, evitando o reprocessamento de cópias idênticas espalhadas em subpastas.
- **Proteção de Dados e Privacidade (LGPD):**
  - Triagem local prévia que identifica e descarta listagens nominais extensas de pacientes e relatórios fora do escopo antes mesmo de saírem da máquina local.
  - Exclusão imediata e garantida dos arquivos temporários nos servidores remotos logo após a leitura.
- **Gestão Segura de Credenciais:** Suporte nativo ao cofre de credenciais criptografado do sistema operacional (Windows Credential Manager / Linux SecretService), com alternativa via variáveis de ambiente isoladas.
- **Saída Estruturada em Excel:** Geração automática de pasta de trabalho contendo resumo executivo por indicador, cruzamento entre oferta e produção realizada e trilha de auditoria por arquivo processado.

## Escopo de Indicadores Auditados

O motor de extração classifica e separa automaticamente os documentos pertinentes aos seguintes grupos assistenciais:

- **Atendimentos de Urgência e Emergência:** Clínica médica geral em pronto atendimento (excluindo registros apenas de classificação de risco).
- **Exames Laboratoriais:** Produção faturada, requisições e oferta disponibilizada.
- **Ultrassonografia:** Agendas regulares e autorizações complementares.
- **Eletrocardiograma:** Atendimentos ambulatoriais eletivos e de emergência.
- **Pequenas Cirurgias:** Procedimentos ambulatoriais realizados.

Documentos referentes a exames de imagem fora deste escopo (como radiologia convencional e sistemas PACS) são filtrados localmente e ignorados.

## Estrutura do Projeto

```text
automametas/
├── entradas/           # Pasta onde os PDFs mensais devem ser colocados
├── saidas/             # Pasta onde as planilhas consolidadas são geradas
├── src/
│   ├── config.py       # Carregamento seguro da chave de API e parâmetros
│   ├── schema.py       # Modelos de validação estruturada dos dados extraídos
│   ├── extrator.py     # Triagem local LGPD, deduplicação e chamadas assíncronas
│   └── consolidador.py # Cruzamento de regras e geração do arquivo Excel
├── main.py             # Ponto de entrada e orquestrador da execução
├── requirements.txt    # Dependências do projeto
└── .gitignore          # Proteção contra envio de dados sensíveis e credenciais
```

## Requisitos e Instalação

Certifique-se de ter o Python instalado em seu ambiente.

Clone o repositório e instale as dependências:

```bash
git clone [https://github.com/seu-usuario/automametas.git](https://github.com/seu-usuario/automametas.git)
cd automametas
python -m venv .venv
```

Ative o ambiente virtual:

- **Windows:**
  ```bash
  .venv\Scripts\activate
  ```
- **Linux / macOS:**
  ```bash
  source .venv/bin/activate
  ```

Instale os pacotes necessários:

```bash
pip install -r requirements.txt
```

## Configuração da Chave de API

Para evitar exposição de segredos em código-fonte ou arquivos de texto, recomenda-se armazenar a chave diretamente no cofre nativo do sistema operacional:

```bash
python -c "import keyring; keyring.set_password('automametas', 'gemini_api_key', 'SUA_CHAVE_AQUI')"
```

Alternativamente, você pode definir a variável `GEMINI_API_KEY` em um arquivo `.env` na raiz do projeto (certifique-se de mantê-lo listado no `.gitignore`).

## Como Usar

1. Coloque os relatórios PDF do período desejado dentro da pasta `entradas/` (subpastas são varridas automaticamente).
2. Execute o orquestrador principal:
   ```bash
   python main.py
   ```
3. Acompanhe o log de triagem e leitura no terminal.
4. Ao finalizar, abra a planilha gerada dentro da pasta `saidas/`.

## Boas Práticas de Segurança

- Nunca adicione arquivos das pastas `entradas/` ou `saidas/` ao controle de versão, pois contêm documentos administrativos e dados institucionais.
- Mantenha o arquivo `.env` fora do repositório remoto.
