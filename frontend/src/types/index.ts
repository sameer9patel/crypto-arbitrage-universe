export interface SpreadOpportunity {
  id: string;
  symbol: string;
  buy_exchange: string;
  sell_exchange: string;
  target_qty: number;
  buy_top_ask: number;
  sell_top_bid: number;
  buy_vwap: number;
  sell_vwap: number;
  gross_spread: number;
  gross_spread_pct: number;
  fee_buy_pct: number;
  fee_sell_pct: number;
  slippage_buy_pct: number;
  slippage_sell_pct: number;
  withdrawal_cost_pct: number;
  fx_cost_pct: number;
  net_spread: number;
  net_spread_pct: number;
  executable: boolean;
  rejection_reason?: string;
  buy_book_age_ms: number;
  sell_book_age_ms: number;
  timestamp_ns: number;
}

export interface OrderItem {
  id: string;
  client_order_id: string;
  exchange: string;
  symbol: string;
  side: 'BUY' | 'SELL';
  type: string;
  price: number;
  quantity: number;
  filled_qty: number;
  status: string;
  leg: number;
  pair_order_id?: string;
  fee: number;
  fee_currency: string;
  latency_ms: number;
  is_paper: boolean;
  created_at: string;
}

export interface PnLRecord {
  id: string;
  pair_id: string;
  symbol: string;
  buy_exchange: string;
  sell_exchange: string;
  qty: number;
  buy_price: number;
  sell_price: number;
  gross_pnl_usd: number;
  fees_usd: number;
  net_pnl_usd: number;
  net_pnl_pct: number;
  is_paper: boolean;
  latency_ms: number;
  timestamp: string;
}

export interface RiskStatus {
  kill_switch_active: boolean;
  kill_switch_reason?: string;
  kill_switch_triggered_at?: number;
  circuit_breakers: Record<string, { paused: boolean; remaining_seconds: number }>;
  daily_pnl_usd: number;
  max_daily_loss_limit_usd: number;
  daily_loss_cushion_remaining_usd: number;
  total_equity_usd: number;
  open_orders_count: number;
  max_open_orders: number;
  limits: {
    min_net_spread_pct: number;
    max_position_pct: number;
    max_exposure_exchange_pct: number;
    max_daily_loss_pct: number;
    max_slippage_tolerance_pct: number;
    min_balance_buffer_pct: number;
    orderbook_staleness_max_ms: number;
  };
}

export interface BalanceAsset {
  free: number;
  locked: number;
  total: number;
  usable_after_10pct_buffer: number;
  usd_value: number;
}

export interface BalancesResponse {
  balances: Record<string, Record<string, BalanceAsset>>;
  fee_buffer_reserved_pct: number;
}

export interface InventorySkew {
  asset: string;
  binance_total: number;
  bybit_total: number;
  binance_pct: number;
  bybit_pct: number;
  severity: 'BALANCED' | 'MODERATE_SKEW' | 'CRITICAL_REBALANCE_NEEDED';
}

export interface JournalEntry {
  id: string;
  trade_pair_id: string;
  symbol: string;
  buy_exchange: string;
  sell_exchange: string;
  qty: number;
  buy_price: number;
  sell_price: number;
  gross_spread_pct: number;
  net_spread_pct: number;
  gross_pnl_usd: number;
  fees_usd: number;
  net_pnl_usd: number;
  latency_ms: number;
  outcome_tag: 'WIN_ARBITRAGE' | 'SLIPPAGE_LOSS' | 'ORPHAN_HEDGED' | 'SCRATCH' | string;
  reflection_notes: string;
  system_analysis: string;
  tags: string;
  timestamp: string;
}

export interface DailyLedger {
  date: string;
  starting_equity_usd: number;
  ending_equity_usd: number;
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate_pct: number;
  gross_pnl_usd: number;
  total_fees_usd: number;
  net_pnl_usd: number;
  volume_usd: number;
  avg_latency_ms: number;
  summary_notes?: string;
}

export interface BacktestReport {
  symbol: string;
  total_snapshots_analyzed: number;
  total_opportunities_detected: number;
  total_trades_executed: number;
  winning_trades: number;
  losing_trades: number;
  win_rate_pct: number;
  gross_profit_usd: number;
  total_fees_paid_usd: number;
  net_profit_usd: number;
  net_return_pct: number;
  max_drawdown_pct: number;
  sharpe_ratio: number;
  avg_latency_ms: number;
  trades: any[];
}

export interface ExchangeApiKey {
  id: string;
  exchange: string;
  label: string;
  api_key_masked: string;
  testnet: boolean;
  is_active: boolean;
  permissions: string;
  has_withdrawal: boolean;
  ip_whitelist: string;
  status: string;
  created_at: string;
  last_rotated_at: string;
  days_since_rotation: number;
  days_until_rotation: number;
  rotation_warning: boolean;
  last_tested_at: string | null;
}

export interface SupportedExchange {
  id: string;
  name: string;
  requires_passphrase: boolean;
  has_testnet: boolean;
  doc_url: string;
  rate_limit_info: string;
  ip_whitelist_supported: boolean;
}

export interface SupportedExchangesResponse {
  supported_exchanges: SupportedExchange[];
  static_egress_ip: string;
  security_policy: {
    encryption: string;
    required_permissions: string;
    forbidden_permissions: string;
    rotation_interval_days: number;
    hot_swap_enabled: boolean;
  };
}

export interface CreateApiKeyPayload {
  exchange: string;
  label: string;
  api_key: string;
  api_secret: string;
  passphrase?: string;
  testnet: boolean;
  has_withdrawal: boolean;
  totp_code: string;
  ip_whitelist?: string;
}

