// Dashboard WebSocket and UI management

class DashboardApp {
    constructor() {
        this.ws = null;
        this.gameId = 'default';
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.eventLog = [];
        this.soundEnabled = true;
        
        this.init();
    }
    
    init() {
        this.setupWebSocket();
        this.setupEventListeners();
        this.loadInitialData();
    }
    
    setupWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/game/${this.gameId}/`;
        
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
            console.log('WebSocket connected');
            this.updateConnectionStatus('connected');
            this.reconnectAttempts = 0;
            
            // Send subscription
            this.ws.send(JSON.stringify({
                type: 'subscribe',
                event_types: ['SCORE', 'MARKET_DELAY', 'ANALYSIS_UPDATE']
            }));
        };
        
        this.ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                this.handleWebSocketMessage(data);
            } catch (e) {
                console.error('Failed to parse WebSocket message:', e);
            }
        };
        
        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
            this.updateConnectionStatus('disconnected');
        };
        
        this.ws.onclose = () => {
            console.log('WebSocket closed');
            this.updateConnectionStatus('disconnected');
            this.attemptReconnect();
        };
    }
    
    handleWebSocketMessage(data) {
        const type = data.type;
        
        switch (type) {
            case 'SCORE_UPDATE':
                this.handleScoreUpdate(data.data);
                break;
            
            case 'MARKET_DELAY':
                this.handleMarketDelay(data.data);
                break;
            
            case 'ANALYSIS_UPDATE':
                this.handleAnalysisUpdate(data.data);
                break;
            
            case 'pong':
                // Keep-alive response
                break;
            
            default:
                console.log('Unknown message type:', type);
        }
    }
    
    handleScoreUpdate(data) {
        // Update game info
        if (data.home_score !== undefined) {
            this.updateScore('home', data.home_score);
        }
        if (data.away_score !== undefined) {
            this.updateScore('away', data.away_score);
        }
        if (data.quarter) {
            document.getElementById('quarter').textContent = data.quarter;
        }
        if (data.clock) {
            document.getElementById('clock').textContent = data.clock;
        }
        
        // Add to event log
        if (data.event_type === 'SCORE') {
            this.addEventToLog({
                type: 'score',
                team: data.team,
                points: data.points,
                clock: data.clock,
                timestamp: Date.now()
            });
        }
    }
    
    handleMarketDelay(data) {
        // Show critical alert
        if (data.severity === 'HIGH' || data.severity === 'CRITICAL') {
            this.showCriticalAlert(data);
            this.playAlertSound();
        }
        
        // Add to event log
        this.addEventToLog({
            type: 'delay',
            market: data.market,
            team: data.team,
            delay: data.delay_ms,
            severity: data.severity,
            timestamp: Date.now()
        });
    }
    
    handleAnalysisUpdate(data) {
        // Update Next Field Goal
        if (data.market === 'NEXT_FIELD_GOAL') {
            document.getElementById('nfg-team').textContent = data.team || '---';
            const confidence = data.confidence || 0;
            document.getElementById('nfg-confidence').textContent = 
                `${(confidence * 100).toFixed(0)}%`;
            this.updateConfidenceLabel('nfg', confidence);
        }
        
        // Update Shot Type
        if (data.market === 'SHOT_TYPE') {
            document.getElementById('shot-type').textContent = 
                data.predicted_type || '---';
            const confidence = data.confidence || 0;
            document.getElementById('shot-confidence').textContent = 
                `${(confidence * 100).toFixed(0)}%`;
            this.updateConfidenceLabel('shot', confidence);
        }
    }
    
    showCriticalAlert(data) {
        const container = document.getElementById('alert-container');
        document.getElementById('alert-market').textContent = 
            data.market.replace(/_/g, ' ');
        document.getElementById('alert-team').textContent = data.team || '---';
        document.getElementById('alert-delay').textContent = 
            `${(data.delay_ms / 1000).toFixed(1)}s`;
        document.getElementById('alert-confidence').textContent = 
            `${(data.confidence * 100).toFixed(0)}%`;
        
        container.classList.remove('hidden');
        container.classList.add('active');
    }
    
    hideAlert() {
        const container = document.getElementById('alert-container');
        container.classList.remove('active');
        container.classList.add('hidden');
    }
    
    updateScore(side, score) {
        const element = document.getElementById(`${side}-score`);
        element.textContent = score;
        element.classList.add('score-change');
        setTimeout(() => element.classList.remove('score-change'), 500);
    }
    
    updateConfidenceLabel(prefix, confidence) {
        const label = document.getElementById(`${prefix}-confidence-label`);
        
        if (confidence >= 0.85) {
            label.textContent = 'VERY HIGH';
            label.className = 'text-sm confidence-very-high';
        } else if (confidence >= 0.7) {
            label.textContent = 'HIGH';
            label.className = 'text-sm confidence-high';
        } else if (confidence >= 0.5) {
            label.textContent = 'MEDIUM';
            label.className = 'text-sm confidence-medium';
        } else {
            label.textContent = 'LOW';
            label.className = 'text-sm confidence-low';
        }
    }
    
    addEventToLog(event) {
        this.eventLog.unshift(event);
        if (this.eventLog.length > 50) {
            this.eventLog.pop();
        }
        this.renderEventLog();
    }
    
    renderEventLog() {
        const container = document.getElementById('event-log');
        
        if (this.eventLog.length === 0) {
            container.innerHTML = '<div class="text-gray-500 text-center py-4">No events yet</div>';
            return;
        }
        
        container.innerHTML = this.eventLog.map(event => {
            if (event.type === 'score') {
                return `
                    <div class="event-item score-${event.points}">
                        <div class="flex justify-between">
                            <span class="font-bold">+${event.points} ${event.team}</span>
                            <span class="text-gray-400">${event.clock}</span>
                        </div>
                    </div>
                `;
            } else if (event.type === 'delay') {
                const severityColor = {
                    'NORMAL': 'green',
                    'MEDIUM': 'yellow',
                    'HIGH': 'red',
                    'CRITICAL': 'red'
                }[event.severity] || 'gray';
                
                return `
                    <div class="event-item" style="border-left-color: ${severityColor}">
                        <div>
                            <span class="text-${severityColor}-400">⚠</span>
                            <span class="font-semibold">${event.market.replace(/_/g, ' ')}</span>
                            - ${event.team}
                        </div>
                        <div class="text-sm text-gray-400">
                            Delay: ${(event.delay / 1000).toFixed(1)}s
                        </div>
                    </div>
                `;
            }
            return '';
        }).join('');
    }
    
    playAlertSound() {
        if (!this.soundEnabled) return;
        
        try {
            const audio = document.getElementById('alert-sound');
            audio.currentTime = 0;
            audio.play().catch(e => console.warn('Audio play failed:', e));
        } catch (e) {
            console.warn('Alert sound error:', e);
        }
    }
    
    updateConnectionStatus(status) {
        const indicator = document.getElementById('connection-status');
        const parent = indicator.parentElement;
        
        indicator.className = `w-3 h-3 rounded-full ${status}`;
        
        const statusText = {
            'connected': 'Connected',
            'disconnected': 'Disconnected',
            'connecting': 'Connecting...'
        }[status] || 'Unknown';
        
        parent.querySelector('span').textContent = statusText;
    }
    
    attemptReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('Max reconnect attempts reached');
            return;
        }
        
        this.reconnectAttempts++;
        const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000);
        
        console.log(`Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`);
        this.updateConnectionStatus('connecting');
        
        setTimeout(() => {
            this.setupWebSocket();
        }, delay);
    }
    
    setupEventListeners() {
        // Close alert button
        document.getElementById('close-alert').addEventListener('click', () => {
            this.hideAlert();
        });
        
        // ESC key to close alert
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.hideAlert();
            }
        });
        
        // Refresh button
        document.getElementById('refresh-btn').addEventListener('click', () => {
            this.loadInitialData();
        });
        
        // Keep-alive ping every 30 seconds
        setInterval(() => {
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.ws.send(JSON.stringify({
                    type: 'ping',
                    timestamp: Date.now()
                }));
            }
        }, 30000);
    }
    
    async loadInitialData() {
        try {
            // Load game data from API
            const response = await fetch('/api/games/?live=true');
            const data = await response.json();
            
            if (data.results && data.results.length > 0) {
                const game = data.results[0];
                this.updateGameInfo(game);
            }
        } catch (e) {
            console.error('Failed to load initial data:', e);
        }
    }
    
    updateGameInfo(game) {
        document.getElementById('home-team').textContent = game.home_team_code;
        document.getElementById('away-team').textContent = game.away_team_code;
        document.getElementById('home-score').textContent = game.home_score;
        document.getElementById('away-score').textContent = game.away_score;
        document.getElementById('quarter').textContent = game.quarter;
        document.getElementById('clock').textContent = game.clock;
        
        const statusBadge = document.getElementById('status-badge');
        statusBadge.className = `mt-4 px-4 py-2 rounded ${game.status.toLowerCase()}`;
        statusBadge.querySelector('span').textContent = game.status;
        
        this.gameId = game.id;
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.dashboardApp = new DashboardApp();
});
