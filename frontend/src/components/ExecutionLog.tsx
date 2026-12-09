import React from 'react';
import { Terminal, CheckCircle2, AlertOctagon, TrendingUp, Clock } from 'lucide-react';
import { PnLRecord } from '../types';
import { useCurrency } from '../context/CurrencyContext';

interface ExecutionLogProps {
  executions: PnLRecord[];
  orphans: any[];
}

export const ExecutionLog: React.FC<ExecutionLogProps> = ({ executions, orphans }) => {
  const { currency, formatMoney } = useCurrency();
  return (
    <div className="bg-[#0f1520] border border-[#1e2638] rounded-xl p-5 shadow-lg">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#1e2638]">
        <div className="flex items-center gap-2">
          <Terminal className="w-4 h-4 text-emerald-400" />
          <h3 className="text-sm font-bold uppercase tracking-wider text-white">
            Atomic Execution Log & Fills
          </h3>
        </div>
        <div className="text-xs font-mono text-gray-400">
          Mode B Simultaneous Two-Leg Trades
        </div>
      </div>

      {/* Orphaned Leg Alerts (if any) */}
      {orphans && orphans.length > 0 && (
        <div className="mb-4 space-y-2">
          {orphans.slice(0, 2).map((orp, idx) => (
            <div
              key={idx}
              className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/40 text-rose-300 font-mono text-xs flex items-start gap-2.5 animate-pulse"
            >
              <AlertOctagon className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
              <div>
                <span className="font-bold uppercase text-rose-200">
                  ORPHANED LEG UNWOUND: {orp.symbol}
                </span>
                <p className="text-rose-300/90 text-[11px] mt-0.5">{orp.message || orp.details}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Executions stream */}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs font-mono">
          <thead className="bg-[#121926] text-gray-400 border-b border-[#1b2333]">
            <tr>
              <th className="py-2 px-3">Time</th>
              <th className="py-2 px-3">Pair</th>
              <th className="py-2 px-3">Route</th>
              <th className="py-2 px-3">Qty</th>
              <th className="py-2 px-3">Net PnL ({currency})</th>
              <th className="py-2 px-3">Net Spread (%)</th>
              <th className="py-2 px-3">Latency</th>
              <th className="py-2 px-3 text-right">Result</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#172030]">
            {executions.length === 0 ? (
              <tr>
                <td colSpan={8} className="py-6 text-center text-gray-500 text-xs">
                  Awaiting first execution trigger from live spread engine...
                </td>
              </tr>
            ) : (
              executions.slice(0, 25).map((ex, i) => {
                const netPnl = typeof ex.net_pnl_usd === 'number' ? ex.net_pnl_usd : (typeof (ex as any).net_pnl === 'number' ? (ex as any).net_pnl : 0);
                const isProfit = netPnl >= 0;
                const qty = typeof ex.qty === 'number' ? ex.qty : 0;
                const netPnlPct = typeof ex.net_pnl_pct === 'number' ? ex.net_pnl_pct : 0;
                const latency = typeof ex.latency_ms === 'number' ? ex.latency_ms : 0;

                return (
                  <tr key={ex.id || (ex as any).trade_pair_id || i} className="hover:bg-[#141c2b] transition">
                    <td className="py-2.5 px-3 text-gray-500">
                      {ex.timestamp ? new Date(ex.timestamp).toLocaleTimeString() : 'now'}
                    </td>
                    <td className="py-2.5 px-3 font-bold text-white">{ex.symbol || 'N/A'}</td>
                    <td className="py-2.5 px-3 text-gray-300">
                      <span className="text-blue-400">{ex.buy_exchange || 'unknown'}</span>
                      <span className="text-gray-500"> → </span>
                      <span className="text-purple-400">{ex.sell_exchange || 'unknown'}</span>
                    </td>
                    <td className="py-2.5 px-3 text-gray-400">{qty.toFixed(4)}</td>
                    <td
                      className={`py-2.5 px-3 font-bold ${
                        isProfit ? 'text-emerald-400' : 'text-rose-400'
                      }`}
                    >
                      {isProfit ? '+' : ''}{formatMoney(netPnl)}
                    </td>
                    <td
                      className={`py-2.5 px-3 font-medium ${
                        isProfit ? 'text-emerald-400' : 'text-rose-400'
                      }`}
                    >
                      {isProfit ? '+' : ''}{netPnlPct.toFixed(3)}%
                    </td>
                    <td className="py-2.5 px-3 text-gray-400 flex items-center gap-1">
                      <Clock className="w-3 h-3 text-gray-500" />
                      {latency.toFixed(1)}ms
                    </td>
                    <td className="py-2.5 px-3 text-right">
                      <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                        <CheckCircle2 className="w-3 h-3" />
                        FILLED (DUAL)
                      </span>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
