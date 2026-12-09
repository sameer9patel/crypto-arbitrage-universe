import React, { useState } from 'react';
import { X, Play, TrendingUp, AlertTriangle, Activity, BarChart2 } from 'lucide-react';
import { api } from '../services/api';
import { BacktestReport } from '../types';
import { useCurrency } from '../context/CurrencyContext';

interface BacktestModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const BacktestModal: React.FC<BacktestModalProps> = ({ isOpen, onClose }) => {
  const { currency, formatMoney, fromUsd, toUsd } = useCurrency();
  const [symbol, setSymbol] = useState('BTC/USDT');
  const [tradeSize, setTradeSize] = useState(500);
  const [latencyMs, setLatencyMs] = useState(35);
  const [numSnapshots, setNumSnapshots] = useState(150);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<BacktestReport | null>(null);

  if (!isOpen) return null;

  const handleRun = async () => {
    setLoading(true);
    try {
      const res = await api.runBacktest({
        symbol,
        trade_size_usd: tradeSize,
        initial_capital: 10000,
        latency_ms: latencyMs,
        num_snapshots: numSnapshots
      });
      setReport(res);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 overflow-y-auto">
      <div className="bg-[#101622] border border-[#232d42] rounded-xl max-w-2xl w-full shadow-2xl p-6 relative my-8">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-gray-400 hover:text-white transition"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-2.5 mb-4">
          <div className="p-2.5 rounded-lg bg-blue-600/20 text-blue-400 border border-blue-500/30">
            <Activity className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Historical Orderbook Replay Engine</h3>
            <p className="text-xs text-gray-400 font-mono">
              Simulates fills with realistic latency decay & taker fee deduction
            </p>
          </div>
        </div>

        {/* Configuration options */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5 font-mono text-xs">
          <div>
            <label className="text-gray-400 block mb-1">Symbol:</label>
            <select
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              className="w-full bg-[#161f2e] border border-[#26354f] rounded px-2.5 py-1.5 text-white"
            >
              <option value="BTC/USDT">BTC/USDT</option>
              <option value="ETH/USDT">ETH/USDT</option>
              <option value="SOL/USDT">SOL/USDT</option>
              <option value="BNB/USDT">BNB/USDT</option>
            </select>
          </div>

          <div>
            <label className="text-gray-400 block mb-1">Trade Size ({currency}):</label>
            <input
              type="number"
              value={fromUsd(tradeSize)}
              onChange={(e) => setTradeSize(toUsd(Number(e.target.value)))}
              className="w-full bg-[#161f2e] border border-[#26354f] rounded px-2.5 py-1.5 text-white"
            />
          </div>

          <div>
            <label className="text-gray-400 block mb-1">Latency (ms):</label>
            <input
              type="number"
              value={latencyMs}
              onChange={(e) => setLatencyMs(Number(e.target.value))}
              className="w-full bg-[#161f2e] border border-[#26354f] rounded px-2.5 py-1.5 text-white"
            />
          </div>

          <div>
            <label className="text-gray-400 block mb-1">Snapshots:</label>
            <input
              type="number"
              value={numSnapshots}
              onChange={(e) => setNumSnapshots(Number(e.target.value))}
              className="w-full bg-[#161f2e] border border-[#26354f] rounded px-2.5 py-1.5 text-white"
            />
          </div>
        </div>

        <button
          onClick={handleRun}
          disabled={loading}
          className="w-full mb-6 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 font-bold text-xs uppercase tracking-wider text-white transition flex items-center justify-center gap-2 disabled:opacity-50"
        >
          <Play className="w-4 h-4 fill-current" />
          {loading ? 'Replaying Orderbook Snapshots...' : 'Run Simulation'}
        </button>

        {/* Results */}
        {report && (
          <div className="bg-[#131b29] border border-[#1f2a3f] rounded-lg p-4 font-mono text-xs">
            <h4 className="font-bold text-gray-200 uppercase tracking-wider mb-3 flex items-center gap-2">
              <BarChart2 className="w-4 h-4 text-emerald-400" />
              Replay Results ({report.symbol})
            </h4>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
              <div className="bg-[#182335] p-2.5 rounded border border-[#24334c]">
                <div className="text-[10px] text-gray-400">Net Profit</div>
                <div className={`text-sm font-bold ${report.net_profit_usd >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {formatMoney(report.net_profit_usd)} ({report.net_return_pct}%)
                </div>
              </div>

              <div className="bg-[#182335] p-2.5 rounded border border-[#24334c]">
                <div className="text-[10px] text-gray-400">Total Fees Paid</div>
                <div className="text-sm font-bold text-rose-400">
                  -{formatMoney(report.total_fees_paid_usd)}
                </div>
              </div>

              <div className="bg-[#182335] p-2.5 rounded border border-[#24334c]">
                <div className="text-[10px] text-gray-400">Win Rate</div>
                <div className="text-sm font-bold text-blue-400">
                  {report.win_rate_pct}% ({report.winning_trades}/{report.total_trades_executed})
                </div>
              </div>

              <div className="bg-[#182335] p-2.5 rounded border border-[#24334c]">
                <div className="text-[10px] text-gray-400">Max Drawdown</div>
                <div className="text-sm font-bold text-amber-400">
                  {report.max_drawdown_pct}%
                </div>
              </div>
            </div>

            <div className="text-[11px] text-gray-400">
              Sharpe Ratio: <span className="text-white font-bold">{report.sharpe_ratio}</span> | Analyzed: <span className="text-white">{report.total_snapshots_analyzed}</span> L2 books
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
