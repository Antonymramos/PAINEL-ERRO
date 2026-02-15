# QUICK START GUIDE

## ⚡ Início Rápido (5 minutos)

### 1. Pré-requisitos

Certifique-se de ter instalado:
- ✅ Python 3.11+
- ✅ PostgreSQL 14+
- ✅ Redis
- ✅ FFmpeg
- ✅ Tesseract OCR

### 2. Instalação Automática

```powershell
# Execute o script de setup
.\setup.bat
```

Isso irá:
- Criar ambiente virtual
- Instalar dependências
- Instalar Playwright
- Criar arquivo .env
- Executar migrações

### 3. Configuração Rápida

Edite o arquivo `.env`:

```env
DB_NAME=basketball_analysis
DB_USER=postgres
DB_PASSWORD=SUA_SENHA_AQUI
DB_HOST=localhost
DB_PORT=5432

REDIS_HOST=localhost
REDIS_PORT=6379
```

### 4. Criar Superusuário

```powershell
# Ativar ambiente virtual
.\venv\Scripts\activate

# Criar superusuário
python manage.py createsuperuser
```

### 5. Iniciar Sistema

Opção A: Script Automático (Recomendado)
```powershell
.\start.bat
```

Opção B: Manual (4 terminais)

**Terminal 1 - Daphne:**
```powershell
.\venv\Scripts\activate
daphne -b 0.0.0.0 -p 8000 core.asgi:application
```

**Terminal 2 - Celery:**
```powershell
.\venv\Scripts\activate
celery -A core worker -l info
```

**Terminal 3 - Redis:**
```powershell
redis-server
```

**Terminal 4 - PostgreSQL:**
Deve estar rodando como serviço

### 6. Acessar

- 🏠 **Dashboard**: http://localhost:8000/
- 👤 **Admin**: http://localhost:8000/admin/
- 🔌 **API**: http://localhost:8000/api/

### 7. Testar API

```powershell
# Listar jogos
curl http://localhost:8000/api/games/

# Criar um jogo de teste via Admin
# Acesse http://localhost:8000/admin/models/game/add/

# Iniciar análise de um jogo
curl -X POST http://localhost:8000/api/games/1/start_analysis/ \
  -H "Content-Type: application/json" \
  -d "{\"stream_url\": \"https://example.com/stream\"}"
```

## 🔧 Troubleshooting Rápido

### Erro: "Couldn't import Django"
```powershell
.\venv\Scripts\activate
```

### Erro: "Database connection failed"
```powershell
# Verificar PostgreSQL
Get-Service postgresql*

# Iniciar se necessário
Start-Service postgresql-x64-14
```

### Erro: "Redis connection refused"
```powershell
# Iniciar Redis em um terminal separado
redis-server
```

### Erro: "Tesseract not found"
```powershell
# Adicionar ao .env:
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

## 📚 Próximos Passos

1. ✅ Ler o [README.md](README.md) completo
2. ✅ Configurar um jogo de teste no Admin
3. ✅ Testar a captura de stream
4. ✅ Ajustar configurações de OCR
5. ✅ Personalizar thresholds de delay

## 🎯 Uso Típico

```python
# 1. Criar jogo no Admin
# 2. Iniciar análise via API ou Admin
# 3. Abrir Dashboard
# 4. Assistir eventos em tempo real
# 5. Receber alertas de delay
```

## ⚠️ Importante

- O sistema não executa apostas
- Apenas analisa e alerta
- Use por sua conta e risco
- Configurações padrão são conservadoras

## 💡 Dicas

- Ajuste `STREAM_CAPTURE_FPS` para melhor performance
- Calibre `OCR_CONFIDENCE_THRESHOLD` por liga
- Configure `DELAY_THRESHOLD_MS` conforme necessidade
- Use Chrome DevTools para debug do WebSocket

## 🆘 Suporte

Para problemas, abra uma issue no repositório com:
- Descrição do erro
- Logs relevantes
- Configuração do ambiente
- Passos para reproduzir
