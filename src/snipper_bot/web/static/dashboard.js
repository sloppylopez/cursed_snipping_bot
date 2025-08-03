/**
 * Snipper Bot Dashboard JavaScript
 * Handles WebSocket connections, real-time updates, and user interactions
 */

class SnipperBotDashboard {
    constructor() {
        this.ws = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectInterval = 5000;
        this.pnlChart = null;

        // Simple uptime counter (exactly like working example)
        this.uptimeSeconds = 0;
        this.uptimeInterval = null;

        this.init();
    }

    init() {
        console.log('🚀 Snipper Bot Dashboard initializing...');
        console.log('💡 If you see connection errors, make sure the web server is running:');
        console.log('   python scripts/web_server.py --testnet');
        
        this.initWebSocket();
        this.initEventListeners();
        this.initCharts();
        // START UPTIME COUNTER (using your working example)  
        this.startUptimeCounter();
        
        // Load initial data (uptime counter is now isolated)
        this.loadInitialData();
    }

    // EXACT COPY of your working HTML example
    startUptimeCounter() {
        const uptimeEl = document.getElementById('uptime');
        
        const formatUptime = (s) => {
            const h = Math.floor(s / 3600).toString().padStart(2, '0');
            const m = Math.floor((s % 3600) / 60).toString().padStart(2, '0');
            const sec = (s % 60).toString().padStart(2, '0');
            return `${h}:${m}:${sec}`;
        };

        const render = () => {
            uptimeEl.textContent = formatUptime(this.uptimeSeconds);
        };

        this.startUptime = () => {
            if (this.uptimeInterval) return;
            this.uptimeInterval = setInterval(() => {
                this.uptimeSeconds++;
                render();
            }, 1000);
        };

        this.pauseUptime = () => {
            if (this.uptimeInterval) {
                clearInterval(this.uptimeInterval);
                this.uptimeInterval = null;
            }
        };

        this.resetUptime = () => {
            this.pauseUptime();
            this.uptimeSeconds = 0;
            render();
        };

        // Initial render (show 00:00:00)
        render();
        
        // For testing: add manual controls to window
        window.uptimeTest = {
            start: () => this.startUptime(),
            pause: () => this.pauseUptime(),
            reset: () => this.resetUptime()
        };
        console.log('🧪 Manual uptime test controls: uptimeTest.start(), uptimeTest.pause(), uptimeTest.reset()');
    }

    initWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws`;

        try {
            this.ws = new WebSocket(wsUrl);

            this.ws.onopen = () => {
                console.log('✅ WebSocket connected successfully');
                this.updateConnectionStatus(true);
                this.reconnectAttempts = 0;
            };

            this.ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this.handleWebSocketMessage(data);
                } catch (error) {
                    console.error('Error parsing WebSocket message:', error);
                }
            };

            this.ws.onclose = () => {
                console.log('🔌 WebSocket disconnected');
                this.updateConnectionStatus(false);
                this.scheduleReconnect();
            };

            this.ws.onerror = (error) => {
                console.log('⚠️ WebSocket connection failed - server may not be running or WebSocket endpoint not available');
                console.log('💡 Make sure the web server is running: python scripts/web_server.py --testnet');
                this.updateConnectionStatus(false);
            };

        } catch (error) {
            console.log('⚠️ WebSocket initialization failed - browser may not support WebSocket or server is down');
            console.log('💡 Make sure the web server is running: python scripts/web_server.py --testnet');
            this.updateConnectionStatus(false);
            this.scheduleReconnect();
        }
    }

    scheduleReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            console.log(`Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`);

            setTimeout(() => {
                this.initWebSocket();
            }, this.reconnectInterval);
        } else {
            console.error('Max reconnection attempts reached');
            this.updateConnectionStatus(false);
        }
    }

    updateConnectionStatus(connected, message = null) {
        const statusElement = document.getElementById('connectionStatus');

        if (connected) {
            statusElement.className = 'connection-status connected';
        } else {
            statusElement.className = 'connection-status disconnected';
        }
    }

    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'status_update':
                console.log('WebSocket status_update received - processing (uptime counter isolated)');
                this.updateDashboard(data.data);
                break;
            case 'bot_started':
                this.showNotification('Bot started successfully', 'success');
                this.updateBotControls(true);
                // Start uptime counter when bot starts
                this.resetUptime();  // Reset to 0
                this.startUptime();  // Start counting
                console.log('🚀 Bot started - uptime counter started');
                this.loadStatus();
                break;
            case 'bot_stopped':
                this.showNotification('Bot stopped successfully', 'info');
                this.updateBotControls(false);
                // Stop uptime counter when bot stops
                this.resetUptime();  // Reset to 0 and stop
                console.log('🛑 Bot stopped - uptime counter reset');
                break;
            case 'config_updated':
                this.showNotification('Configuration updated', 'success');
                break;
            case 'new_trade':
                this.showNotification(`New trade: ${data.data.symbol}`, 'info');
                this.loadTrades();
                this.loadListings();  // Also reload listings to show new listing in Recent Listings
                break;
            case 'new_listing':
                this.showNotification(`New listing detected: ${data.data.symbol}`, 'info');
                this.loadListings();  // Reload listings to show the new listing
                break;
            case 'trade_executed':
                this.showNotification(`Trade executed: ${data.data.symbol} ${data.data.side}`, 'success');
                this.loadTrades();
                this.loadPositions();  // Reload positions to show new position
                this.loadListings();   // Reload listings to ensure they're up to date
                break;
            case 'panic_sell':
                // Show detailed notification based on results
                const successful = parseInt(data.data.positions_closed) || 0;
                const failed = parseInt(data.data.positions_failed) || 0;
                const total = parseInt(data.data.total_positions) || 0;
                
                let notificationType = 'warning';
                let notificationMessage = data.data.message;
                
                if (failed > 0) {
                    notificationType = 'error';
                    notificationMessage += `\n\nFailed positions: ${failed}/${total}`;
                    
                    // If we have failed details, show them
                    if (data.data.failed_details && data.data.failed_details.length > 0) {
                        notificationMessage += '\n\nFailed positions:';
                        data.data.failed_details.forEach(failure => {
                            notificationMessage += `\n• ${failure.symbol}: ${failure.error}`;
                        });
                    }
                } else if (successful > 0) {
                    notificationType = 'success';
                }
                
                this.showNotification(notificationMessage, notificationType);
                this.loadInitialData();
                break;
            case 'error':
                this.showNotification(data.message || 'An error occurred', 'error');
                break;
        }
    }

    initEventListeners() {
        document.getElementById('startBtn').addEventListener('click', () => this.startBot());
        document.getElementById('stopBtn').addEventListener('click', () => this.stopBot());
        document.getElementById('panicBtn').addEventListener('click', () => this.panicSell());
        document.getElementById('configBtn').addEventListener('click', () => this.showConfigModal());
        document.getElementById('saveConfigBtn').addEventListener('click', () => this.saveConfig());
        document.getElementById('startBotBtn').addEventListener('click', () => this.startBotWithConfig());

        setInterval(() => {
            if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
                console.log('Auto-refresh triggered - loading data (uptime counter isolated)');
                this.loadInitialData();
            }
        }, 30000); // Back to 30 seconds
    }

    initCharts() {
        // Check if Chart.js is available
        if (typeof Chart === 'undefined') {
            console.log('⚠️ Chart.js library not loaded - P&L charts will be disabled');
            console.log('💡 This is normal if the CDN is slow or blocked - dashboard will still work');
            return;
        }

        const ctx = document.getElementById('pnlChart').getContext('2d');

        this.pnlChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'P&L (USDC)',
                    data: [],
                    borderColor: '#48bb78',
                    backgroundColor: 'rgba(72, 187, 120, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: '#ffffff'
                        }
                    }
                },
                scales: {
                    x: {
                        ticks: {
                            color: '#a0aec0'
                        },
                        grid: {
                            color: '#4a5568'
                        }
                    },
                    y: {
                        ticks: {
                            color: '#a0aec0'
                        },
                        grid: {
                            color: '#4a5568'
                        }
                    }
                }
            }
        });
    }

    async loadInitialData() {
        try {
            await Promise.all([
                this.loadStatus(),
                this.loadPositions(),
                this.loadTrades(),
                this.loadListings(),
                this.loadConfig(),
                this.loadBotConfig()
            ]);
        } catch (error) {
            console.error('Error loading initial data:', error);
        }
    }

    async loadStatus() {
        try {
            const response = await fetch('/api/status');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);

            const status = await response.json();
            this.updateStatusDisplay(status);
        } catch (error) {
            if (error.message.includes('HTTP 404')) {
                console.log('⚠️ Bot status API not found - server may not be running or bot not started');
            } else if (error.message.includes('Failed to fetch')) {
                console.log('⚠️ Cannot connect to server - check if web server is running on http://localhost:8000');
            } else {
                console.log(`⚠️ Error loading bot status: ${error.message}`);
            }
        }
    }

    async loadPositions() {
        try {
            const response = await fetch('/api/positions');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);

            const positions = await response.json();
            this.updatePositionsTable(positions);
        } catch (error) {
            if (error.message.includes('HTTP 404')) {
                console.log('⚠️ Positions API not found - server may not be running or bot not started');
            } else if (error.message.includes('Failed to fetch')) {
                console.log('⚠️ Cannot connect to server - check if web server is running on http://localhost:8000');
            } else {
                console.log(`⚠️ Error loading positions: ${error.message}`);
            }
            this.showPositionsError();
        }
    }

    async loadTrades() {
        try {
            const response = await fetch('/api/trades?limit=20');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);

            const trades = await response.json();
            this.updateTradesTable(trades);
        } catch (error) {
            if (error.message.includes('HTTP 404')) {
                console.log('⚠️ Trades API not found - server may not be running or bot not started');
            } else if (error.message.includes('Failed to fetch')) {
                console.log('⚠️ Cannot connect to server - check if web server is running on http://localhost:8000');
            } else {
                console.log(`⚠️ Error loading trades: ${error.message}`);
            }
            this.showTradesError();
        }
    }

    async loadListings() {
        try {
            const response = await fetch('/api/listings?hours=168');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);

            const listings = await response.json();
            this.updateListingsDisplay(listings);
        } catch (error) {
            if (error.message.includes('HTTP 404')) {
                console.log('⚠️ Listings API not found - server may not be running or bot not started');
            } else if (error.message.includes('Failed to fetch')) {
                console.log('⚠️ Cannot connect to server - check if web server is running on http://localhost:8000');
            } else {
                console.log(`⚠️ Error loading listings: ${error.message}`);
            }
        }
    }

    async loadConfig() {
        try {
            const response = await fetch('/api/config');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);

            const config = await response.json();
            this.updateConfigForm(config);
        } catch (error) {
            if (error.message.includes('HTTP 404')) {
                console.log('⚠️ Config API not found - server may not be running or bot not started');
            } else if (error.message.includes('Failed to fetch')) {
                console.log('⚠️ Cannot connect to server - check if web server is running on http://localhost:8000');
            } else {
                console.log(`⚠️ Error loading config: ${error.message}`);
            }
        }
    }

    async loadBotConfig() {
        try {
            const response = await fetch('/api/bot/config');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);

            const config = await response.json();
            this.updateBotConfigForm(config);
        } catch (error) {
            if (error.message.includes('HTTP 404')) {
                console.log('⚠️ Bot config API not found - server may not be running');
            } else if (error.message.includes('Failed to fetch')) {
                console.log('⚠️ Cannot connect to server - check if web server is running on http://localhost:8000');
            } else {
                console.log(`⚠️ Error loading bot config: ${error.message}`);
            }
        }
    }

    updateDashboard(data) {
        if (data.status) {
            this.updateStatusDisplay(data.status);
        }
        if (data.positions) {
            this.updatePositionsTable(data.positions);
        }
    }

    updateStatusDisplay(status) {
        // Update bot status indicator
        const statusIndicator = document.getElementById('botStatus');
        const statusText = document.getElementById('statusText');

        if (status.running) {
            statusIndicator.className = 'status-indicator status-running';
            statusText.textContent = 'Running';
        } else {
            statusIndicator.className = 'status-indicator status-stopped';
            statusText.textContent = 'Stopped';
        }

        // Update metrics
        document.getElementById('usdcBalance').textContent = `$${status.usdc_balance.toFixed(2)}`;
        document.getElementById('totalPnl').textContent = `$${status.total_pnl.toFixed(2)}`;
        document.getElementById('totalPnl').className = `metric-value ${status.total_pnl >= 0 ? 'profit-positive' : 'profit-negative'}`;
        document.getElementById('dailyTrades').textContent = `${status.daily_trades}/${status.max_daily_trades}`;
        document.getElementById('activePositions').textContent = status.active_positions;

        // Mode
        document.getElementById('botMode').textContent = status.mode;

        // Uptime is now handled by the working counter - no server sync needed
        console.log('Status update received - uptime handled by local counter');

        // Controls
        this.updateBotControls(status.running);
    }

    updateBotControls(running) {
        const startBtn = document.getElementById('startBtn');
        const stopBtn = document.getElementById('stopBtn');

        startBtn.disabled = running;
        stopBtn.disabled = !running;
    }

    updatePositionsTable(positions) {
        const loadingElement = document.getElementById('positionsLoading');
        const tableElement = document.getElementById('positionsTable');
        const noPositionsElement = document.getElementById('noPositions');
        const tbody = document.getElementById('positionsTableBody');

        loadingElement.style.display = 'none';

        if (positions.length === 0) {
            tableElement.style.display = 'none';
            noPositionsElement.style.display = 'block';
            return;
        }

        noPositionsElement.style.display = 'none';
        tableElement.style.display = 'block';

        tbody.innerHTML = positions.map(position => `
            <tr>
                <td><strong>${position.symbol}</strong></td>
                <td>$${position.entry_price.toFixed(6)}</td>
                <td>$${position.current_price.toFixed(6)}</td>
                <td>${position.quantity.toFixed(4)}</td>
                <td class="${position.pnl_percentage >= 0 ? 'profit-positive' : 'profit-negative'}">
                    ${position.pnl_percentage.toFixed(2)}%
                </td>
                <td class="${position.pnl_usdc >= 0 ? 'profit-positive' : 'profit-negative'}">
                    $${position.pnl_usdc.toFixed(2)}
                </td>
                <td>${this.formatDateTime(position.entry_time)}</td>
            </tr>
        `).join('');
    }

    updateTradesTable(trades) {
        const loadingElement = document.getElementById('tradesLoading');
        const tableElement = document.getElementById('tradesTable');
        const tbody = document.getElementById('tradesTableBody');

        loadingElement.style.display = 'none';
        tableElement.style.display = 'block';

        tbody.innerHTML = trades.map(trade => `
            <tr>
                <td><strong>${trade.symbol}</strong></td>
                <td>
                    <span class="badge ${trade.side === 'BUY' ? 'bg-success' : 'bg-danger'}">
                        ${trade.side}
                    </span>
                </td>
                <td>$${trade.price.toFixed(6)}</td>
                <td>${trade.quantity.toFixed(4)}</td>
                <td>$${trade.total_cost.toFixed(2)}</td>
                <td class="${trade.profit_loss && trade.profit_loss >= 0 ? 'profit-positive' : 'profit-negative'}">
                    ${trade.profit_loss ? `$${trade.profit_loss.toFixed(2)}` : '-'}
                </td>
                <td>
                    <span class="badge ${this.getStatusBadgeClass(trade.status)}">
                        ${trade.status.toUpperCase()}
                    </span>
                </td>
                <td>${this.formatDateTime(trade.timestamp)}</td>
            </tr>
        `).join('');
    }

    updateListingsDisplay(listings) {
        const container = document.getElementById('listingsContainer');
        const loadingElement = document.getElementById('listingsLoading');

        loadingElement.style.display = 'none';

        if (listings.length === 0) {
            container.innerHTML = '<div class="text-center text-light py-4"><i class="fas fa-inbox fa-2x mb-2 text-secondary"></i><p>No recent listings</p></div>';
            return;
        }

        container.innerHTML = listings.map(listing => {
            const hasError = listing.error_status && listing.error_status !== null;
            const errorClass = hasError ? 'border-warning listing-error' : '';
            const errorIcon = hasError ? '<i class="fas fa-exclamation-triangle text-warning me-2"></i>' : '';
            const errorTooltip = hasError ? `title="Error: ${listing.error_message || listing.error_status}"` : '';
            const tooltipClass = hasError ? 'error-tooltip' : '';
            
            return `
                <div class="d-flex justify-content-between align-items-center py-2 border-bottom border-secondary ${errorClass} ${tooltipClass}" ${errorTooltip}>
                    <div>
                        ${errorIcon}<strong class="text-white">${listing.symbol}</strong>
                        <small class="text-light d-block">${this.formatDateTime(listing.listing_time)}</small>
                        ${hasError ? `<small class="text-warning d-block"><i class="fas fa-exclamation-circle"></i> ${listing.error_status}</small>` : ''}
                    </div>
                    <div class="text-end">
                        <div class="text-white">$${listing.initial_price ? listing.initial_price.toFixed(6) : 'N/A'}</div>
                        <small class="${hasError ? 'text-warning' : 'text-success'}">${hasError ? 'Error' : listing.status}</small>
                    </div>
                </div>
            `;
        }).join('');
    }

    showPositionsError() {
        document.getElementById('positionsLoading').style.display = 'none';
        document.getElementById('positionsTable').style.display = 'none';
        document.getElementById('noPositions').innerHTML = `
            <div class="text-center text-warning py-4">
                <i class="fas fa-exclamation-triangle fa-3x mb-3"></i>
                <p>Error loading positions</p>
            </div>
        `;
        document.getElementById('noPositions').style.display = 'block';
    }

    showTradesError() {
        document.getElementById('tradesLoading').style.display = 'none';
        document.getElementById('tradesTable').innerHTML = `
            <div class="text-center text-warning py-4">
                <i class="fas fa-exclamation-triangle fa-3x mb-3"></i>
                <p>Error loading trades</p>
            </div>
        `;
    }

    async startBot() {
        try {
            // Use default configuration for simple start
            const defaultConfig = {
                testnet: true,
                scan_interval_seconds: 3,
                verbose: false,
                minimal_logging: false,
                require_buy_consent: true,
                require_sell_consent: true,
                consent_timeout_seconds: 60,
                simulate_new_listings: false,
                simulation_interval_seconds: 60,
                allocation_percentage: 10.0,
                max_trades_per_day: 10,
                profit_take_percentage: 50.0,
                stop_loss_percentage: 15.0,
                trailing_stop_percentage: 20.0,
                enable_notifications: false,
                telegram_bot_token: null,
                telegram_chat_id: null
            };

            const response = await fetch('/api/bot/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(defaultConfig)
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to start bot');
            }

            const result = await response.json();
            this.showNotification(result.message, 'success');
        } catch (error) {
            this.showNotification(`Error starting bot: ${error.message}`, 'error');
        }
    }

    async startBotWithConfig() {
        try {
            // Collect all configuration from the form
            const config = {
                // Basic Settings
                testnet: document.getElementById('testnetMode').value === 'true',
                scan_interval_seconds: parseInt(document.getElementById('scanIntervalSeconds').value),
                verbose: document.getElementById('verboseLogging').checked,
                minimal_logging: document.getElementById('minimalLogging').checked,
                
                // Consent Settings
                require_buy_consent: document.getElementById('requireBuyConsent').checked,
                require_sell_consent: document.getElementById('requireSellConsent').checked,
                consent_timeout_seconds: parseInt(document.getElementById('consentTimeoutSeconds').value),
                
                // Simulation Settings
                simulate_new_listings: document.getElementById('simulateNewListings').checked,
                simulation_interval_seconds: parseInt(document.getElementById('simulationIntervalSeconds').value),
                
                // Trading Settings
                allocation_percentage: parseFloat(document.getElementById('allocationPercentage').value),
                max_trades_per_day: parseInt(document.getElementById('maxTradesPerDay').value),
                profit_take_percentage: parseFloat(document.getElementById('profitTakePercentage').value),
                stop_loss_percentage: parseFloat(document.getElementById('stopLossPercentage').value),
                trailing_stop_percentage: parseFloat(document.getElementById('trailingStopPercentage').value),
                
                // Notification Settings
                enable_notifications: document.getElementById('enableNotifications').checked,
                telegram_bot_token: document.getElementById('telegramBotToken').value || null,
                telegram_chat_id: document.getElementById('telegramChatId').value || null
            };

            console.log('Starting bot with configuration:', config);

            const response = await fetch('/api/bot/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(config)
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to start bot');
            }

            const result = await response.json();
            
            // Show detailed success message
            let message = result.message;
            if (result.config) {
                message += `\n\nConfiguration:`;
                message += `\n• Mode: ${result.config.testnet ? 'Testnet' : 'Live'}`;
                message += `\n• Consent: ${result.config.consent_enabled ? 'Enabled' : 'Disabled'}`;
                message += `\n• Simulation: ${result.config.simulation_enabled ? 'Enabled' : 'Disabled'}`;
                message += `\n• Notifications: ${result.config.notifications_enabled ? 'Enabled' : 'Disabled'}`;
            }
            
            this.showNotification(message, 'success');
            
            // Close the modal
            const modal = bootstrap.Modal.getInstance(document.getElementById('configModal'));
            if (modal) {
                modal.hide();
            }
            
        } catch (error) {
            this.showNotification(`Error starting bot: ${error.message}`, 'error');
        }
    }

    async stopBot() {
        try {
            const response = await fetch('/api/bot/stop', { method: 'POST' });
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to stop bot');
            }

            const result = await response.json();
            this.showNotification(result.message, 'success');
        } catch (error) {
            this.showNotification(`Error stopping bot: ${error.message}`, 'error');
        }
    }

    async panicSell() {
        const confirmed = confirm(
            '⚠️ PANIC SELL CONFIRMATION\n\n' +
            'This will immediately sell ALL active positions at market price!\n\n' +
            'This action cannot be undone.\n\n' +
            'Are you absolutely sure you want to proceed?'
        );

        if (!confirmed) {
            return;
        }

        try {
            const panicBtn = document.getElementById('panicBtn');
            const originalText = panicBtn.innerHTML;
            panicBtn.disabled = true;
            panicBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> SELLING...';

            const response = await fetch('/api/bot/panic-sell', { method: 'POST' });
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to execute panic sell');
            }

            const result = await response.json();
            
            // Show detailed notification based on results
            const successful = parseInt(result.positions_closed) || 0;
            const failed = parseInt(result.positions_failed) || 0;
            const total = parseInt(result.total_positions) || 0;
            
            let notificationType = 'warning';
            let notificationMessage = result.message;
            
            if (failed > 0) {
                notificationType = 'error';
                notificationMessage += `\n\nFailed positions: ${failed}/${total}`;
                
                // If we have failed details, show them in a more detailed way
                if (result.failed_details && result.failed_details.length > 0) {
                    notificationMessage += '\n\nFailed positions:';
                    result.failed_details.forEach(failure => {
                        notificationMessage += `\n• ${failure.symbol}: ${failure.error}`;
                    });
                }
            } else if (successful > 0) {
                notificationType = 'success';
            }
            
            this.showNotification(notificationMessage, notificationType);

            panicBtn.disabled = false;
            panicBtn.innerHTML = originalText;

        } catch (error) {
            this.showNotification(`Error executing panic sell: ${error.message}`, 'error');
            const panicBtn = document.getElementById('panicBtn');
            panicBtn.disabled = false;
            panicBtn.innerHTML = '<i class="fas fa-exclamation-triangle"></i> PANIC SELL ALL';
        }
    }

    showConfigModal() {
        const modal = new bootstrap.Modal(document.getElementById('configModal'));
        modal.show();
        
        // Load both configurations when modal opens
        this.loadConfig();
        this.loadBotConfig();
    }

    updateConfigForm(config) {
        document.getElementById('allocationPercentage').value = config.allocation_percentage;
        document.getElementById('maxTradesPerDay').value = config.max_trades_per_day;
        document.getElementById('profitTakePercentage').value = config.profit_take_percentage;
        document.getElementById('stopLossPercentage').value = config.stop_loss_percentage;
        document.getElementById('trailingStopPercentage').value = config.trailing_stop_percentage;
        document.getElementById('scanIntervalSeconds').value = config.scan_interval_seconds;
        document.getElementById('minimalLogging').checked = config.minimal_logging;
    }

    updateBotConfigForm(config) {
        // Basic Settings
        document.getElementById('testnetMode').value = config.testnet.toString();
        document.getElementById('scanIntervalSeconds').value = config.scan_interval_seconds;
        document.getElementById('verboseLogging').checked = config.verbose;
        document.getElementById('minimalLogging').checked = config.minimal_logging;
        
        // Consent Settings
        document.getElementById('requireBuyConsent').checked = config.require_buy_consent;
        document.getElementById('requireSellConsent').checked = config.require_sell_consent;
        document.getElementById('consentTimeoutSeconds').value = config.consent_timeout_seconds;
        
        // Simulation Settings
        document.getElementById('simulateNewListings').checked = config.simulate_new_listings;
        document.getElementById('simulationIntervalSeconds').value = config.simulation_interval_seconds;
        
        // Trading Settings
        document.getElementById('allocationPercentage').value = config.allocation_percentage;
        document.getElementById('maxTradesPerDay').value = config.max_trades_per_day;
        document.getElementById('profitTakePercentage').value = config.profit_take_percentage;
        document.getElementById('stopLossPercentage').value = config.stop_loss_percentage;
        document.getElementById('trailingStopPercentage').value = config.trailing_stop_percentage;
        
        // Notification Settings
        document.getElementById('enableNotifications').checked = config.enable_notifications;
        document.getElementById('telegramBotToken').value = config.telegram_bot_token || '';
        document.getElementById('telegramChatId').value = config.telegram_chat_id || '';
    }

    async saveConfig() {
        try {
            // Collect all configuration from the form (same as startBotWithConfig)
            const config = {
                // Basic Settings
                testnet: document.getElementById('testnetMode').value === 'true',
                scan_interval_seconds: parseInt(document.getElementById('scanIntervalSeconds').value),
                verbose: document.getElementById('verboseLogging').checked,
                minimal_logging: document.getElementById('minimalLogging').checked,
                
                // Consent Settings
                require_buy_consent: document.getElementById('requireBuyConsent').checked,
                require_sell_consent: document.getElementById('requireSellConsent').checked,
                consent_timeout_seconds: parseInt(document.getElementById('consentTimeoutSeconds').value),
                
                // Simulation Settings
                simulate_new_listings: document.getElementById('simulateNewListings').checked,
                simulation_interval_seconds: parseInt(document.getElementById('simulationIntervalSeconds').value),
                
                // Trading Settings
                allocation_percentage: parseFloat(document.getElementById('allocationPercentage').value),
                max_trades_per_day: parseInt(document.getElementById('maxTradesPerDay').value),
                profit_take_percentage: parseFloat(document.getElementById('profitTakePercentage').value),
                stop_loss_percentage: parseFloat(document.getElementById('stopLossPercentage').value),
                trailing_stop_percentage: parseFloat(document.getElementById('trailingStopPercentage').value),
                
                // Notification Settings
                enable_notifications: document.getElementById('enableNotifications').checked,
                telegram_bot_token: document.getElementById('telegramBotToken').value || null,
                telegram_chat_id: document.getElementById('telegramChatId').value || null
            };

            console.log('Saving configuration:', config);

            const response = await fetch('/api/bot/config/save', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(config)
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to save configuration');
            }

            const result = await response.json();
            this.showNotification(result.message, 'success');

            const modal = bootstrap.Modal.getInstance(document.getElementById('configModal'));
            modal.hide();

        } catch (error) {
            this.showNotification(`Error saving configuration: ${error.message}`, 'error');
        }
    }

    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `alert alert-${this.getAlertClass(type)} alert-dismissible fade show position-fixed`;
        notification.style.cssText = 'top: 70px; right: 20px; z-index: 1050; min-width: 300px;';

        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        document.body.appendChild(notification);

        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 5000);
    }

    getAlertClass(type) {
        const classes = {
            'success': 'success',
            'error': 'danger',
            'warning': 'warning',
            'info': 'info'
        };
        return classes[type] || 'info';
    }

    getStatusBadgeClass(status) {
        const classes = {
            'open': 'bg-primary',
            'closed': 'bg-secondary',
            'filled': 'bg-success',
            'cancelled': 'bg-danger'
        };
        return classes[status.toLowerCase()] || 'bg-secondary';
    }

    formatDateTime(dateString) {
        try {
            const date = new Date(dateString);
            return date.toLocaleString();
        } catch (error) {
            return dateString;
        }
    }

    formatUptime(seconds) {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = seconds % 60;

        return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new SnipperBotDashboard();
});
