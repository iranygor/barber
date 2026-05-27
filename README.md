# ✂️ Barber — Agente de Mensagens WhatsApp

Sistema de envio automático de mensagens WhatsApp para barbearia, integrado com a **Evolution API**.

## 🚀 Funcionalidades

- **Cadastro de clientes** com nome, telefone, e-mail e aniversário
- **Gestão de agendamentos** com status (agendado, confirmado, cancelado, concluído)
- **Lembretes automáticos** via WhatsApp:
  - 24h antes do agendamento
  - 1h antes do agendamento
- **Envio manual** para um cliente específico
- **Broadcast** (mensagem em massa) para múltiplos clientes
- **Log completo** de todas as mensagens enviadas
- **Verificação de status** da conexão WhatsApp

---

## ⚙️ Configuração

### 1. Clone o repositório e crie o `.env`

```bash
cp .env.example .env
```

Edite o `.env` com suas configurações:

```env
EVOLUTION_API_URL=http://localhost:8080   # URL da sua Evolution API
EVOLUTION_API_KEY=sua_api_key_aqui
EVOLUTION_INSTANCE=barber                 # Nome da instância no Evolution

REMINDER_HOURS_BEFORE=24                  # Lembrete 24h antes
REMINDER_HOURS_BEFORE_2=1                 # Lembrete 1h antes (0 para desativar)
```

### 2. Rodar com Docker

```bash
docker-compose up -d
```

### 3. Rodar localmente

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

---

## 📚 Documentação da API

Após iniciar, acesse: **http://localhost:8000/docs**

### Endpoints principais

| Método | Rota | Descrição |
|--------|------|-----------|
| `GET` | `/customers` | Listar clientes |
| `POST` | `/customers` | Cadastrar cliente |
| `GET` | `/appointments` | Listar agendamentos |
| `POST` | `/appointments` | Criar agendamento |
| `POST` | `/messages/send` | Enviar mensagem para um cliente |
| `POST` | `/messages/broadcast` | Enviar para múltiplos clientes |
| `POST` | `/messages/appointments/{id}/remind` | Forçar envio de lembrete |
| `GET` | `/messages/logs` | Histórico de mensagens |
| `GET` | `/messages/status/whatsapp` | Status da conexão WhatsApp |

---

## 🔄 Como funciona o agente de lembretes

O scheduler verifica os agendamentos **a cada 5 minutos** e, dentro da janela correta de tempo, envia automaticamente as mensagens. Uma vez enviado, o lembrete é marcado para não ser reenviado.

```
Agendamento criado
       ↓
[Scheduler a cada 5min]
       ↓
Está entre 24h e 23h antes? → Envia lembrete 24h ✅
Está entre 1h e 0h antes?   → Envia lembrete 1h  ✅
```

---

## 🧱 Estrutura do projeto

```
barber/
├── app/
│   ├── main.py              # Entrypoint FastAPI
│   ├── config.py            # Configurações via .env
│   ├── database.py          # SQLAlchemy setup
│   ├── models/              # Modelos do banco de dados
│   ├── schemas/             # Schemas Pydantic
│   ├── routers/             # Endpoints da API
│   ├── services/
│   │   ├── whatsapp.py      # Integração Evolution API
│   │   ├── reminder.py      # Lógica de lembretes
│   │   └── scheduler.py     # APScheduler (5min)
│   └── agent/
│       └── messaging_agent.py  # Agente de mensagens
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```
