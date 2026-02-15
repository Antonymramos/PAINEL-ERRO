# 📊 Basketball Analysis System - Performance & Load Testing

## Objetivo

Validar o desempenho do sistema sob carga, identificar gargalos e estabelecer limites operacionais.

---

## 1. Teste de Performance - Detecção de Eventos

### Cenário 1: Processamento Contínuo
```
Condições:
- 1 jogo em análise
- 30 frames por segundo
- 1800 frames por minuto

Métricas:
- Tempo de processamento por frame: < 100ms
- Taxa de detecção: > 95%
- Memória: < 500MB

Resultado Esperado:
✓ Processo em tempo real
✓ Sem lag ou atraso visível
✓ CPU < 50%
```

### Teste de Implementação
```python
# test_performance.py
def test_continuous_processing():
    """Teste de processamento contínuo"""
    parser = ScoreboardParser()
    detector = EventDetector()
    
    # Simular 60 frames
    for i in range(60):
        current_state = {
            'home_score': 50 + (i % 3),
            'away_score': 48 + (i % 2),
            'quarter': 2 + (i // 30),
            'clock': f'{11 - (i // 5):02d}:00',
            'valid': True
        }
        
        import time
        start = time.time()
        events = detector.detect_events(current_state)
        elapsed = time.time() - start
        
        assert elapsed < 0.1  # < 100ms
        print(f"Frame {i}: {elapsed*1000:.2f}ms")
```

---

## 2. Teste de Concorrência

### Cenário 2: Múltiplos Jogos Simultâneos
```
Condições:
- 5 jogos simultâneos em LIVE
- 30 FPS cada = 150 frames/segundo total
- Total de eventos esperados: 5-10 por segundo

Métricas:
- Latência API: < 500ms
- Detecção de eventos: < 5 segundos
- Alertas: < 8 segundos
- CPU: < 80%
- Memória: < 2GB
```

### Teste de Implementação
```python
# test_concurrent.py
def test_multiple_games():
    """Teste de múltiplos jogos"""
    from concurrent.futures import ThreadPoolExecutor
    
    games = [
        Game.objects.create(
            external_id=f'concurrent-test-{i}',
            league='NBA',
            home_team=f'Team {i}A',
            away_team=f'Team {i}B',
            home_team_code=f'T{i}A',
            away_team_code=f'T{i}B',
            scheduled_start=timezone.now(),
            status='LIVE'
        )
        for i in range(5)
    ]
    
    def process_game(game):
        detector = EventDetector()
        for _ in range(30):
            state = {
                'home_score': game.home_score + 1,
                'away_score': game.away_score,
                'quarter': game.quarter,
                'clock': '10:00',
                'valid': True
            }
            detector.detect_events(state)
    
    with ThreadPoolExecutor(max_workers=5) as executor:
        import time
        start = time.time()
        list(executor.map(process_game, games))
        elapsed = time.time() - start
        
        print(f"5 games x 30 iterations: {elapsed:.2f}s")
        assert elapsed < 30  # < 30 segundos
```

---

## 3. Teste de API Load

### Cenário 3: Requisições HTTP Simultâneas
```
Condições:
- 100 requisições paralelas
- Endpoint: GET /api/games/
- Duração: 60 segundos

Métricas:
- Throughput: > 10 req/s
- Latência P95: < 1000ms
- Latência P99: < 2000ms
- Taxa de erro: < 1%
```

### Teste com Apache Bench
```bash
# Simples: 100 requests, 10 concurrent
ab -n 100 -c 10 http://localhost:8000/api/games/

# Mais agressivo: 1000 requests, 50 concurrent
ab -n 1000 -c 50 http://localhost:8000/api/games/

# Com timing detalhado
ab -n 1000 -c 50 -g results.tsv http://localhost:8000/api/games/
```

