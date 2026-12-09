import React, { useState, useEffect } from 'react';
import { Header } from './components/Header';
import { PaperTradingBanner } from './components/PaperTradingBanner';
import { SpreadsTable } from './components/SpreadsTable';
import { OrderBookDepth } from './components/OrderBookDepth';
import { PositionsAndBalances } from './components/PositionsAndBalances';
import { RiskDashboard } from './components/RiskDashboard';
import { MultiExchangeArbitrageModule } from './components/MultiExchangeArbitrageModule';
import { ExecutionLog } from './components/ExecutionLog';
import { DailyLedgerAndJournal } from './components/DailyLedgerAndJournal';
import { KillSwitchModal } from './components/KillSwitchModal';
import { BacktestModal } from './components/BacktestModal';
import { ApiKeyModal } from './components/ApiKeyModal';
import { ErrorBoundary } from './components/ErrorBoundary';
import { useWebSocket } from './hooks/useWebSocket';
import { api } from './services/api';
import { SpreadOpportunity, RiskStatus, BalancesResponse, InventorySkew, PnLRecord } from './types';
import { CurrencyProvider } from './context/CurrencyContext';

const AppContent: React.FC = () => {
  const {
    isConnected,
    latencyMs,
    latestSpreads,
    recentFills,
    killSwitchAlert,
    orphanAlert
  } = useWebSocket();

  const [activeSpreads, setActiveSpreads] = useState<SpreadOpportunity[]>([]);
  const [selectedSymbol, setSelectedSymbol] = useState<string>('BTC/USDT');
  const [riskStatus, setRiskStatus] = useState<RiskStatus | null>(null);
  const [balances, setBalances] = useState<BalancesResponse | null>(null);
  const [skew, setSkew] = useState<Record<string, InventorySkew> | null>(null);
  const [pnlHistory, setPnlHistory] = useState<PnLRecord[]>([]);
  const [orphans, setOrphans] = useState<any[]>([]);

  const [isKillSwitchModalOpen, setIsKillSwitchModalOpen] = useState(false);
  const [isBacktestModalOpen, setIsBacktestModalOpen] = useState(false);
  const [isApiKeyModalOpen, setIsApiKeyModalOpen] = useState(false);
  const [apiKeysCount, setApiKeysCount] = useState(0);

  // Initial load & periodic background sync for balances and risk status
  const refreshState = async () => {
    try {
      const [spreadsData, riskData, balancesData, skewData, pnlData, orphanData, keysData] = await Promise.all([
        api.getActiveSpreads(),
        api.getRiskStatus(),
        api.getBalances(),
        api.getInventorySkew(),
        api.getPnLHistory(30),
        api.getOrphanEvents(10),
        api.getApiKeys().catch(() => ({ count: 0, keys: [] }))
      ]);

      if (spreadsData?.opportunities) {
        setActiveSpreads(spreadsData.opportunities);
      }
      setRiskStatus(riskData);
      setBalances(balancesData);
      setSkew(skewData);
      setPnlHistory(pnlData?.recent_trades || []);
      setOrphans(orphanData || []);
      setApiKeysCount(keysData?.count || 0);
    } catch (e) {
      console.error('Failed to sync initial state:', e);
    }
  };

  useEffect(() => {
    refreshState();
    const interval = setInterval(refreshState, 3000);
    return () => clearInterval(interval);
  }, []);

  // Merge live WS spread ticks into table
  useEffect(() => {
    if (Object.keys(latestSpreads).length > 0) {
      setActiveSpreads((prev) => {
        const map = new Map(prev.map((o) => [`${o.symbol}_${o.buy_exchange}_${o.sell_exchange}`, o]));
        for (const [key, opp] of Object.entries(latestSpreads)) {
          map.set(key, opp);
        }
        const updated = Array.from(map.values());
        updated.sort((a, b) => (b.executable ? 1 : 0) - (a.executable ? 1 : 0) || b.net_spread_pct - a.net_spread_pct);
        return updated;
      });
    }
  }, [latestSpreads]);

  // Merge live WS fills
  useEffect(() => {
    if (recentFills.length > 0) {
      setPnlHistory((prev) => {
        const combined = [...recentFills, ...prev];
        const unique = Array.from(new Map(combined.map((m) => [m.id || m.pair_id || (m as any).trade_pair_id || String(Math.random()), m])).values());
        return unique.slice(0, 50);
      });
    }
  }, [recentFills]);

  // Handle kill-switch alerts
  useEffect(() => {
    if (killSwitchAlert) {
      setRiskStatus((prev) =>
        prev
          ? {
              ...prev,
              kill_switch_active: killSwitchAlert.active,
              kill_switch_reason: killSwitchAlert.reason
            }
          : null
      );
    }
  }, [killSwitchAlert]);

  // Handle orphan alerts
  useEffect(() => {
    if (orphanAlert) {
      setOrphans((prev) => [orphanAlert, ...prev]);
    }
  }, [orphanAlert]);

  return (
    <div className="min-h-screen bg-[#080c14] text-gray-100 flex flex-col font-sans">
      <Header
        wsConnected={isConnected}
        latencyMs={latencyMs}
        riskStatus={riskStatus}
        onOpenKillSwitchModal={() => setIsKillSwitchModalOpen(true)}
        onOpenBacktestModal={() => setIsBacktestModalOpen(true)}
        onOpenApiKeyModal={() => setIsApiKeyModalOpen(true)}
        configuredKeysCount={apiKeysCount}
      />

      <PaperTradingBanner />

      <main className="flex-1 p-6 space-y-6 max-w-[1600px] w-full mx-auto">
        {/* Multi-Exchange Arbitrage & Mode Controller (Auto vs Manual) */}
        <ErrorBoundary fallbackTitle="Multi-Exchange Arbitrage Module">
          <MultiExchangeArbitrageModule
            opportunities={activeSpreads}
            onRefresh={refreshState}
          />
        </ErrorBoundary>

        {/* Risk Limits & Daily Loss Section */}
        <ErrorBoundary fallbackTitle="Risk Dashboard">
          <RiskDashboard riskStatus={riskStatus} />
        </ErrorBoundary>

        {/* Live Net Spreads Scanner Table */}
        <ErrorBoundary fallbackTitle="Spreads Table">
          <SpreadsTable
            opportunities={activeSpreads}
            onSelectPair={(sym) => setSelectedSymbol(sym)}
            selectedSymbol={selectedSymbol}
          />
        </ErrorBoundary>

        {/* Dual Orderbook Depth Ladder for Selected Pair */}
        <ErrorBoundary fallbackTitle="Orderbook Depth Ladder">
          <OrderBookDepth symbol={selectedSymbol} />
        </ErrorBoundary>

        {/* Exchange Balances & Inventory Skew */}
        <ErrorBoundary fallbackTitle="Positions and Balances">
          <PositionsAndBalances balances={balances} skew={skew} />
        </ErrorBoundary>

        {/* Daily Accounting Ledger & Trading Journal */}
        <ErrorBoundary fallbackTitle="Daily Ledger and Journal">
          <DailyLedgerAndJournal />
        </ErrorBoundary>

        {/* Atomic Execution Log & Recent Fills */}
        <ErrorBoundary fallbackTitle="Execution Log">
          <ExecutionLog executions={pnlHistory} orphans={orphans} />
        </ErrorBoundary>
      </main>

      <footer className="border-t border-[#192233] py-4 px-6 text-center text-xs text-gray-500 font-mono">
        Crypto Arbitrage Universe • Parallel Inventory Mode B • Built with FastAPI, CCXT Unified Adapters, TimescaleDB & React
      </footer>

      {/* Modals */}
      <KillSwitchModal
        isOpen={isKillSwitchModalOpen}
        onClose={() => setIsKillSwitchModalOpen(false)}
        isKillSwitchActive={riskStatus?.kill_switch_active || false}
        killSwitchReason={riskStatus?.kill_switch_reason}
        onSuccess={refreshState}
      />

      <BacktestModal
        isOpen={isBacktestModalOpen}
        onClose={() => setIsBacktestModalOpen(false)}
      />

      <ApiKeyModal
        isOpen={isApiKeyModalOpen}
        onClose={() => setIsApiKeyModalOpen(false)}
        onKeysChanged={refreshState}
      />
    </div>
  );
};

export const App: React.FC = () => (
  <CurrencyProvider>
    <AppContent />
  </CurrencyProvider>
);
