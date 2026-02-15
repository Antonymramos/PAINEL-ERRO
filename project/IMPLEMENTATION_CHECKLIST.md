# 📋 Basketball Analysis System - Implementation Checklist

## 🔴 CRÍTICO - Implementar Imediatamente

### 1. Celery Tasks [ ]
```python
# tasks.py - CREATE THIS FILE
from celery import shared_task
from django.utils import timezone
from models.game import Game

@shared_task
def start_game_analysis(game_id, config):
    \"\"\"Start analyzing a game\"\"\"
    try:
        game = Game.objects.get(id=game_id)
        game.is_being_analyzed = True
        game.status = 'LIVE'
        if not game.actual_start:
            game.actual_start = timezone.now()
        game.save()
        # TODO: Call actual analysis workflow
        return {'status': 'started', 'game_id': game_id}
    except Game.DoesNotExist:
        return {'error': 'Game not found'}

@shared_task
def stop_game_analysis(game_id):
    \"\"\"Stop analyzing a game\"\"\"
    try:
        game = Game.objects.get(id=game_id)
        game.is_being_analyzed = False
        game.finished_at = timezone.now()
        game.save()
        return {'status': 'stopped', 'game_id': game_id}
    except Game.DoesNotExist:
        return {'error': 'Game not found'}
```

**Tasks:**
- [ ] Criar arquivo tasks.py
- [ ] Implementar start_game_analysis
- [ ] Implementar stop_game_analysis
- [ ] Testar com Celery worker
- [ ] Integrar com email de notificação

### 2. OCR System Testing [ ]
```python
# test_ocr_real.py - CREATE THIS FILE
import cv2
import numpy as np
from vision.ocr import get_ocr_engine
from vision.scoreboard import ScoreboardParser

def test_ocr_with_real_image():
    \"\"\"Test OCR with real screenshot\"\"\"
    # Load test image from screenshot
    image = cv2.imread('test_image.png')
    if image is None:
        print('❌ Image not found. Capture a basketball scoreboard screenshot.')
        print('   Place it as: project/test_image.png')
        return
    
    parser = ScoreboardParser()
    result = parser.parse(image)
    
    if result:
        print('✅ OCR Working!')
        print(f\"   Home: {result['home_score']}\")
        print(f\"   Away: {result['away_score']}\")
        print(f\"   Quarter: {result['quarter']}\")
        print(f\"   Clock: {result['clock']}\")
    else:
        print('❌ OCR Failed - Adjust image region or OCR settings')

if __name__ == '__main__':
    test_ocr_with_real_image()
```

**Tasks:**
- [ ] Capturar screenshot do placar de basquete
- [ ] Salvar como test_image.png
- [ ] Executar test_ocr_real.py
- [ ] Ajustar regiões se necessário
- [ ] Testar com múltiplas screenshots

### 3. Redis Configuration [ ]
```python
# settings.py - UPDATE CACHE CONFIGURATION
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            'SOCKET_CONNECT_TIMEOUT': 5,
            'SOCKET_TIMEOUT': 5,
            'COMPRESSOR': 'django_redis.compressors.zlib.ZlibCompressor',
            'IGNORE_EXCEPTIONS': True,
        }
    }
}

# Celery Configuration
CELERY_BROKER_URL = 'redis://127.0.0.1:6379/0'
CELERY_RESULT_BACKEND = 'redis://127.0.0.1:6379/0'
```

**Tasks:**
- [ ] Instalar redis-server
- [ ] Instalar django-redis
- [ ] Configurar CACHES em settings.py
- [ ] Testar: python manage.py shell
  ```
  from django.core.cache import cache
  cache.set('test', 'value')
  print(cache.get('test'))  # Deve retornar 'value'
  ```
- [ ] Iniciar Celery worker: celery -A core worker -l info

---

## 🟡 ALTO - Implementar Próximas 2 Semanas

### 4. JWT Authentication [ ]
```bash
pip install djangorestframework-simplejwt
```

```python
# settings.py
INSTALLED_APPS = [
    ...
    'rest_framework_simplejwt',
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
}

from datetime import timedelta
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'ALGORITHM': 'HS256',
}
```

```python
# api/urls.py
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('', include(router.urls)),
]
```

**Tasks:**
- [ ] Instalar djangorestframework-simplejwt
- [ ] Configurar settings.py
- [ ] Adicionar endpoints de token
- [ ] Atualizar views com IsAuthenticated
- [ ] Testar login/token obtention