### Teste com Locust
```python
# locustfile.py
from locust import HttpUser, task, between
import random

class APIUser(HttpUser):
    wait_time = between(1, 3)
    
    @task
    def get_games(self):
        self.client.get('/api/games/')
    
    @task(3)
    def get_game_detail(self):
        game_id = random.randint(1, 100)
        self.client.get(f'/api/games/{game_id}/')
    
    @task(2)
    def get_summary(self):
        game_id = random.randint(1, 100)
        self.client.get(f'/api/games/{game_id}/summary/')
    
    @task
    def start_analysis(self):
        game_id = random.randint(1, 100)
        self.client.post(f'/api/games/{game_id}/start_analysis/')

# Rodar:
# locust -f locustfile.py --host=http://localhost:8000
```

---

## 4. Teste de Database

### Cenário 4: Volume de Dados
```
Condições:
- 1000 jogos
- 10000 eventos
- 5000 alertas
- Queries complexas

Métricas:
- Tempo de query: < 100ms
- Índices funcionando: 100%
```

### Teste de Implementação
```python
# test_database.py
import django.test
from django.test import TestCase
from django.db import connection
from django.test.utils import override_settings
import time

@override_settings(DEBUG=True)
class DatabasePerformanceTest(TestCase):
    
    def setUp(self):
        # Criar dados de teste
        self.games = []
        for i in range(100):
            game = Game.objects.create(
                external_id=f'perf-test-{i}',
                league='NBA',
                home_team=f'Home {i}',
                away_team=f'Away {i}',
                home_team_code=f'H{i}',
                away_team_code=f'A{i}',
                scheduled_start=timezone.now()
            )
            
            # Criar eventos
            for j in range(100):
                Event.objects.create(
                    game=game,
                    event_type='SCORE',
                    team=f'H{i}' if j % 2 == 0 else f'A{i}',
                    points=2 if j % 3 == 0 else 3,
                    quarter=(j // 25) + 1,
                    clock='10:00',
                    home_score=50 + j,
                    away_score=48 + j
                )
            
            self.games.append(game)
    
    def test_list_query(self):
        """Teste de listagem"""
        start = time.time()
        games = Game.objects.all()[:100]
        list(games)  # Força execução
        elapsed = time.time() - start
        
        queries = len(connection.queries)
        print(f"List 100 games: {elapsed*1000:.2f}ms ({queries} queries)")
        assert elapsed < 0.5  # < 500ms
    
    def test_filter_query(self):
        """Teste de filtro"""
        start = time.time()
        games = Game.objects.filter(status='LIVE')
        list(games)
        elapsed = time.time() - start
        
        print(f"Filter by status: {elapsed*1000:.2f}ms")
        assert elapsed < 0.3  # < 300ms
    
    def test_join_query(self):
        """Teste de join"""
        start = time.time()
        games = Game.objects.prefetch_related('events', 'alerts')
        list(games[:10])
        elapsed = time.time() - start
        
        print(f"Prefetch events/alerts: {elapsed*1000:.2f}ms")
        assert elapsed < 0.5  # < 500ms
    
    def test_aggregation_query(self):
        \"\"\"Teste de agregação\"\"\"
        start = time.time()
        result = Game.objects.annotate(
            event_count=Count('events'),
            alert_count=Count('alerts')
        ).values('id', 'event_count', 'alert_count')
        list(result)
        elapsed = time.time() - start
        
        print(f\"Aggregate counts: {elapsed*1000:.2f}ms\")
        assert elapsed < 1.0  # < 1000ms
```

---

## 5. Teste de WebSocket

### Cenário 5: Conexões Persistentes
```
Condições:
- 50 clientes WebSocket conectados
- Cada um recebe atualizações a cada 1 segundo
- Duração: 5 minutos

Métricas:
- Latência de mensagem: < 500ms
- Taxa de perda: 0%
- Memória por conexão: < 10MB
```

