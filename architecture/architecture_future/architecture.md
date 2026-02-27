#  Arquitetura de Referência: AIOps no Google Cloud Platform (GCP)

Bem-vindo à documentação da nossa arquitetura de AIOps (Inteligência Artificial para Operações de TI). O objetivo deste material é servir como um guia de estudo para entender como construir um pipeline de detecção de anomalias em tempo real, resiliente e escalável no GCP.

O diagrama abaixo ilustra a jornada completa do dado: desde sua origem até a geração de alertas, dashboards e ações automáticas de remediação.



##  Entendendo o Fluxo de Dados (Step-by-Step)

Para facilitar o aprendizado, vamos dividir a arquitetura em suas camadas lógicas, movendo-nos da esquerda para a direita no diagrama.

### 1. Fontes de Dados (Data Sources)
Um sistema de AIOps precisa de contexto completo para ser eficaz. A arquitetura ingere três categorias de dados:
* **Application Logs:** Registros transacionais e de erro gerados pelo código da aplicação.
* **Infrastructure Metrics:** Sinais vitais (CPU, Memória, Latência) vindos de Máquinas Virtuais (VMs), clusters Kubernetes (GKE) e instâncias Serverless (Cloud Run).
* **Business Transactions:** Dados voltados para o negócio, vitais para a detecção de fraudes financeiras.

### 2. Camada de Ingestão (Ingestion Layer)
Nesta etapa, utilizamos o **Google Cloud Pub/Sub** como nosso *message broker*. 
Ao usar tópicos separados (`app-logs-topic`, `infra-metrics-topic`, `fraud-events-topic`), nós desacoplamos os sistemas que geram os dados dos sistemas que os processam. Se houver um pico repentino de requisições, o Pub/Sub retém as mensagens com segurança, impedindo que o restante do pipeline seja sobrecarregado.

### 3. Camada de Processamento (Processing Layer)
Aqui os dados brutos são limpos, normalizados e enriquecidos (*Feature Engineering*) para que os modelos de IA possam entendê-los. A arquitetura propõe dois caminhos paralelos que geram os fluxos limpos (`Cleaned Streams`):
* **Cloud Dataflow:** Um serviço totalmente gerenciado baseado no Apache Beam, ideal para processamento em streaming de altíssima volumetria sem a necessidade de gerenciar infraestrutura subjacente.
* **GKE Cluster (Custom Streaming Service):** Utilizado quando há necessidade de lógicas muito específicas de janelas de tempo (*sliding windows*) ou uso de bibliotecas customizadas que exigem controle fino sobre os containers de processamento.

### 4. Serviços de Detecção de Anomalias (Anomaly Detection Services)
O núcleo inteligente da operação. Os fluxos de dados limpos chegam a microserviços dedicados a encontrar padrões anormais.
* **Modelos de ML:** Aplicamos algoritmos como o **Isolation Forest**, que são excelentes para isolar comportamentos atípicos em dados de séries temporais referentes à Infraestrutura, Aplicação ou Fraude.
* **Hospedagem (Cloud Run vs GKE):** O **Cloud Run** hospeda os serviços de inferência rápida com escalonamento automático a zero (Serverless). Já o cluster **GKE** é mantido para modelos mais pesados e persistentes.
* **Saída:** Os eventos classificados geram um fluxo de saída com as anomalias detectadas (`Anomalies Output`).

### 5. Camada de Armazenamento (Storage Layer)
Os resultados são roteados e armazenados com base no seu formato e uso futuro:
* **BigQuery (Dados Estruturados):** Funciona como o Data Warehouse. Armazena os eventos brutos, os eventos enriquecidos e o histórico de anomalias (`Historical & Aggregate Data`). É aqui que consultas analíticas pesadas são feitas para entender tendências a longo prazo.
* **Cloud Storage (Dados Não Estruturados):** Nosso Data Lake. Guarda os artefatos dos modelos de IA já treinados (`.pkl`, `.joblib`) e exportações de dados em lote (`Batch Exports`).

### 6. Camada de Apresentação (Serving Layer)
* **AIOps Dashboard:** Uma interface visual interativa (construída com **Dash/Plotly**) e hospedada no **Cloud Run**.
* **Alimentação Dupla:** Para máxima eficiência, o dashboard consome *dados históricos e agregados* diretamente do BigQuery e assina um tópico do Pub/Sub (`Anomalies Pub/Sub topic`) para receber *atualizações em tempo quase real* (`Near Real-time Updates`).

### 7. Observabilidade e Automação (Observability & Alerting)
O verdadeiro valor do AIOps não é apenas visualizar o problema, mas agir sobre ele rapidamente:
* **Monitoramento Base:** **Cloud Monitoring**, **Cloud Logging** e **Cloud Trace** garantem que o próprio pipeline de dados está saudável e rastreável.
* **Alertas e ChatOps:** Quando uma anomalia é detectada, alertas são disparados por e-mail ou roteados para plataformas de comunicação corporativa (Slack / Google Chat).
* **Auto-remediação (Auto-remediation):** A evolução final e mais avançada da arquitetura. Alertas críticos engatilham **Cloud Functions** ou instâncias do **Cloud Run** que executam scripts para corrigir o problema automaticamente, como reiniciar um serviço ou escalar recursos de infraestrutura.

### 8. Segurança e CI/CD Integrados
* **Segurança:** Todo o acesso à arquitetura é regido pelo **IAM** (Identity and Access Management). Credenciais de banco de dados e chaves de API são gerenciadas com segurança pelo **Secret Manager**.
* **CI/CD Pipeline (Opcional):** O código-fonte hospedado no **GitHub** dispara o **Cloud Build**, que constrói as imagens Docker, as armazena no **Artifact Registry** e realiza o *deployment* contínuo nos ambientes de processamento e detecção.