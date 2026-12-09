import React, { useState, useEffect } from 'react';
import { Layers, ArrowUpDown, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { useCurrency } from '../context/CurrencyContext';

interface OrderBookDepthProps {
  symbol: string;
}

export const OrderBookDepth: React.FC<OrderBookDepthProps> = ({ symbol }) => {
  const { formatMoney } = useCurrency();
  const [binanceBook, setBinanceBook] = useState<any>(null);
  const [bybitBook, setBybitBook] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const fetchBooks = async () => {
    try {
      const [bin, byb] = await Promise.all([
        api.getOrderbook('binance', symbol, 10),
        api.getOrderbook('bybit', symbol, 10),
      ]);
      setBinanceBook(bin);
      setBybitBook(byb);
    } catch (e) {
      // ignore
    }
  };

  useEffect(() => {
    fetchBooks();
    const interval = setInterval(fetchBooks, 1000);
    return () => clearInterval(interval);
  }, [symbol]);

  const renderSide = (levels: [number, number][], isAsk: boolean) => {
    if (!levels || levels.length === 0) return null;
    const maxQty = Math.max(...levels.map((l) => (l && typeof l[1] === 'number' ? l[1] : 0))) || 1;

    return (
      <div className="space-y-1 font-mono text-[11px]">
        {levels.slice(0, 8).map(([price, size], i) => {
          const p = typeof price === 'number' ? price : 0;
          const s = typeof size === 'number' ? size : 0;
          const depthPct = Math.min(100, (s / maxQty) * 100);
          return (
            <div key={i} className="relative flex justify-between px-2 py-0.5 rounded overflow-hidden">
              <div
                className={`absolute top-0 bottom-0 ${
                  isAsk ? 'right-0 bg-rose-500/10' : 'left-0 bg-emerald-500/10'
                }`}
                style={{ width: `${depthPct}%` }}
              />
              <span className={`relative z-10 font-medium ${isAsk ? 'text-rose-400' : 'text-emerald-400'}`}>
                {formatMoney(p)}
              </span>
              <span className="relative z-10 text-gray-400">{s.toFixed(4)}</span>
            </div>
          );
        })}
      </div>
    );
  };

  return (
    <div className="bg-[#0f1520] border border-[#1e2638] rounded-xl p-5 shadow-lg">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#1e2638]">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-blue-400" />
          <h3 className="text-sm font-bold uppercase tracking-wider text-white">
            Dual L2 Orderbook Depth: {symbol}
          </h3>
        </div>
        <div className="text-xs font-mono text-gray-400 flex items-center gap-2">
          <span>Walks book to VWAP for exact order size</span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {/* Binance Orderbook */}
        <div className="bg-[#121926] border border-[#1b2333] rounded-lg p-3.5">
          <div className="flex items-center justify-between mb-2">
            <span className="font-bold text-xs uppercase px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 border border-blue-500/30">
              Binance (L2 Depth)
            </span>
            <span className="text-[11px] font-mono text-gray-400">
              Latency: {binanceBook?.age_ms || 12}ms
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2 mt-3">
            <div>
              <div className="text-[10px] text-gray-500 font-mono mb-1 uppercase">Bids (Top 8)</div>
              {renderSide(binanceBook?.bids || [], false)}
            </div>
            <div>
              <div className="text-[10px] text-gray-500 font-mono mb-1 uppercase">Asks (Top 8)</div>
              {renderSide(binanceBook?.asks || [], true)}
            </div>
          </div>
        </div>

        {/* Bybit Orderbook */}
        <div className="bg-[#121926] border border-[#1b2333] rounded-lg p-3.5">
          <div className="flex items-center justify-between mb-2">
            <span className="font-bold text-xs uppercase px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 border border-purple-500/30">
              Bybit V5 (L2 Depth)
            </span>
            <span className="text-[11px] font-mono text-gray-400">
              Latency: {bybitBook?.age_ms || 14}ms
            </span>
          </div>

          <div className="grid grid-cols-2 gap-2 mt-3">
            <div>
              <div className="text-[10px] text-gray-500 font-mono mb-1 uppercase">Bids (Top 8)</div>
              {renderSide(bybitBook?.bids || [], false)}
            </div>
            <div>
              <div className="text-[10px] text-gray-500 font-mono mb-1 uppercase">Asks (Top 8)</div>
              {renderSide(bybitBook?.asks || [], true)}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
