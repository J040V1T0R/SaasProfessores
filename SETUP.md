# Guia de Setup — SaaS Professores

## Pré-requisitos
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado
- [ngrok](https://ngrok.com/) (para expor o backend em desenvolvimento)
- Conta [Supabase](https://supabase.com/) (gratuita)
- Chave da [API Anthropic (Claude)](https://console.anthropic.com/)

---

## 1. Supabase

1. Crie um projeto em https://app.supabase.com/
2. Vá em **SQL Editor** e cole o conteúdo de `supabase/migrations.sql` → clique **Run**
3. Vá em **Settings → API** e copie:
   - `Project URL` → `SUPABASE_URL`
   - `service_role` key → `SUPABASE_SERVICE_KEY`
4. Vá em **Storage** e crie dois buckets públicos:
   - `slides`
   - `templates`

---

## 2. Variáveis de ambiente

```bash
cp .env.example .env
```

Edite o `.env` e preencha:
- `ANTHROPIC_API_KEY` — obtida em https://console.anthropic.com/
- `SUPABASE_URL` e `SUPABASE_SERVICE_KEY` — do passo anterior
- `EVOLUTION_API_KEY` — crie uma chave segura aleatória (ex: use `openssl rand -hex 32`)
- `APP_SECRET_KEY` — outra chave aleatória segura

---

## 3. Subir os serviços com Docker

```bash
docker-compose up -d
```

Isso sobe:
- **Evolution API** em `http://localhost:8080`
- **Redis** em `localhost:6379`
- **Backend FastAPI** em `http://localhost:8000`
- **Celery Worker** (background)

Verifique se está tudo OK:
```bash
curl http://localhost:8000/health
# {"status": "ok", "env": "development"}
```

---

## 4. Configurar a instância WhatsApp (Evolution API)

### 4.1 Criar a instância

```bash
curl -X POST http://localhost:8080/instance/create \
  -H "apikey: SUA_EVOLUTION_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "instanceName": "saas-professores",
    "qrcode": true,
    "integration": "WHATSAPP-BAILEYS"
  }'
```

### 4.2 Conectar via QR Code

```bash
curl http://localhost:8080/instance/connect/saas-professores \
  -H "apikey: SUA_EVOLUTION_API_KEY"
```

Abra o link retornado no browser para ver o QR Code.
No celular, abra o WhatsApp → **Dispositivos Conectados** → **Conectar dispositivo** → escaneie o QR.

### 4.3 Configurar webhook

Primeiro, exponha o backend com ngrok:
```bash
ngrok http 8000
```
Copie a URL HTTPS gerada (ex: `https://abc123.ngrok.io`) e cole no `.env`:
```
WEBHOOK_BASE_URL=https://abc123.ngrok.io
```

Configure o webhook na instância:
```bash
curl -X POST http://localhost:8080/webhook/set/saas-professores \
  -H "apikey: SUA_EVOLUTION_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://abc123.ngrok.io/api/webhook/evolution",
    "webhook_by_events": false,
    "webhook_base64": false,
    "events": ["MESSAGES_UPSERT"]
  }'
```

---

## 5. Testar

Mande uma mensagem para o número conectado pelo WhatsApp e o bot deve responder!

Você também pode testar a geração de slides diretamente:

```bash
curl -X POST http://localhost:8000/api/slides/preview-structure \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "teste",
    "topic": "Frações",
    "level": "5 ano do Ensino Fundamental",
    "slides_count": 8,
    "colors": "azul e branco"
  }'
```

---

## 6. Deploy no Railway (produção)

1. Crie uma conta em https://railway.app/
2. Crie um novo projeto → **Deploy from GitHub**
3. Adicione as variáveis de ambiente (as mesmas do `.env`)
4. Configure o `WEBHOOK_BASE_URL` com o domínio do Railway
5. Repita o passo 4 (configurar webhook) com a URL de produção

---

## Estrutura de arquivos

```
SaasProfessores/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entry point
│   │   ├── routers/
│   │   │   ├── webhook.py           # Recebe mensagens WhatsApp
│   │   │   ├── slides.py            # API de slides (testes/dashboard)
│   │   │   └── users.py             # Gestão de usuários
│   │   ├── services/
│   │   │   ├── conversation.py      # Máquina de estados (fluxo da conversa)
│   │   │   ├── ai_service.py        # Claude API
│   │   │   ├── slide_service.py     # python-pptx
│   │   │   ├── whatsapp_service.py  # Evolution API client
│   │   │   └── storage_service.py   # Supabase Storage
│   │   ├── models/                  # Pydantic models
│   │   ├── tasks/                   # Celery tasks (geração assíncrona)
│   │   └── core/                    # Config, database
│   ├── requirements.txt
│   └── Dockerfile
├── supabase/
│   └── migrations.sql               # Execute no Supabase SQL Editor
├── docker-compose.yml
├── .env.example
└── SETUP.md                         # Este arquivo
```
