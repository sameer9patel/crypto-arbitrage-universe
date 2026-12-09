import React from 'react';
import { AlertTriangle, Info } from 'lucide-react';

export const PaperTradingBanner: React.FC = () => {
  return (
    <div className="bg-amber-950/30 border-y border-amber-500/20 px-6 py-2.5 text-xs text-amber-200/90 flex flex-col md:flex-row md:items-center justify-between gap-2">
      <div className="flex items-center gap-2">
        <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
        <span>
          <strong className="text-amber-300 font-semibold uppercase">Quantitative Reality Check:</strong>{' '}
          In production crypto markets, cross-exchange spreads are narrow (0.10% – 0.50%). Real execution requires deducting dual taker fees (0.20%), non-linear book walk slippage, and latency.
        </span>
      </div>
      <div className="flex items-center gap-1.5 text-gray-400 font-mono text-[11px] shrink-0">
        <Info className="w-3.5 h-3.5 text-blue-400" />
        <span>Mode: Parallel Inventory (Mode B) | Min Net Spread: 0.15%</span>
      </div>
    </div>
  );
};
