# Deploy do AIOps no Google Cloud Platform (GCP)

Este documento descreve como colocar o dashboard AIOps para rodar no GCP. O projeto já está preparado para uso de variáveis de ambiente e credenciais GCP; aqui estão as opções de deploy recomendadas.

## Pré-requisitos

- Conta no [Google Cloud Platform](https://cloud.google.com).
- `gcloud` CLI instalado e configurado (`gcloud auth login`, `gcloud config set project SEU_PROJETO`).
- (Opcional) Docker instalado para build de imagem.

---

## Opção 1: Cloud Run (recomendado para começar)

O Cloud Run executa o container em modo serverless e escala a zero.

### 1. Habilitar APIs

```bash
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com
```

### 2. Build e push da imagem no Artifact Registry

```bash
# Criar repositório (uma vez)
gcloud artifacts repositories create aiops --repository-format=docker --location=us-central1

# Configurar Docker para o Artifact Registry
gcloud auth configure-docker us-central1-docker.pkg.dev

# Na raiz do projeto Aiops/
docker build -t us-central1-docker.pkg.dev/SEU_PROJETO_ID/aiops/dashboard:latest .
docker push us-central1-docker.pkg.dev/SEU_PROJETO_ID/aiops/dashboard:latest
```

Substitua `SEU_PROJETO_ID` pelo ID do seu projeto GCP.

### 3. Deploy no Cloud Run

```bash
gcloud run deploy aiops-dashboard \
  --image us-central1-docker.pkg.dev/SEU_PROJETO_ID/aiops/dashboard:latest \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars "PORT=8050,LIVE_INTERVAL_MS=2000" \
  --port 8050
```

Se quiser usar variáveis do Secret Manager ou do .env, use `--set-env-vars` ou `--set-secrets` conforme a documentação do Cloud Run.

### 4. Acesso

Após o deploy, o Cloud Run exibirá a URL do serviço (ex.: `https://aiops-dashboard-xxxxx-uc.a.run.app`). A aplicação Dash escuta na porta 8050; o Cloud Run mapeia a porta automaticamente.

**Nota:** O Cloud Run pode encerrar a instância após período de inatividade. Para uso contínuo 24/7, considere GKE ou Compute Engine.

---

## Opção 2: Google Kubernetes Engine (GKE)

Para cargas mais estáveis e controle fino de recursos.

### 1. Criar cluster (exemplo mínimo)

```bash
gcloud container clusters create aiops-cluster \
  --zone us-central1-a \
  --num-nodes 1 \
  --machine-type e2-small
```

### 2. Build e push da imagem

Mesmo processo da Opção 1 (Artifact Registry).

### 3. Deploy no cluster

Crie um arquivo `k8s/deployment.yaml` (na raiz do projeto):

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: aiops-dashboard
spec:
  replicas: 1
  selector:
    matchLabels:
      app: aiops-dashboard
  template:
    metadata:
      labels:
        app: aiops-dashboard
    spec:
      containers:
        - name: dashboard
          image: us-central1-docker.pkg.dev/SEU_PROJETO_ID/aiops/dashboard:latest
          ports:
            - containerPort: 8050
          env:
            - name: PORT
              value: "8050"
            - name: LIVE_INTERVAL_MS
              value: "2000"
          resources:
            requests:
              memory: "256Mi"
              cpu: "250m"
            limits:
              memory: "512Mi"
              cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: aiops-dashboard
spec:
  selector:
    app: aiops-dashboard
  ports:
    - port: 80
      targetPort: 8050
  type: LoadBalancer
```

Aplique:

```bash
kubectl apply -f k8s/deployment.yaml
kubectl get svc aiops-dashboard   # anote o EXTERNAL-IP
```

Acesse via `http://EXTERNAL-IP`.

---

## Opção 3: Compute Engine (VM)

Para uma VM dedicada com Docker.

### 1. Criar VM com Docker

```bash
gcloud compute instances create-with-container aiops-vm \
  --zone=us-central1-a \
  --machine-type=e2-small \
  --container-image=us-central1-docker.pkg.dev/SEU_PROJETO_ID/aiops/dashboard:latest \
  --container-env=PORT=8050,LIVE_INTERVAL_MS=2000 \
  --tags=http-server
```

### 2. Abrir porta 8050 no firewall

```bash
gcloud compute firewall-rules create allow-aiops \
  --allow tcp:8050 \
  --target-tags http-server \
  --source-ranges 0.0.0.0/0
```

Acesse via `http://IP_DA_VM:8050`.

---

## Uso de credenciais GCP na aplicação

Quando você integrar o projeto com serviços GCP (ex.: Cloud Monitoring, Pub/Sub, BigQuery), use:

1. **Service Account**: crie uma conta de serviço no IAM com as permissões necessárias.
2. **Chave JSON**: baixe a chave e defina:
   - `GOOGLE_APPLICATION_CREDENTIALS=/caminho/para/chave.json`
   - Ou monte o arquivo no container e defina a variável no deploy.
3. No código, `config.py` já lê `GCP_PROJECT_ID` e `GOOGLE_APPLICATION_CREDENTIALS`; use-os ao instanciar clientes `google.cloud.*`.

Exemplo de variáveis no Cloud Run:

```bash
--set-env-vars "GCP_PROJECT_ID=seu-projeto,GOOGLE_APPLICATION_CREDENTIALS=/app/keys/gcp-key.json"
```

E monte o secret/volume com o JSON da chave no container conforme a documentação do Cloud Run (volumes montados ou Secret Manager).

---

## Resumo

| Opção        | Melhor para           | Custo aproximado   |
|-------------|------------------------|--------------------|
| Cloud Run   | Demo, tráfego variável | Pago por uso       |
| GKE         | Produção estável      | Cluster sempre ligado |
| Compute Engine | Controle total, 24/7 | VM sempre ligada   |

O projeto está preparado para rodar em qualquer uma dessas opções; basta fazer o build da imagem Docker, configurar as variáveis de ambiente e seguir os passos acima.