### Teste com WebSocket Client
```python
# test_websocket.py
import asyncio
import websockets
import json
from datetime import datetime

async def test_websocket():
    uri = "ws://localhost:8000/ws/game/1/"
    
    async with websockets.connect(uri) as websocket:
        # Enviar mensagem
        await websocket.send(json.dumps({
            'action': 'subscribe',
            'game_id': 1
        }))
        
        # Receber mensagens
        start = datetime.now()
        message_count = 0
        latencies = []
        
        while (datetime.now() - start).seconds < 30:
            try:
                message = await asyncio.wait_for(
                    websocket.recv(),
                    timeout=5
                )
                message_count += 1
                data = json.loads(message)
                
                # Calcular latência se timestamp incluída
                if 'timestamp' in data:
                    server_time = data['timestamp']
                    latency = (datetime.now().timestamp() - server_time) * 1000
                    latencies.append(latency)
                    
            except asyncio.TimeoutError:
                break
        
        print(f\"Messages received: {message_count}\")
        if latencies:
            avg_latency = sum(latencies) / len(latencies)
            max_latency = max(latencies)
            print(f\"Avg latency: {avg_latency:.2f}ms\")
            print(f\"Max latency: {max_latency:.2f}ms\")

asyncio.run(test_websocket())
```

---

## 6. Teste de Memória

### Cenário 6: Vazamento de Memória
```
Procedimento:
1. Monitora memória base
2. Processa 1000 eventos
3. Aguarda garbage collection
4. Verifica se memória voltou ao normal

Métrica:
- Vazamento: < 5% da memória inicial
```

### Teste de Implementação
```python
# test_memory.py
import tracemalloc
from events.detector import EventDetector

def test_memory_leak():
    \"\"\"Teste de vazamento de memória\"\"\"
    tracemalloc.start()
    
    # Baseline
    snapshot1 = tracemalloc.take_snapshot()
    
    detector = EventDetector()
    
    # Processar muitos eventos
    for i in range(10000):
        state = {
            'home_score': 50 + (i % 100),
            'away_score': 48 + (i % 100),
            'quarter': (i // 2500) + 1,
            'clock': '10:00',
            'valid': True
        }
        detector.detect_events(state)
    
    # Snapshot após
    snapshot2 = tracemalloc.take_snapshot()
    
    stats = snapshot2.compare_to(snapshot1, 'lineno')
    
    print(\"Top 3 memory allocations:\")
    for stat in stats[:3]:
        print(stat)
    
    total_diff = sum(stat.size_diff for stat in stats)
    print(f\"\\nTotal memory change: {total_diff / 1024 / 1024:.2f}MB\")
    
    # Verificar vazamento
    assert total_diff < 50 * 1024 * 1024  # < 50MB vazamento
```

---

## 7. Benchmarks - Valores de Referência

| Métrica | Valor | Limite |
|---------|-------|--------|
| Frame processing | ~50ms | < 100ms |
| Event detection | ~10ms | < 50ms |
| Delay calculation | ~5ms | < 50ms |
| API response (GET) | ~100ms | < 500ms |
| API response (POST) | ~200ms | < 1000ms |
| WebSocket message | ~50ms | < 500ms |
| Database query | ~50ms | < 100ms |
| Memory per game | ~10MB | < 50MB |

---

## 8. Relatório de Resultados

### Template para Documentar
```
Data: [data]
Versão: [versão]
Ambiente: [local/staging/prod]

TESTES REALIZADOS:
- [ ] Performance Contínua
- [ ] Concorrência (5 jogos)
- [ ] API Load (100 req)
- [ ] Database (1000 jogos)
- [ ] WebSocket (50 clientes)
- [ ] Memória

RESULTADOS:
✓ Teste X: PASSOU - [métrica] alcançada
✗ Teste Y: FALHOU - [problema]

PROBLEMAS ENCONTRADOS:
1. [Problema]: [Solução recomendada]

CONCLUSÃO:
Sistema pronto para: [ambiente]
Próximas otimizações: [lista]
```

---

## 9. Otimizações Recomendadas

### Se CPU > 80%
```python
# Adicionar batch processing
detector.batch_detect_events(frames_list)  # em vez de loop

# Usar cache LRU
from functools import lru_cache
@lru_cache(maxsize=1000)
def parse_scoreboard(image_hash):
    ...
```

### Se Memória cresce
```python
# Usar generators em vez de lists
def get_events():
    for event in Query.objects.iterator():
        yield event

# Limpar cache periodicamente
from django.core.cache import cache
cache.clear()  # ou with timeout
```

### Se API lenta
```python
# Implementar pagination
from rest_framework.pagination import PageNumberPagination

class GamePagination(PageNumberPagination):
    page_size = 50

# Adicionar database indexes (já configurado no modelo)
```