### 5. Rate Limiting [ ]
```bash
pip install djangorestframework-throttling
```

```python
# settings.py
REST_FRAMEWORK = {
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle'
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour'
    }
}
```

**Tasks:**
- [ ] Instalar DRF throttling (já incluído no DRF)
- [ ] Configurar rate limits
- [ ] Testar com ab: ab -n 150 -c 10 http://localhost:8000/api/games/
- [ ] Ajustar limites conforme necessário

### 6. Event Deduplication [ ]
```python
# events/detector.py - UPDATE CLASS
from collections import deque
from datetime import datetime, timedelta

class EventDetector:
    def __init__(self):
        self.previous_state = None
        self.recent_events = deque(maxlen=20)  # Últimos 20 eventos
        logger.info(\"EventDetector initialized\")
    
    def _is_duplicate(self, event, tolerance_seconds=2):
        \"\"\"Check if event is duplicate of recent event\"\"\"
        for recent_event in self.recent_events:
            if (
                event['team'] == recent_event['team']
                and event['points'] == recent_event['points']
                and (datetime.now() - recent_event['time']).seconds < tolerance_seconds
            ):
                logger.warning(f\"Duplicate event detected: {event}\")
                return True
        return False
    
    def detect_events(self, current_state):
        events = []
        
        try:
            if not current_state or not current_state.get('valid'):
                return events
            
            # Score change detection
            score_event = self._detect_score_change(current_state)
            if score_event and not self._is_duplicate(score_event):
                events.append(score_event)
                score_event['time'] = datetime.now()
                self.recent_events.append(score_event)
            
            # ... rest of detection logic ...
            
            self.previous_state = current_state.copy()
            return events
            
        except Exception as e:
            logger.error(f\"Event detection failed: {e}\")
            return events
```

**Tasks:**
- [ ] Atualizar EventDetector
- [ ] Implementar _is_duplicate
- [ ] Testar com eventos em rápida sucessão
- [ ] Validar que duplicatas não são criadas

### 7. API Documentation (Swagger) [ ]
```bash
pip install drf-spectacular
```

```python
# settings.py
INSTALLED_APPS = [
    ...
    'drf_spectacular',
]

REST_FRAMEWORK = {
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'Basketball Analysis API',
    'DESCRIPTION': 'Real-time basketball game analysis',
    'VERSION': '1.0.0',
    'SERVE_PERMISSIONS': ['rest_framework.permissions.AllowAny'],
}
```

```python
# core/urls.py
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema')),
]
```

**Tasks:**
- [ ] Instalar drf-spectacular
- [ ] Configurar settings.py
- [ ] Adicionar URLs
- [ ] Testar em /api/docs/
- [ ] Documentar modelos com docstrings

---

## 🟢 MÉDIO - Próximo Mês

### 8. Structured Logging [ ]
```bash
pip install python-json-logger
```

```python
# core/logging.py - CREATE THIS FILE
import logging
import json
from pythonjsonlogger import jsonlogger

def setup_logging():
    logHandler = logging.StreamHandler()
    formatter = jsonlogger.JsonFormatter()
    logHandler.setFormatter(formatter)
    
    logger = logging.getLogger('basketball')
    logger.addHandler(logHandler)
    logger.setLevel(logging.INFO)
    
    return logger

# Usage in any module:
logger = logging.getLogger('basketball')
logger.info('Event detected', extra={
    'game_id': 123,
    'event_type': 'SCORE',
    'team': 'LAL'
})
```

**Tasks:**
- [ ] Instalar python-json-logger
- [ ] Criar logging configuration
- [ ] Atualizar todos os módulos
- [ ] Testar com ELK stack (opcional)

### 9. CI/CD Pipeline [ ]
```yaml
# .github/workflows/tests.yml - CREATE THIS FILE
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:14
        env:
          POSTGRES_PASSWORD: postgres
      redis:
        image: redis:7
    
    steps:
    - uses: actions/checkout@v2
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.11
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        apt-get update && apt-get install -y tesseract-ocr
    
    - name: Run tests
      run: python manage.py test
    
    - name: Coverage
      run: |
        pip install coverage
        coverage run --source='.' manage.py test
        coverage report
```

**Tasks:**
- [ ] Criar .github/workflows/tests.yml
- [ ] Configurar PostgreSQL service
- [ ] Configurar Redis service
- [ ] Testar push para triggerar workflow

