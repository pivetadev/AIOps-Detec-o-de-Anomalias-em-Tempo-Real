#  Arquitetura do Projeto: MVP e Ambiente de Desenvolvimento

Este diagrama detalha a arquitetura atual da aplicação de AIOps. O sistema foi desenhado para ser autocontido, facilitando o desenvolvimento local via containers e permitindo um deploy simplificado (e opcional) em ambientes serverless na nuvem.

## 1. Interação do Usuário (User)
O ponto de entrada da aplicação. O usuário acessa o dashboard interativo através de um navegador web padrão, conectando-se ao endereço `http://localhost:8050` (quando rodando localmente) ou através da URL pública gerada após o deploy na nuvem.

## 2. Ambiente de Desenvolvimento Local (Local Dev Environment)
Para garantir consistência e evitar o problema de "na minha máquina funciona", o ambiente de desenvolvimento é orquestrado pelo **Docker Compose**.

* **Máquina Hospedeira (Host Machine):** O notebook ou desktop do desenvolvedor.
* **Docker Engine:** Gerencia a execução do container isolado da aplicação (`aiops-dashboard Container`).
* **Mapeamento de Portas:** A porta `8050` do container é exposta e mapeada para a porta `8050` da máquina hospedeira, permitindo o acesso via navegador.
* **Mapeamento de Volumes (Hot Reload):** O diretório local `./src` é montado como `/app/src` dentro do container. Isso significa que qualquer alteração feita no código-fonte reflete imediatamente na aplicação em execução, sem necessidade de reconstruir a imagem Docker a todo momento.

### 2.1. Componentes Internos da Aplicação (Application Internals)
Dentro do container, a aplicação modulariza suas responsabilidades em quatro scripts principais:
* **`dashboard.py` (Dash/Flask Web App):** O servidor web e a interface gráfica. Gerencia o roteamento e a renderização dos componentes visuais (gráficos, cards).
* **`data_loader.py` (Data Generators):** Como ainda não estamos conectados a fontes de streaming reais, este módulo atua gerando dados sintéticos contínuos para os cenários de Fraude, Infraestrutura e Aplicação.
* **`detector.py` (Anomaly Detection Engine):** O motor de inteligência artificial. Contém a lógica do modelo **Isolation Forest**, que recebe os dados do `data_loader`, analisa os padrões e sinaliza os *outliers* (anomalias).
* **`config.py` e `.env` (Config/Env Handling):** Centraliza a gestão de variáveis de ambiente, garantindo que o código se adapte sem modificações dependendo de onde está rodando.

## 3. Deploy Opcional na Nuvem (Optional Cloud Run Deployment)
A arquitetura atual já está pronta para a nuvem (*cloud-ready*). O mesmo container construído para o ambiente local pode ser implantado diretamente no **Google Cloud Run**.

* **Isolamento de Infraestrutura:** O Cloud Run recebe a imagem Docker (`aiops-dashboard Container`) e gerencia a infraestrutura, escalando automaticamente de acordo com o tráfego da internet.
* **Injeção de Variáveis:** O comportamento do container na nuvem é modificado injetando variáveis de ambiente diretamente pelas configurações do Cloud Run, como a porta de exposição (`PORT`) e o tempo de atualização dos gráficos (`LIVE_INTERVAL_MS`), substituindo o arquivo `.env` local.