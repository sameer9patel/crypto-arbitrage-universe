import React, { useState, useEffect } from 'react';
import {
  Zap,
  Crosshair,
  TrendingUp,
  ArrowRight,
  ShieldCheck,
  Clock,
  DollarSign,
  Layers,
  Activity,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Send,
  SlidersHorizontal,
  ChevronDown,
  BarChart3
} from 'lucide-react';
import { api } from '../services/api';
import { SpreadOpportunity } from '../types';
import { useCurrency } from '../context/CurrencyContext';

interface MultiExchangeModuleProps {
  opportunities: SpreadOpportunity[];
  onRefresh?: () => void;
}

export const MultiExchangeArbitrageModule: React.FC<MultiExchangeModuleProps> = ({
  opportunities,
  onRefresh
}) => {
  const { currency, formatMoney, fromUsd, toUsd } = useCurrency();
  const [autoMode, setAutoMode] = useState<boolean>(true);
  const [modeLoading, setModeLoading] = useState<boolean>(false);
  const [executionLoading, setExecutionLoading] = useState<boolean>(false);
  const [feedbackMsg, setFeedbackMsg] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Manual terminal inputs
  const [selectedSymbol, setSelectedSymbol] = useState<string>('BTC/USDT');
  const [buyExchange, setBuyExchange] = useState<string>('bybit');
  const [sellExchange, setSellExchange] = useState<string>('binance');
  const [tradeQty, setTradeQty] = useState<number>(0.01);
  const [customBuyPrice, setCustomBuyPrice] = useState<string>('');
  const [customSellPrice, setCustomSellPrice] = useState<string>('');

  const supportedExchanges = [
    { id: 'binance', name: 'Binance', color: 'text-amber-400 border-amber-500/30 bg-amber-500/10' },
    { id: 'bybit', name: 'Bybit', color: 'text-orange-400 border-orange-500/30 bg-orange-500/10' },
    { id: 'okx', name: 'OKX', color: 'text-blue-400 border-blue-500/30 bg-blue-500/10' },
    { id: 'kraken', name: 'Kraken', color: 'text-purple-400 border-purple-500/30 bg-purple-500/10' },
    { id: 'coinbase', name: 'Coinbase', color: 'text-sky-400 border-sky-500/30 bg-sky-500/10' },
  ];

  const symbolsList = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'BNB/USDT', 'XRP/USDT', 'DOGE/USDT', 'ADA/USDT', 'AVAX/USDT'];

  // Fetch initial mode
  useEffect(() => {
    api.getTradingMode()
      .then((res) => setAutoMode(res.auto_mode))
      .catch(() => {});
  }, []);

  const handleToggleMode = async (targetAuto: boolean) => {
    if (targetAuto === autoMode) return;
    setModeLoading(true);
    setFeedbackMsg(null);
    try {
      const res = await api.setTradingMode(targetAuto);
      setAutoMode(res.auto_mode);
      setFeedbackMsg({
        type: 'success',
        text: `Switched execution mode to ${res.mode} MODE.`
      });
      if (onRefresh) onRefresh();
    } catch (e: any) {
      setFeedbackMsg({ type: 'error', text: e.message || 'Failed to switch trading mode' });
    } finally {
      setModeLoading(false);
    }
  };

  const handleSelectOpportunityForManual = (opp: SpreadOpportunity) => {
    setSelectedSymbol(opp.symbol);
    setBuyExchange(opp.buy_exchange);
    setSellExchange(opp.sell_exchange);
    setTradeQty(Number(opp.target_qty.toFixed(4)));
    setCustomBuyPrice(opp.buy_vwap.toFixed(2));
    setCustomSellPrice(opp.sell_vwap.toFixed(2));
    setFeedbackMsg({
      type: 'success',
      text: `Loaded ${opp.symbol} (${opp.buy_exchange.toUpperCase()} -> ${opp.sell_exchange.toUpperCase()}) into manual execution terminal.`
    });
  };

  const handleExecuteManualTrade = async (e: React.FormEvent) => {
    e.preventDefault();
    if (buyExchange === sellExchange) {
      setFeedbackMsg({ type: 'error', text: 'Buy and Sell exchanges must be distinct.' });
      return;
    }
    if (tradeQty <= 0) {
      setFeedbackMsg({ type: 'error', text: 'Trade quantity must be greater than 0.' });
      return;
    }

    setExecutionLoading(true);
    setFeedbackMsg(null);

    try {
      const payload = {
        symbol: selectedSymbol,
        buy_exchange: buyExchange,
        sell_exchange: sellExchange,
        target_qty: tradeQty,
        price_buy: customBuyPrice ? parseFloat(customBuyPrice) : undefined,
        price_sell: customSellPrice ? parseFloat(customSellPrice) : undefined
      };

      const result = await api.executeManualTrade(payload);

      if (result.status === 'SUCCESS') {
        setFeedbackMsg({
          type: 'success',
          text: `MANUAL TRADE EXECUTED: Bought on ${buyExchange.toUpperCase()} @ ${formatMoney(result.buy_price)} | Sold on ${sellExchange.toUpperCase()} @ ${formatMoney(result.sell_price)} | Net PnL: +${formatMoney(result.net_pnl)} (${result.latency_ms.toFixed(1)}ms)`
        });
        if (onRefresh) onRefresh();
      } else if (result.status === 'ORPHAN_HEDGED') {
        setFeedbackMsg({
          type: 'error',
          text: `ORPHAN LEG DETECTED & UNWOUND: Emergency market hedge unwound to protect capital. Net loss: -${formatMoney(result.loss)}.`
        });
      } else {
        setFeedbackMsg({
          type: 'error',
          text: `Trade Rejected: ${result.reason || result.status}`
        });
      }
    } catch (e: any) {
      setFeedbackMsg({ type: 'error', text: e.message || 'Execution failed' });
    } finally {
      setExecutionLoading(false);
    }
  };

  // Filter and sort top opportunities
  const oppList = Array.isArray(opportunities) ? opportunities : [];
  const rankedOpportunities = [...oppList]
    .sort((a, b) => (b.executable ? 1 : 0) - (a.executable ? 1 : 0) || (b.net_spread_pct || 0) - (a.net_spread_pct || 0))
    .slice(0, 10);

  // Pre-flight calculation for manual trade preview
  const matchingOpp = oppList.find(
    (o) => o.symbol === selectedSymbol && o.buy_exchange === buyExchange && o.sell_exchange === sellExchange
  );
  const previewBuyPrice = customBuyPrice ? (parseFloat(customBuyPrice) || 0) : (matchingOpp?.buy_vwap || 0);
  const previewSellPrice = customSellPrice ? (parseFloat(customSellPrice) || 0) : (matchingOpp?.sell_vwap || 0);
  const previewVolume = (tradeQty || 0) * (previewBuyPrice || 1);
  const previewGrossPnl = (previewSellPrice - previewBuyPrice) * (tradeQty || 0);
  const previewFees = previewVolume * 0.0020; // 0.1% + 0.1%
  const previewNetPnl = previewGrossPnl - previewFees;
  const previewNetSpreadPct = previewBuyPrice > 0 ? (((previewSellPrice - previewBuyPrice) / previewBuyPrice) * 100 - 0.20) : 0;

  return (
    <section className="bg-[#0e1422] border border-[#1e293b] rounded-2xl shadow-xl overflow-hidden space-y-0">
      {/* 1. Header with Mode Switcher */}
      <div className="p-5 border-b border-[#1e293b] bg-[#121929] flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-xl bg-blue-600/10 border border-blue-500/20 text-blue-400">
              <Layers className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white flex items-center gap-2">
                Multi-Exchange Arbitrage Engine
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-blue-500/10 border border-blue-500/20 text-blue-400 font-semibold">
                  5 EXCHANGES CONNECTED
                </span>
              </h2>
              <p className="text-xs text-gray-400 font-mono">
                Real-time L2 orderbook cross-matching across Binance, Bybit, OKX, Kraken & Coinbase
              </p>
            </div>
          </div>
        </div>

        {/* Dual Mode Switcher Toggle */}
        <div className="flex items-center gap-2 bg-[#0a0e17] p-1.5 rounded-xl border border-[#1e293b]">
          <button
            type="button"
            disabled={modeLoading}
            onClick={() => handleToggleMode(true)}
            className={`px-4 py-2 rounded-lg font-mono text-xs font-bold transition flex items-center gap-2 ${
              autoMode
                ? 'bg-emerald-600 text-white shadow-lg shadow-emerald-600/30'
                : 'text-gray-400 hover:text-gray-200'
            }`}
          >
            <Zap className={`w-3.5 h-3.5 ${autoMode ? 'text-amber-300' : ''}`} />
            ⚡ AUTO MODE
          </button>

          <button
            type="button"
            disabled={modeLoading}
            onClick={() => handleToggleMode(false)}
            className={`px-4 py-2 rounded-lg font-mono text-xs font-bold transition flex items-center gap-2 ${
              !autoMode
                ? 'bg-amber-600 text-white shadow-lg shadow-amber-600/30'
                : 'text-gray-400 hover:text-gray-200'
            }`}
          >
            <Crosshair className="w-3.5 h-3.5" />
            🎯 MANUAL MODE
          </button>
        </div>
      </div>

      {/* Mode Status Banner */}
      <div className={`px-6 py-2.5 border-b text-xs font-mono flex items-center justify-between ${
        autoMode
          ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-300'
          : 'bg-amber-500/10 border-amber-500/20 text-amber-300'
      }`}>
        <div className="flex items-center gap-2">
          <span className={`w-2 h-2 rounded-full animate-pulse ${autoMode ? 'bg-emerald-400' : 'bg-amber-400'}`}></span>
          <span className="font-semibold">
            {autoMode ? 'AUTO MODE ACTIVE:' : 'MANUAL MODE ACTIVE:'}
          </span>
          <span>
            {autoMode
              ? 'High-priority automatic execution is scanning 160+ cross-exchange pairs and routing profitable trades.'
              : 'Automatic trading paused. Select any shortlisted opportunity below or use the manual terminal to dispatch trades.'}
          </span>
        </div>
        <span className="text-[11px] opacity-75 font-mono">
          Parallel Inventory Mode B
        </span>
      </div>

      {/* Global Action Feedback Alert */}
      {feedbackMsg && (
        <div className={`px-6 py-3 border-b text-xs font-mono flex items-center justify-between ${
          feedbackMsg.type === 'success'
            ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
            : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
        }`}>
          <div className="flex items-center gap-2">
            {feedbackMsg.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 text-rose-400 flex-shrink-0" />
            )}
            <span>{feedbackMsg.text}</span>
          </div>
          <button
            onClick={() => setFeedbackMsg(null)}
            className="text-gray-400 hover:text-gray-200 text-xs"
          >
            ✕
          </button>
        </div>
      )}

      {/* 2. Connected 5-Exchange Matrix */}
      <div className="p-4 bg-[#0a0f18] border-b border-[#1e293b] flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="text-xs font-mono text-gray-400 uppercase font-semibold">Live Orderbook Matrix:</span>
          {supportedExchanges.map((ex) => (
            <div
              key={ex.id}
              className={`px-2.5 py-1 rounded-lg border text-xs font-mono font-bold uppercase flex items-center gap-1.5 ${ex.color}`}
            >
              <span className="w-1.5 h-1.5 rounded-full bg-current"></span>
              {ex.name}
            </div>
          ))}
        </div>
        <div className="text-xs font-mono text-gray-400 flex items-center gap-4">
          <span>Fee Deductions: <strong>0.20% Dual Taker</strong></span>
          <span>Slippage: <strong>VWAP L2 Walk</strong></span>
          <span>Latency Filter: <strong>&lt;500ms Staleness</strong></span>
        </div>
      </div>

      {/* 3. Main Split View: Top Ranked Opportunities Table + Manual Terminal */}
      <div className="p-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column (8 cols): Top Ranked Opportunities */}
        <div className="lg:col-span-8 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-mono uppercase tracking-wider text-gray-300 font-bold flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-blue-400" />
              Highest Spread Opportunities (Cross-Exchange Rank)
            </h3>
            <span className="text-xs text-gray-500 font-mono">
              Showing Top {rankedOpportunities.length} Shortlisted
            </span>
          </div>

          <div className="border border-[#1e293b] rounded-xl overflow-hidden bg-[#0c121e]">
            <table className="w-full text-left border-collapse text-xs font-mono">
              <thead>
                <tr className="border-b border-[#1e293b] bg-[#121929] text-gray-400 text-[11px] uppercase tracking-wider">
                  <th className="py-2.5 px-3">#</th>
                  <th className="py-2.5 px-3">Symbol</th>
                  <th className="py-2.5 px-3">Cross Route</th>
                  <th className="py-2.5 px-3 text-right">Buy VWAP</th>
                  <th className="py-2.5 px-3 text-right">Sell VWAP</th>
                  <th className="py-2.5 px-3 text-right">Gross Spread</th>
                  <th className="py-2.5 px-3 text-right">Net Spread</th>
                  <th className="py-2.5 px-3 text-center">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1e293b]/60">
                {rankedOpportunities.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="py-8 text-center text-gray-500 font-mono">
                      No profitable spreads detected above the 0.15% threshold right now.
                    </td>
                  </tr>
                ) : (
                  rankedOpportunities.map((opp, idx) => (
                    <tr
                      key={opp.id}
                      className={`hover:bg-[#151d2f] transition ${
                        opp.executable ? 'bg-transparent' : 'opacity-60 bg-black/20'
                      }`}
                    >
                      <td className="py-2.5 px-3 font-bold text-gray-400">
                        #{idx + 1}
                      </td>
                      <td className="py-2.5 px-3 font-bold text-white">
                        {opp.symbol}
                      </td>
                      <td className="py-2.5 px-3">
                        <div className="flex items-center gap-1.5 font-bold">
                          <span className="text-emerald-400 uppercase text-[11px] px-1.5 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20">
                            {opp.buy_exchange}
                          </span>
                          <ArrowRight className="w-3 h-3 text-gray-500" />
                          <span className="text-blue-400 uppercase text-[11px] px-1.5 py-0.5 rounded bg-blue-500/10 border border-blue-500/20">
                            {opp.sell_exchange}
                          </span>
                        </div>
                      </td>
                      <td className="py-2.5 px-3 text-right text-gray-300 font-medium">
                        {formatMoney(opp.buy_vwap ?? 0)}
                      </td>
                      <td className="py-2.5 px-3 text-right text-gray-300 font-medium">
                        {formatMoney(opp.sell_vwap ?? 0)}
                      </td>
                      <td className="py-2.5 px-3 text-right text-gray-400">
                        {(opp.gross_spread_pct ?? 0) >= 0 ? '+' : ''}{(opp.gross_spread_pct ?? 0).toFixed(2)}%
                      </td>
                      <td className="py-2.5 px-3 text-right font-bold">
                        <span className={`px-2 py-0.5 rounded text-xs ${
                          (opp.net_spread_pct ?? 0) > 0.5
                            ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30'
                            : (opp.net_spread_pct ?? 0) > 0
                            ? 'text-emerald-300'
                            : 'text-rose-400'
                        }`}>
                          {(opp.net_spread_pct ?? 0) >= 0 ? '+' : ''}{(opp.net_spread_pct ?? 0).toFixed(2)}%
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-center">
                        {autoMode ? (
                          <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 font-semibold font-mono">
                            Auto #{idx + 1}
                          </span>
                        ) : (
                          <button
                            type="button"
                            onClick={() => handleSelectOpportunityForManual(opp)}
                            className="px-2.5 py-1 rounded bg-amber-500/10 hover:bg-amber-500/20 border border-amber-500/30 text-amber-300 text-[11px] font-bold font-mono transition"
                          >
                            Trade Now
                          </button>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right Column (4 cols): Manual Trade Execution Terminal */}
        <div className="lg:col-span-4 space-y-4">
          <div className="p-4 rounded-xl border border-[#1e293b] bg-[#0c121e] space-y-4">
            <div className="flex items-center justify-between border-b border-[#1e293b] pb-3">
              <h3 className="text-xs font-mono uppercase tracking-wider text-amber-400 font-bold flex items-center gap-2">
                <Crosshair className="w-4 h-4" />
                Manual Arbitrage Terminal
              </h3>
              <span className={`text-[10px] font-mono px-2 py-0.5 rounded font-semibold ${
                autoMode ? 'bg-gray-500/10 text-gray-400 border border-gray-500/20' : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
              }`}>
                {autoMode ? 'MODE: AUTO' : 'MODE: MANUAL'}
              </span>
            </div>

            <form onSubmit={handleExecuteManualTrade} className="space-y-3.5">
              {/* Symbol */}
              <div>
                <label className="block text-[11px] font-mono uppercase text-gray-400 mb-1">
                  Trading Pair
                </label>
                <select
                  value={selectedSymbol}
                  onChange={(e) => setSelectedSymbol(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-[#121929] border border-[#1e293b] text-white text-xs font-mono focus:border-blue-500 focus:outline-none"
                >
                  {symbolsList.map((sym) => (
                    <option key={sym} value={sym}>{sym}</option>
                  ))}
                </select>
              </div>

              {/* Buy & Sell Exchanges */}
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-[11px] font-mono uppercase text-emerald-400 mb-1">
                    Buy Leg (Ex A)
                  </label>
                  <select
                    value={buyExchange}
                    onChange={(e) => setBuyExchange(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-[#121929] border border-[#1e293b] text-white text-xs font-mono focus:border-emerald-500 focus:outline-none uppercase"
                  >
                    {supportedExchanges.map((ex) => (
                      <option key={ex.id} value={ex.id}>{ex.name}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-mono uppercase text-blue-400 mb-1">
                    Sell Leg (Ex B)
                  </label>
                  <select
                    value={sellExchange}
                    onChange={(e) => setSellExchange(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-[#121929] border border-[#1e293b] text-white text-xs font-mono focus:border-blue-500 focus:outline-none uppercase"
                  >
                    {supportedExchanges.map((ex) => (
                      <option key={ex.id} value={ex.id}>{ex.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Trade Quantity */}
              <div>
                <label className="block text-[11px] font-mono uppercase text-gray-400 mb-1">
                  Quantity ({selectedSymbol.split('/')[0]})
                </label>
                <input
                  type="number"
                  step="any"
                  required
                  value={tradeQty}
                  onChange={(e) => setTradeQty(parseFloat(e.target.value) || 0)}
                  className="w-full px-3 py-2 rounded-lg bg-[#121929] border border-[#1e293b] text-white text-xs font-mono focus:border-blue-500 focus:outline-none"
                />
              </div>

              {/* Custom Prices (Optional Overrides) */}
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-[10px] font-mono text-gray-400 mb-0.5">
                    Buy Price Limit ({currency})
                  </label>
                  <input
                    type="number"
                    step="any"
                    value={customBuyPrice ? fromUsd(Number(customBuyPrice)) : ''}
                    onChange={(e) => {
                      const input = e.target.value;
                      setCustomBuyPrice(input ? String(toUsd(Number(input))) : '');
                    }}
                    placeholder="VWAP Auto"
                    className="w-full px-2.5 py-1.5 rounded-lg bg-[#121929] border border-[#1e293b] text-gray-200 text-xs font-mono focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-[10px] font-mono text-gray-400 mb-0.5">
                    Sell Price Limit ({currency})
                  </label>
                  <input
                    type="number"
                    step="any"
                    value={customSellPrice ? fromUsd(Number(customSellPrice)) : ''}
                    onChange={(e) => {
                      const input = e.target.value;
                      setCustomSellPrice(input ? String(toUsd(Number(input))) : '');
                    }}
                    placeholder="VWAP Auto"
                    className="w-full px-2.5 py-1.5 rounded-lg bg-[#121929] border border-[#1e293b] text-gray-200 text-xs font-mono focus:outline-none"
                  />
                </div>
              </div>

              {/* Pre-Flight Preview Calculation Card */}
              <div className="p-3 rounded-lg bg-[#080d16] border border-[#192233] space-y-2 text-xs font-mono">
                <div className="flex justify-between text-gray-400">
                  <span>Gross Spread:</span>
                  <span className={previewGrossPnl >= 0 ? 'text-gray-200' : 'text-rose-400'}>
                    {formatMoney(previewGrossPnl)}
                  </span>
                </div>
                <div className="flex justify-between text-gray-400">
                  <span>Dual Taker Fees (0.20%):</span>
                  <span className="text-amber-400">-{formatMoney(previewFees)}</span>
                </div>
                <div className="border-t border-[#192233] pt-1.5 flex justify-between font-bold">
                  <span className="text-gray-300">Est. Net Realized PnL:</span>
                  <span className={previewNetPnl >= 0 ? 'text-emerald-400' : 'text-rose-400'}>
                    {previewNetPnl >= 0 ? '+' : ''}{formatMoney(previewNetPnl)} ({previewNetSpreadPct.toFixed(2)}%)
                  </span>
                </div>
              </div>

              {/* Submit Manual Trade Button */}
              <button
                type="submit"
                disabled={executionLoading || buyExchange === sellExchange || tradeQty <= 0}
                className="w-full py-2.5 rounded-xl bg-amber-600 hover:bg-amber-500 text-white text-xs font-mono font-bold uppercase tracking-wider transition shadow-lg shadow-amber-600/25 flex items-center justify-center gap-2 disabled:opacity-50"
              >
                <Send className="w-4 h-4" />
                {executionLoading ? 'Executing Dual IOC Orders...' : 'Dispatch Manual Arbitrage'}
              </button>
            </form>
          </div>
        </div>
      </div>
    </section>
  );
};
