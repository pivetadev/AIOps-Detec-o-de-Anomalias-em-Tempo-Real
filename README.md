# AIOps — Detecção de Anomalias em Tempo Real

Projeto profissional de **AIOps** (Artificial Intelligence for IT Operations) com dashboard em tempo real, múltiplos segmentos (Fraude, Infraestrutura, Aplicação) e ambiente preparado para deploy no **Google Cloud Platform (GCP)**.

## Funcionalidades

- **Dashboard Dash/Plotly** com UI/UX moderna (tema escuro, cards de KPIs, gráficos por segmento).
- **Três segmentos** com dados simulados e detecção de anomalias:
  - **Fraude**: transações, risk score, valor em R$; anomalias por Isolation Forest + regra de risco alto.
  - **Infraestrutura (GCE)**: CPU, memória, latência; anomalias por Isolation Forest.
  - **Aplicação**: RPS, taxa de erro, latência P99; anomalias por Isolation Forest.
- **Atualização em tempo real** (intervalo configurável) com janela deslizante.
- **Motor de detecção**: Isolation Forest (scikit-learn) por segmento, com parâmetro de contaminação configurável.
- **Execução em Docker** e variáveis de ambiente para preparação GCP.

## Pré-requisitos

- **Docker** e **Docker Compose** (recomendado), ou
- **Python 3.10+** com `pip`.

## Execução com Docker

```bash
# Build e subir o serviço
docker-compose up --build

# Acesso ao dashboard
# http://localhost:8050
```

O dashboard estará disponível em **http://localhost:8050**. Troque o segmento pelo dropdown no header para visualizar Fraude, Infraestrutura ou Aplicação.

## Execução local (sem Docker)

```bash
# Na raiz do projeto
pip install -r requirements.txt

# Com PYTHONPATH para imports a partir de src/
# Windows (PowerShell):
$env:PYTHONPATH = "src"; python src/dashboard.py

# Linux/macOS:
PYTHONPATH=src python src/dashboard.py
```

Ou, a partir da pasta `src`:

```bash
cd src
pip install -r ../requirements.txt
python dashboard.py
```

Acesse **http://localhost:8050**.

## Variáveis de ambiente

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `PORT` | Porta HTTP do dashboard | `8050` |
| `HOST` | Host de binding | `0.0.0.0` |
| `LIVE_INTERVAL_MS` | Intervalo de atualização (ms) | `2000` |
| `WINDOW_SIZE` | Tamanho da janela deslizante | `300` |
| `CONTAMINATION` | Contaminação do Isolation Forest | `0.05` |
| `GCP_PROJECT_ID` | ID do projeto GCP (para uso futuro) | — |
| `GCP_REGION` | Região GCP | `us-central1` |
| `GOOGLE_APPLICATION_CREDENTIALS` | Caminho do JSON de credenciais GCP | — |

Consulte `.env.example` para um modelo. Para deploy no GCP, veja **docs/DEPLOY_GCP.md**.

## Estrutura do projeto

```
Aiops/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── README.md
├── docs/
│   └── DEPLOY_GCP.md
└── src/
    ├── config.py       # Configuração e variáveis GCP-ready
    ├── data_loader.py  # Geradores de dados fake por segmento
    ├── detector.py     # Detecção de anomalias (Isolation Forest)
    └── dashboard.py    # Aplicação Dash
```

## Dados e modelo

- Os dados são **simulados** (fake) para demonstração: cada segmento tem um gerador que injeta anomalias no final da série para efeito de “tempo real”.
- O modelo utilizado é **Isolation Forest** (scikit-learn), aplicado às métricas numéricas de cada segmento. No segmento Fraude, há ainda uma regra de negócio (risk score > 75 considerado anomalia).

## Deploy no GCP

O código está preparado para rodar no GCP: variáveis de ambiente e `config.py` já leem `GCP_PROJECT_ID`, `GCP_REGION` e `GOOGLE_APPLICATION_CREDENTIALS`. Para instruções passo a passo (Cloud Run, GKE ou VM), consulte **docs/DEPLOY_GCP.md**.

