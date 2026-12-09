import React from 'react';
import { ShieldAlert, ShieldCheck, Zap, Activity, RefreshCw, Key } from 'lucide-react';
import { RiskStatus } from '../types';
import { useCurrency } from '../context/CurrencyContext';

interface HeaderProps {
  wsConnected: boolean;
  latencyMs: number;
  riskStatus: RiskStatus | null;
  onOpenKillSwitchModal: () => void;
  onOpenBacktestModal: () => void;
  onOpenApiKeyModal: () => void;
  configuredKeysCount?: number;
}

export const Header: React.FC<HeaderProps> = ({
  wsConnected,
  latencyMs,
  riskStatus,
  onOpenKillSwitchModal,
  onOpenBacktestModal,
  onOpenApiKeyModal,
  configuredKeysCount = 0
}) => {
  const isKillSwitchActive = riskStatus?.kill_switch_active || false;
  const { currency, rate, rateDate, rateError, setCurrency } = useCurrency();

  return (
    <header className="border-b border-[#1e2638] bg-[#0d121c]/90 backdrop-blur sticky top-0 z-40 px-6 py-3.5">
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        {/* Left branding */}
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-blue-600/20 border border-blue-500/30 text-blue-400">
            <Zap className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2.5">
              <h1 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
                Crypto Arbitrage Universe
                <span className="text-xs px-2 py-0.5 rounded font-mono font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  HFT EXECUTION ENGINE
                </span>
              </h1>
            </div>
            <p className="text-xs text-gray-400 font-mono">
              Binance & Bybit L2 Dual-Leg Parallel Inventory Router (Mode B)
            </p>
          </div>
        </div>

        {/* Center / Right status metrics & controls */}
        <div className="flex flex-wrap items-center gap-3">
          {/* Display currency toggle; exchange and accounting values remain USD-based. */}
          <div className="flex items-center gap-2 rounded-lg border border-[#29354d] bg-[#1a2233] px-2 py-1.5">
            <div className="flex rounded-md bg-[#0d121c] p-0.5">
              {(['USD', 'INR'] as const).map((option) => (
                <button
                  key={option}
                  type="button"
                  disabled={option === 'INR' && rate === null}
                  onClick={() => setCurrency(option)}
                  aria-pressed={currency === option}
                  className={`rounded px-2 py-1 text-xs font-mono font-bold transition ${
                    currency === option
                      ? 'bg-blue-600 text-white'
                      : 'text-gray-400 hover:text-gray-200 disabled:cursor-not-allowed disabled:opacity-40'
                  }`}
                >
                  {option}
                </button>
              ))}
            </div>
            <span
              className="text-[10px] font-mono text-gray-400"
              title={rateError ? 'Live reference exchange rate is unavailable.' : `Indicative ECB reference rate dated ${rateDate || 'loading'}. Trading remains USD-based.`}
            >
              {rate === null
                ? (rateError ? 'Rate unavailable' : 'Loading rate...')
                : `1 USD ≈ ₹${rate.toFixed(2)}${rateDate ? ` · ${rateDate}` : ''}`}
            </span>
          </div>

          {/* Paper Trading Mode Badge */}
          <div className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs font-mono font-medium">
            <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse"></span>
            PAPER TRADING (SIMULATION)
          </div>

          {/* WebSocket Status */}
          <div className="flex items-center gap-2 px-3 py-1 rounded bg-[#161c28] border border-[#232c3d] text-xs font-mono">
            <span
              className={`w-2 h-2 rounded-full ${
                wsConnected ? 'bg-emerald-400 shadow-[0_0_8px_#10b981]' : 'bg-rose-500'
              }`}
            ></span>
            <span className="text-gray-300">
              {wsConnected ? 'WS LIVE' : 'CONNECTING...'}
            </span>
            <span className="text-gray-500">|</span>
            <span className={latencyMs < 50 ? 'text-emerald-400' : 'text-amber-400'}>
              {latencyMs}ms RTT
            </span>
          </div>

          {/* API Keys Configuration Button */}
          <button
            onClick={onOpenApiKeyModal}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1a2233] hover:bg-[#232c3f] border border-[#29354d] text-xs font-medium text-gray-200 transition"
            title="Configure exchange API keys for automated order execution"
          >
            <Key className="w-3.5 h-3.5 text-amber-400" />
            <span>Exchange Keys</span>
            {configuredKeysCount > 0 && (
              <span className="px-1.5 py-0.2 rounded-full text-[10px] font-mono bg-blue-500/20 text-blue-400 border border-blue-500/30">
                {configuredKeysCount}
              </span>
            )}
          </button>

          {/* Backtest Button */}
          <button
            onClick={onOpenBacktestModal}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1a2233] hover:bg-[#232c3f] border border-[#29354d] text-xs font-medium text-gray-200 transition"
          >
            <Activity className="w-3.5 h-3.5 text-blue-400" />
            Historical Backtest
          </button>

          {/* EMERGENCY KILL SWITCH BUTTON */}
          <button
            onClick={onOpenKillSwitchModal}
            className={`flex items-center gap-2 px-4 py-1.5 rounded-lg font-bold text-xs uppercase tracking-wider transition shadow-lg ${
              isKillSwitchActive
                ? 'bg-rose-600 hover:bg-rose-500 text-white animate-pulse shadow-rose-600/30'
                : 'bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/40 hover:border-rose-500'
            }`}
          >
            <ShieldAlert className="w-4 h-4" />
            {isKillSwitchActive ? 'HALTED (CLICK TO RESET)' : 'KILL-SWITCH (HALT)'}
          </button>
        </div>
      </div>
    </header>
  );
};
