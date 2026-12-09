import React from 'react';
import { ArrowRight, CheckCircle2, XCircle, Clock, Zap, Percent } from 'lucide-react';
import { SpreadOpportunity } from '../types';
import { useCurrency } from '../context/CurrencyContext';

interface SpreadsTableProps {
  opportunities: SpreadOpportunity[];
  onSelectPair?: (symbol: string) => void;
  selectedSymbol?: string;
}

export const SpreadsTable: React.FC<SpreadsTableProps> = ({
  opportunities,
  onSelectPair,
  selectedSymbol
}) => {
  const { formatMoney } = useCurrency();

  return (
    <div className="bg-[#0f1520] border border-[#1e2638] rounded-xl overflow-hidden shadow-lg">
      <div className="px-5 py-3.5 border-b border-[#1e2638] flex flex-wrap items-center justify-between gap-3 bg-[#131b29]">
        <div className="flex items-center gap-2">
          <Zap className="w-4 h-4 text-emerald-400" />
          <h2 className="text-sm font-bold uppercase tracking-wider text-white">
            Live Net Spreads Scanner
          </h2>
          <span className="text-xs font-mono text-gray-400">
            ({opportunities.length} pairs evaluated)
          </span>
        </div>
        <div className="text-xs font-mono text-gray-400 flex items-center gap-3">
          <span>Fee Aware (Taker 0.20% + VWAP Slippage)</span>
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping"></span>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs font-mono">
          <thead className="bg-[#101724] text-gray-400 border-b border-[#1b2333] select-none">
            <tr>
              <th className="py-2.5 px-4">Pair</th>
              <th className="py-2.5 px-4">Buy Leg (Exchange @ Ask)</th>
              <th className="py-2.5 px-4">Sell Leg (Exchange @ Bid)</th>
              <th className="py-2.5 px-4">Gross Spread</th>
              <th className="py-2.5 px-4">Fees + Slip</th>
              <th className="py-2.5 px-4">Net Spread</th>
              <th className="py-2.5 px-4">Orderbook Latency</th>
              <th className="py-2.5 px-4 text-right">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#172030]">
            {opportunities.map((opp) => {
              const isSelected = selectedSymbol === opp.symbol;
              const isProfitable = opp.net_spread_pct >= 0.15;
              const maxAge = Math.max(opp.buy_book_age_ms, opp.sell_book_age_ms);

              return (
                <tr
                  key={opp.id}
                  onClick={() => onSelectPair && onSelectPair(opp.symbol)}
                  className={`cursor-pointer transition hover:bg-[#151e2e] ${
                    isSelected ? 'bg-blue-950/20 border-l-2 border-blue-500' : ''
                  }`}
                >
                  {/* Symbol */}
                  <td className="py-3 px-4 font-bold text-white flex items-center gap-1.5">
                    {opp.symbol}
                  </td>

                  {/* Buy Leg */}
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-1.5">
                      <span className="px-1.5 py-0.5 rounded text-[10px] uppercase font-bold bg-blue-500/10 text-blue-400 border border-blue-500/20">
                        {opp.buy_exchange}
                      </span>
                      <span className="text-gray-200">
                        {formatMoney(opp.buy_top_ask ?? 0)}
                      </span>
                    </div>
                    <div className="text-[10px] text-gray-500">
                      VWAP: {formatMoney(opp.buy_vwap ?? 0)}
                    </div>
                  </td>

                  {/* Sell Leg */}
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-1.5">
                      <span className="px-1.5 py-0.5 rounded text-[10px] uppercase font-bold bg-purple-500/10 text-purple-400 border border-purple-500/20">
                        {opp.sell_exchange}
                      </span>
                      <span className="text-gray-200">
                        {formatMoney(opp.sell_top_bid ?? 0)}
                      </span>
                    </div>
                    <div className="text-[10px] text-gray-500">
                      VWAP: {formatMoney(opp.sell_vwap ?? 0)}
                    </div>
                  </td>

                  {/* Gross Spread */}
                  <td className="py-3 px-4 font-medium text-gray-300">
                    +{(opp.gross_spread_pct ?? 0).toFixed(3)}%
                  </td>

                  {/* Total Costs (Fees + Slippage) */}
                  <td className="py-3 px-4 text-gray-400 text-[11px]">
                    <span className="text-rose-400/90 font-medium">
                      -{((opp.fee_buy_pct ?? 0) + (opp.fee_sell_pct ?? 0) + (opp.slippage_buy_pct ?? 0) + (opp.slippage_sell_pct ?? 0)).toFixed(3)}%
                    </span>
                    <div className="text-[10px] text-gray-500">
                      fee: {((opp.fee_buy_pct ?? 0) + (opp.fee_sell_pct ?? 0)).toFixed(2)}% | slip: {((opp.slippage_buy_pct ?? 0) + (opp.slippage_sell_pct ?? 0)).toFixed(2)}%
                    </div>
                  </td>

                  {/* Net Spread */}
                  <td className="py-3 px-4">
                    <span
                      className={`inline-block px-2.5 py-1 rounded font-bold text-xs ${
                        isProfitable
                          ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                          : (opp.net_spread_pct ?? 0) > 0
                          ? 'bg-amber-500/10 text-amber-300 border border-amber-500/20'
                          : 'bg-rose-500/10 text-rose-400 border border-rose-500/20'
                      }`}
                    >
                      {(opp.net_spread_pct ?? 0) > 0 ? '+' : ''}
                      {(opp.net_spread_pct ?? 0).toFixed(3)}%
                    </span>
                  </td>

                  {/* Orderbook Staleness / Latency */}
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-1.5">
                      <Clock className="w-3 h-3 text-gray-500" />
                      <span className={maxAge > 400 ? 'text-amber-400' : 'text-gray-400'}>
                        {(maxAge ?? 0).toFixed(0)}ms
                      </span>
                    </div>
                  </td>

                  {/* Executable Status */}
                  <td className="py-3 px-4 text-right">
                    {opp.executable ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded font-bold text-[10px] bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
                        <CheckCircle2 className="w-3 h-3" />
                        EXECUTING (IOC)
                      </span>
                    ) : (
                      <span
                        title={opp.rejection_reason || 'Below Net Spread Threshold'}
                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] bg-gray-800 text-gray-400 border border-gray-700/60"
                      >
                        <XCircle className="w-3 h-3 text-gray-500" />
                        {opp.net_spread_pct < 0.15 ? 'BELOW 0.15%' : 'FILTERED'}
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