### 10. Docker Setup [ ]
```dockerfile
# Dockerfile - CREATE THIS FILE
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    postgresql-client \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD [\"gunicorn\", \"core.wsgi:application\", \"--bind\", \"0.0.0.0:8000\"]
```

```yaml
# docker-compose.yml - CREATE THIS FILE
version: '3.8'

services:
  db:
    image: postgres:14
    environment:
      POSTGRES_DB: basketball
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
  
  redis:
    image: redis:7
  
  web:
    build: .
    command: python manage.py runserver 0.0.0.0:8000
    ports:
      - \"8000:8000\"
    depends_on:
      - db
      - redis
    environment:
      DATABASE_URL: postgresql://user:password@db:5432/basketball
```

**Tasks:**
- [ ] Criar Dockerfile
- [ ] Criar docker-compose.yml
- [ ] Testar: docker-compose up
- [ ] Verificar em http://localhost:8000

---

## ✅ VERIFICAÇÃO FINAL

### Pre-deployment Checklist
- [ ] Todos os testes passam: `python manage.py test`
- [ ] Coverage acima de 70%: `coverage report`
- [ ] Sem erros de type-checking: `mypy .`
- [ ] Sem security warnings: `bandit -r .`
- [ ] Documentação completa
- [ ] Performance aceitável (< 200ms)
- [ ] Backup strategy definida
- [ ] Monitoring configurado
- [ ] Error tracking setup
- [ ] Load tested com 100+ req/s

### Security Checklist
- [ ] JWT autenticação implementada
- [ ] CORS configurado corretamente
- [ ] SQL injection prevention validado
- [ ] CSRF protection ativo
- [ ] XSS protection ativo
- [ ] Rate limiting implementado
- [ ] Secrets não commitados (.env)
- [ ] HTTPS configurado
- [ ] Headers de segurança adicionados

### Performance Checklist
- [ ] Database queries otimizadas (select_related, prefetch_related)
- [ ] Caching implementado
- [ ] CDN para static files
- [ ] Gzip compression ativo
- [ ] Database indices criados
- [ ] Slow query log analisado

---

## 📝 Exemplo de Implementação Completa

### Passo 1: Implementar Celery (30 min)
```bash
# 1. Instalar
pip install celery redis

# 2. Criar tasks.py (veja código acima)

# 3. Atualizar settings.py com configurations

# 4. Testar
celery -A core worker -l info

# 5. Em outro terminal, rodar API
python manage.py runserver
```

### Passo 2: Atualizar Views (15 min)
```python
# api/views.py - Uncomment e atualizar
from tasks import start_game_analysis, stop_game_analysis

class GameViewSet(viewsets.ModelViewSet):
    
    @action(detail=True, methods=['post'])
    def start_analysis(self, request, pk=None):
        try:
            game = self.get_object()
            serializer = StartAnalysisSerializer(data=request.data)
            
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
            # USAR CELERY EM VEZ DE COMENTÁRIO
            start_game_analysis.delay(game.id, serializer.validated_data)
            
            return Response({
                'message': 'Analysis started',
                'game': GameSerializer(game).data
            })
        except Exception as e:
            logger.error(f\"Failed to start analysis: {e}\")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
```

### Passo 3: Testar (10 min)
```bash
# Terminal 1:
celery -A core worker -l info

# Terminal 2:
python manage.py runserver

# Terminal 3:
curl -X POST http://localhost:8000/api/games/1/start_analysis/ \\
  -H \"Content-Type: application/json\" \\
  -d '{\"stream_url\": \"https://example.com/stream\"}'

# Verificar em Terminal 1 se task foi executada
```

---

## 📊 Progress Tracker

Use este template para acompanhar o progresso:

```
WEEK 1:
- [ ] Celery implementation (3h)
- [ ] OCR testing (2h)
- [ ] Redis setup (2h)

WEEK 2:
- [ ] JWT authentication (3h)
- [ ] Rate limiting (1h)
- [ ] Event deduplication (2h)

WEEK 3:
- [ ] API documentation (3h)
- [ ] Structured logging (2h)
- [ ] Testing and QA (3h)

WEEK 4:
- [ ] CI/CD pipeline (3h)
- [ ] Docker setup (2h)
- [ ] Production deployment (3h)
```

---

## 🎯 Conclusão

Follow this checklist na ordem indicada para ter um sistema production-ready em 4 semanas!

Boa sorte! 🚀

