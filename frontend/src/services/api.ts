import { SpreadOpportunity, OrderItem, PnLRecord, RiskStatus, BalancesResponse, InventorySkew, BacktestReport } from '../types';

const API_BASE = '/api/v1';

export const api = {
  async getActiveSpreads(): Promise<{ count: number; min_net_spread_threshold_pct: number; opportunities: SpreadOpportunity[] }> {
    const res = await fetch(`${API_BASE}/spreads/active`);
    if (!res.ok) throw new Error('Failed to fetch active spreads');
    return res.json();
  },

  async getOrderbook(exchange: string, symbol: string, depth = 20) {
    const res = await fetch(`${API_BASE}/spreads/orderbook?exchange=${exchange}&symbol=${encodeURIComponent(symbol)}&depth=${depth}`);
    if (!res.ok) throw new Error('Failed to fetch orderbook');
    return res.json();
  },

  async getRiskStatus(): Promise<RiskStatus> {
    const res = await fetch(`${API_BASE}/risk/status`);
    if (!res.ok) throw new Error('Failed to fetch risk status');
    return res.json();
  },

  async triggerKillSwitch(reason: string, actor = 'dashboard-user'): Promise<any> {
    const res = await fetch(`${API_BASE}/risk/kill-switch/trigger`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reason, actor }),
    });
    return res.json();
  },

  async resetKillSwitch(totp_code: string, actor = 'admin'): Promise<any> {
    const res = await fetch(`${API_BASE}/risk/kill-switch/reset`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ totp_code, actor }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to reset kill switch');
    }
    return res.json();
  },

  async getBalances(): Promise<BalancesResponse> {
    const res = await fetch(`${API_BASE}/balances/`);
    if (!res.ok) throw new Error('Failed to fetch balances');
    return res.json();
  },

  async getInventorySkew(): Promise<Record<string, InventorySkew>> {
    const res = await fetch(`${API_BASE}/balances/skew`);
    if (!res.ok) throw new Error('Failed to fetch skew');
    return res.json();
  },

  async getOrderHistory(limit = 30): Promise<OrderItem[]> {
    const res = await fetch(`${API_BASE}/orders/history?limit=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch order history');
    return res.json();
  },

  async getPnLHistory(limit = 30): Promise<{
    total_net_pnl_usd: number;
    total_fees_usd: number;
    total_trades_count: number;
    successful_trades_count: number;
    orphaned_legs_count: number;
    recent_trades: PnLRecord[];
  }> {
    const res = await fetch(`${API_BASE}/orders/pnl?limit=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch PnL');
    return res.json();
  },

  async getOrphanEvents(limit = 20): Promise<any[]> {
    const res = await fetch(`${API_BASE}/orders/orphans?limit=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch orphan events');
    return res.json();
  },

  async runBacktest(params: { symbol: string; trade_size_usd: number; initial_capital: number; latency_ms: number; num_snapshots: number }): Promise<BacktestReport> {
    const res = await fetch(`${API_BASE}/backtest/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    if (!res.ok) throw new Error('Failed to execute backtest');
    return res.json();
  },

  async getJournalEntries(limit = 50, tag?: string): Promise<{ count: number; entries: any[] }> {
    const url = tag ? `${API_BASE}/journal/entries?limit=${limit}&tag=${tag}` : `${API_BASE}/journal/entries?limit=${limit}`;
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to fetch journal entries');
    return res.json();
  },

  async getDailyLedger(limit = 30): Promise<{ count: number; ledgers: any[] }> {
    const res = await fetch(`${API_BASE}/journal/daily-ledger?limit=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch daily ledger');
    return res.json();
  },

  getLedgerCsvUrl(): string {
    return `${API_BASE}/journal/export-csv`;
  },

  async getApiKeys(): Promise<{ count: number; keys: import('../types').ExchangeApiKey[] }> {
    const res = await fetch(`${API_BASE}/keys`);
    if (!res.ok) throw new Error('Failed to fetch configured API keys');
    return res.json();
  },

  async getSupportedExchanges(): Promise<import('../types').SupportedExchangesResponse> {
    const res = await fetch(`${API_BASE}/keys/supported-exchanges`);
    if (!res.ok) throw new Error('Failed to fetch supported exchanges');
    return res.json();
  },

  async createApiKey(payload: import('../types').CreateApiKeyPayload): Promise<any> {
    const res = await fetch(`${API_BASE}/keys`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to register API key');
    }
    return res.json();
  },

  async testApiKeyConnection(keyId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/keys/${keyId}/test`, {
      method: 'POST',
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Connection test failed');
    }
    return res.json();
  },

  async toggleApiKey(keyId: string): Promise<any> {
    const res = await fetch(`${API_BASE}/keys/${keyId}/toggle`, {
      method: 'PATCH',
    });
    if (!res.ok) throw new Error('Failed to toggle API key status');
    return res.json();
  },

  async deleteApiKey(keyId: string, totpCode: string): Promise<any> {
    const res = await fetch(`${API_BASE}/keys/${keyId}`, {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ totp_code: totpCode }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to revoke API key');
    }
    return res.json();
  },

  async getTradingMode(): Promise<{ auto_mode: boolean; mode: 'AUTO' | 'MANUAL'; description: string }> {
    const res = await fetch(`${API_BASE}/orders/mode`);
    if (!res.ok) throw new Error('Failed to fetch trading mode');
    return res.json();
  },

  async setTradingMode(auto_mode: boolean): Promise<{ success: boolean; auto_mode: boolean; mode: 'AUTO' | 'MANUAL'; message: string }> {
    const res = await fetch(`${API_BASE}/orders/mode`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ auto_mode }),
    });
    if (!res.ok) throw new Error('Failed to switch trading mode');
    return res.json();
  },

  async executeManualTrade(params: {
    symbol: string;
    buy_exchange: string;
    sell_exchange: string;
    target_qty: number;
    price_buy?: number;
    price_sell?: number;
  }): Promise<any> {
    const res = await fetch(`${API_BASE}/orders/execute-manual`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Manual arbitrage execution failed');
    }
    return res.json();
  }
};
