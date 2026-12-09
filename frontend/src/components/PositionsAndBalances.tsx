import React from 'react';
import { Wallet, ArrowLeftRight, AlertCircle, Shield } from 'lucide-react';
import { BalancesResponse, InventorySkew } from '../types';
import { useCurrency } from '../context/CurrencyContext';

interface PositionsAndBalancesProps {
  balances: BalancesResponse | null;
  skew: Record<string, InventorySkew> | null;
}

export const PositionsAndBalances: React.FC<PositionsAndBalancesProps> = ({ balances, skew }) => {
  const { formatMoney } = useCurrency();
  const allBalances = balances?.balances || {};
  const exchangeEntries = Object.entries(allBalances);

  const exchangeColorMap: Record<string, string> = {
    binance: 'text-amber-400',
    bybit: 'text-orange-400',
    okx: 'text-blue-400',
    kraken: 'text-purple-400',
    coinbase: 'text-sky-400'
  };

  return (
    <div className="bg-[#0f1520] border border-[#1e2638] rounded-xl p-5 shadow-lg">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#1e2638]">
        <div className="flex items-center gap-2">
          <Wallet className="w-4 h-4 text-emerald-400" />
          <h3 className="text-sm font-bold uppercase tracking-wider text-white">
            Exchange Balances & Inventory Skew
          </h3>
        </div>
        <div className="flex items-center gap-1.5 text-xs font-mono text-emerald-400/90 bg-emerald-500/10 px-2.5 py-1 rounded border border-emerald-500/20">
          <Shield className="w-3.5 h-3.5" />
          <span>10% Fee Buffer Enforced</span>
        </div>
      </div>

      {/* Skew Ratio Gauges */}
      <div className="mb-6 grid grid-cols-1 md:grid-cols-3 gap-4">
        {skew &&
          Object.values(skew).map((item) => {
            const isCritical = item.severity === 'CRITICAL_REBALANCE_NEEDED';
            const isModerate = item.severity === 'MODERATE_SKEW';

            return (
              <div
                key={item.asset}
                className="bg-[#121926] border border-[#1b2333] rounded-lg p-3 font-mono text-xs"
              >
                <div className="flex items-center justify-between mb-1.5">
                  <span className="font-bold text-white">{item.asset} Skew</span>
                  <span
                    className={`text-[10px] px-1.5 py-0.5 rounded font-bold ${
                      isCritical
                        ? 'bg-rose-500/20 text-rose-300'
                        : isModerate
                        ? 'bg-amber-500/20 text-amber-300'
                        : 'bg-emerald-500/20 text-emerald-300'
                    }`}
                  >
                    {item.severity}
                  </span>
                </div>

                <div className="flex items-center justify-between text-[11px] text-gray-400 mb-1">
                  <span>Binance: {item.binance_pct}%</span>
                  <span>Bybit: {item.bybit_pct}%</span>
                </div>

                <div className="w-full bg-[#1e2638] h-2 rounded-full overflow-hidden flex">
                  <div
                    className="bg-blue-500 h-full transition-all"
                    style={{ width: `${item.binance_pct}%` }}
                    title={`Binance: ${item.binance_pct}%`}
                  />
                  <div
                    className="bg-purple-500 h-full transition-all"
                    style={{ width: `${item.bybit_pct}%` }}
                    title={`Bybit: ${item.bybit_pct}%`}
                  />
                </div>
              </div>
            );
          })}
      </div>

      {/* Detailed Balances Grid Across Connected Exchanges */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {exchangeEntries.length === 0 ? (
          <div className="col-span-full py-6 text-center text-gray-500 font-mono text-xs">
            Loading exchange balances...
          </div>
        ) : (
          exchangeEntries.map(([exName, assets]) => {
            const exColor = exchangeColorMap[exName.toLowerCase()] || 'text-blue-400';
            return (
              <div key={exName} className="bg-[#121926] border border-[#1b2333] rounded-lg p-3">
                <div className={`text-xs font-bold uppercase ${exColor} mb-2 font-mono flex items-center justify-between`}>
                  <span>{exName} Account</span>
                  <span className="text-[10px] text-gray-400">10% Buffer Active</span>
                </div>
                <div className="space-y-1.5 font-mono text-xs max-h-48 overflow-y-auto">
                  {Object.entries(assets).map(([asset, data]) => {
                    const totalVal = data?.total ?? 0;
                    const usableVal = data?.usable_after_10pct_buffer ?? 0;
                    const isDollarPeggedAsset = ['USD', 'USDT', 'USDC', 'BUSD', 'FDUSD', 'DAI', 'TUSD'].includes(asset.toUpperCase());
                    const formattedTotal = isDollarPeggedAsset
                      ? formatMoney(totalVal)
                      : totalVal.toLocaleString();
                    const formattedUsable = isDollarPeggedAsset
                      ? formatMoney(usableVal)
                      : usableVal.toLocaleString();
                    return (
                      <div key={asset} className="flex justify-between items-center py-1 border-b border-[#1b2333]/60">
                        <span className="text-gray-300 font-bold">{asset}</span>
                        <div className="text-right">
                          <span className="text-white font-medium">{formattedTotal}</span>
                          <div className="text-[10px] text-gray-400">
                            usable: <span className="text-emerald-400">{formattedUsable}</span>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
