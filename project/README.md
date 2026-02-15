# Basketball Analysis System

Sistema completo de análise de transmissões de basquete ao vivo com detecção automática de pontos e identificação de atrasos em mercados.

## 🎯 Funcionalidades

- ✅ Análise de transmissões ao vivo (NBA, EuroLeague, WNBA)
- ✅ Detecção automática de pontos via OCR
- ✅ Identificação de atrasos em mercados
- ✅ Alertas em tempo real via WebSocket
- ✅ Painel de controle estilo trading
- ✅ API REST completa
- ✅ Suporte a múltiplos jogos simultâneos

## 🔧 Stack Tecnológica

### Back-end
- Python 3.11+
- Django 4.2
- Django REST Framework
- Django Channels (WebSocket)
- PostgreSQL
- Redis
- Celery

### Captura e Análise
- Playwright (navegação)
- FFmpeg (captura de vídeo)
- OpenCV (processamento de imagem)
- Tesseract OCR (leitura de placar)

### Front-end
- Django Templates
- Tailwind CSS
- HTMX
- JavaScript (WebSocket)

## 📦 Instalação

### 1. Requisitos do Sistema

- Python 3.11 ou superior
- PostgreSQL 14+
- Redis 7+
- FFmpeg
- Tesseract OCR

#### Windows

```powershell
# Instalar PostgreSQL
# Baixar de: https://www.postgresql.org/download/windows/

# Instalar Redis
# Baixar de: https://github.com/microsoftarchive/redis/releases

# Instalar FFmpeg
choco install ffmpeg

# Instalar Tesseract OCR
# Baixar de: https://github.com/UB-Mannheim/tesseract/wiki
```

### 2. Configurar Ambiente Python

```powershell
# Criar ambiente virtual
python -m venv venv

# Ativar ambiente virtual
.\venv\Scripts\Activate

# Instalar dependências
pip install -r requirements.txt

# Instalar Playwright browsers
playwright install chromium
```

### 3. Configurar Banco de Dados

```sql
-- Criar banco de dados PostgreSQL
CREATE DATABASE basketball_analysis;
CREATE USER basketball_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE basketball_analysis TO basketball_user;
```

### 4. Configurar Variáveis de Ambiente

```powershell
# Copiar arquivo de exemplo
copy .env.example .env

# Editar .env com suas configurações
notepad .env
```

### 5. Executar Migrações

```powershell
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

### 6. Coletar Arquivos Estáticos

```powershell
python manage.py collectstatic --noinput
```

## 🚀 Execução

### Modo Desenvolvimento

Você precisa executar 4 processos em terminais separados:

#### Terminal 1: Django/Daphne (WebSocket Server)

```powershell
daphne -b 0.0.0.0 -p 8000 core.asgi:application
```

#### Terminal 2: Celery Worker

```powershell
celery -A core worker -l info
```

#### Terminal 3: Redis

```powershell
redis-server
```

#### Terminal 4: PostgreSQL

Certifique-se de que o PostgreSQL está rodando como serviço.

### Acessar o Sistema

- **Dashboard**: http://localhost:8000/
- **Admin**: http://localhost:8000/admin/
- **API**: http://localhost:8000/api/

## 📡 API Endpoints

### Games

- `GET /api/games/` - Listar jogos
- `GET /api/games/{id}/` - Detalhes do jogo
- `POST /api/games/{id}/start_analysis/` - Iniciar análise
- `POST /api/games/{id}/stop_analysis/` - Parar análise
- `GET /api/games/{id}/summary/` - Resumo completo

### Events

- `GET /api/events/` - Listar eventos
- `GET /api/events/{id}/` - Detalhes do evento

### Alerts

- `GET /api/alerts/` - Listar alertas
- `GET /api/alerts/{id}/` - Detalhes do alerta
- `POST /api/alerts/{id}/acknowledge/` - Confirmar alerta
- `POST /api/alerts/{id}/dismiss/` - Descartar alerta

## 🔌 WebSocket

### Conectar ao jogo

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/game/{game_id}/');

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log(data);
};
```

### Tipos de mensagens

- `SCORE_UPDATE` - Atualização de placar
- `MARKET_DELAY` - Alerta de atraso
- `ANALYSIS_UPDATE` - Atualização de análise

## 📊 Estrutura do Projeto

```
project/
├── core/              # Configuração Django
├── models/            # Modelos de dados
├── ingestion/         # Captura de stream
├── vision/            # OCR e análise de imagem
├── events/            # Detecção de eventos
├── state/             # Gerenciamento de estado
├── analysis/          # Análise e previsões
├── delay/             # Detecção de atrasos
├── alerts/            # Sistema de alertas
├── api/               # API REST
├── templates/         # Templates HTML
└── static/            # CSS, JS, sons
```

## ⚙️ Configurações Importantes

### settings.py

```python
# FPS de captura (frames por segundo)
STREAM_CAPTURE_FPS = 2

# Threshold de confiança OCR (0.0 - 1.0)
OCR_CONFIDENCE_THRESHOLD = 0.7

# Threshold de delay (milissegundos)
DELAY_THRESHOLD_MS = 3000

# Duração do som de alerta (milissegundos)
ALERT_SOUND_DURATION_MS = 250
```

## 🎨 Interface do Usuário

O dashboard apresenta:

1. **Informações do Jogo**: Placar, tempo, equipes
2. **Análise de Próximo Field Goal**: Time e confiança
3. **Previsão de Tipo de Arremesso**: 2PT ou 3PT
4. **Alertas Críticos**: Delays de mercado detectados
5. **Log de Eventos**: Histórico em tempo real

### UX de Alerta Crítico

- 🔴 Fundo vermelho piscante
- ⏱️ Contador de delay ao vivo
- 🔊 Som curto (<250ms)
- ⌨️ ESC para fechar

## 🔒 Segurança

⚠️ **IMPORTANTE**:
- O sistema NÃO executa apostas
- O sistema NÃO automatiza decisões
- Apenas analisa e alerta
- Use por sua conta e risco

## 🐛 Troubleshooting

### Erro: PostgreSQL connection refused
```powershell
# Verificar se PostgreSQL está rodando
Get-Service postgresql*

# Iniciar serviço
Start-Service postgresql-x64-14
```

### Erro: Redis connection refused
```powershell
# Iniciar Redis
redis-server
```

### Erro: Tesseract not found
```powershell
# Adicionar ao PATH ou configurar em .env
$env:TESSERACT_CMD = "C:\Program Files\Tesseract-OCR\tesseract.exe"
```

### Erro: FFmpeg not found
```powershell
# Instalar FFmpeg
choco install ffmpeg

# Ou adicionar ao PATH
```

## 📝 Licença

Este projeto é apenas para fins educacionais e de pesquisa.

## 🤝 Contribuições

Contribuições são bem-vindas! Por favor, abra uma issue primeiro para discutir mudanças importantes.

## 📧 Suporte

Para dúvidas e suporte, abra uma issue no repositório.

---

**Desenvolvido com Python + Django | Análise de Basquete em Tempo Real**
