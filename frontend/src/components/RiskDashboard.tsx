import React from 'react';
import { Gauge } from 'lucide-react';
import { RiskStatus } from '../types';
import { useCurrency } from '../context/CurrencyContext';

interface RiskDashboardProps {
  riskStatus: RiskStatus | null;
}

export const RiskDashboard: React.FC<RiskDashboardProps> = ({ riskStatus }) => {
  const { formatMoney } = useCurrency();
  if (!riskStatus) return null;

  const dailyPnL = riskStatus.daily_pnl_usd;
  const maxDailyLoss = riskStatus.max_daily_loss_limit_usd;
  const pnlPercentOfMaxLoss = Math.min(100, Math.max(0, (-dailyPnL / maxDailyLoss) * 100));

  return (
    <div className="bg-[#0f1520] border border-[#1e2638] rounded-xl p-5 shadow-lg">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#1e2638]">
        <div className="flex items-center gap-2">
          <Gauge className="w-4 h-4 text-rose-400" />
          <h3 className="text-sm font-bold uppercase tracking-wider text-white">
            Risk & Hard Limits Monitor
          </h3>
        </div>
        <span className="text-xs font-mono text-gray-400">
          Enforced Server-Side (Zero Bypass)
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-4">
        {/* Daily Drawdown vs 3% Cap */}
        <div className="bg-[#121926] border border-[#1b2333] rounded-lg p-3 font-mono">
          <div className="text-[11px] text-gray-400 mb-1 flex justify-between">
            <span>Daily PnL / Drawdown</span>
            <span>Cap: -{formatMoney(maxDailyLoss)}</span>
          </div>
          <div
            className={`text-lg font-bold ${
              dailyPnL >= 0 ? 'text-emerald-400' : 'text-rose-400'
            }`}
          >
            {dailyPnL >= 0 ? '+' : ''}{formatMoney(dailyPnL)}
          </div>
          <div className="mt-2 w-full bg-[#1e2638] h-1.5 rounded-full overflow-hidden">
            <div
              className={`h-full transition-all ${
                pnlPercentOfMaxLoss > 70 ? 'bg-rose-500' : 'bg-amber-400'
              }`}
              style={{ width: `${dailyPnL < 0 ? pnlPercentOfMaxLoss : 0}%` }}
            />
          </div>
          <div className="text-[10px] text-gray-500 mt-1">
            Kill-switch triggers at 3.0% daily loss
          </div>
        </div>

        {/* Max Concurrent Orders */}
        <div className="bg-[#121926] border border-[#1b2333] rounded-lg p-3 font-mono">
          <div className="text-[11px] text-gray-400 mb-1 flex justify-between">
            <span>Active Open Orders</span>
            <span>Cap: {riskStatus.max_open_orders}</span>
          </div>
          <div className="text-lg font-bold text-white">
            {riskStatus.open_orders_count}{' '}
            <span className="text-xs text-gray-500 font-normal">/ {riskStatus.max_open_orders}</span>
          </div>
          <div className="mt-2 w-full bg-[#1e2638] h-1.5 rounded-full overflow-hidden">
            <div
              className="bg-blue-500 h-full"
              style={{ width: `${(riskStatus.open_orders_count / riskStatus.max_open_orders) * 100}%` }}
            />
          </div>
          <div className="text-[10px] text-gray-500 mt-1">
            IOC / FOK Limit orders only
          </div>
        </div>

        {/* Max Position per Symbol (2%) */}
        <div className="bg-[#121926] border border-[#1b2333] rounded-lg p-3 font-mono">
          <div className="text-[11px] text-gray-400 mb-1 flex justify-between">
            <span>Max Symbol Cap</span>
            <span>{riskStatus.limits.max_position_pct}%</span>
          </div>
          <div className="text-lg font-bold text-white">
            {formatMoney(riskStatus.total_equity_usd * (riskStatus.limits.max_position_pct / 100))}
          </div>
          <div className="text-[10px] text-gray-500 mt-3">
            Equity baseline: {formatMoney(riskStatus.total_equity_usd)}
          </div>
        </div>

        {/* Max Slippage Tolerance (0.30%) */}
        <div className="bg-[#121926] border border-[#1b2333] rounded-lg p-3 font-mono">
          <div className="text-[11px] text-gray-400 mb-1 flex justify-between">
            <span>Max Slippage Cap</span>
            <span>{riskStatus.limits.max_slippage_tolerance_pct}%</span>
          </div>
          <div className="text-lg font-bold text-amber-400">
            0.30%
          </div>
          <div className="text-[10px] text-gray-500 mt-3">
            Orders abort if book walk exceeds cap
          </div>
        </div>
      </div>
    </div>
  );
};
