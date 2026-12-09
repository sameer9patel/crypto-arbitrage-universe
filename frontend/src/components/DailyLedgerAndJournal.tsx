import React, { useState, useEffect } from 'react';
import { BookOpen, Calendar, Download, Filter, Tag, CheckCircle2, AlertOctagon, HelpCircle, TrendingUp, DollarSign } from 'lucide-react';
import { JournalEntry, DailyLedger } from '../types';
import { api } from '../services/api';
import { useCurrency } from '../context/CurrencyContext';

export const DailyLedgerAndJournal: React.FC = () => {
  const { currency, formatMoney } = useCurrency();
  const [activeTab, setActiveTab] = useState<'ledger' | 'journal'>('ledger');
  const [ledgers, setLedgers] = useState<DailyLedger[]>([]);
  const [entries, setEntries] = useState<JournalEntry[]>([]);
  const [selectedTag, setSelectedTag] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [ledgerData, journalData] = await Promise.all([
        api.getDailyLedger(30),
        api.getJournalEntries(50, selectedTag || undefined),
      ]);
      setLedgers(ledgerData.ledgers || []);
      setEntries(journalData.entries || []);
    } catch (e) {
      console.error('Failed to fetch journal/ledger:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval);
  }, [selectedTag]);

  // Today's summary
  const todayLedger = ledgers[0] || {
    date: new Date().toISOString().split('T')[0],
    starting_equity_usd: 100000,
    ending_equity_usd: 100000,
    total_trades: 0,
    winning_trades: 0,
    losing_trades: 0,
    win_rate_pct: 0,
    gross_pnl_usd: 0,
    total_fees_usd: 0,
    net_pnl_usd: 0,
    volume_usd: 0,
    avg_latency_ms: 0,
  };

  return (
    <div className="bg-[#0f1520] border border-[#1e2638] rounded-xl overflow-hidden shadow-lg">
      {/* Header and Tab Selector */}
      <div className="px-5 py-3.5 border-b border-[#1e2638] flex flex-wrap items-center justify-between gap-3 bg-[#131b29]">
        <div className="flex items-center gap-3">
          <div className="flex bg-[#0c1017] p-1 rounded-lg border border-[#1f293d]">
            <button
              onClick={() => setActiveTab('ledger')}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-bold transition ${
                activeTab === 'ledger'
                  ? 'bg-blue-600 text-white shadow'
                  : 'text-gray-400 hover:text-gray-200'
              }`}
            >
              <Calendar className="w-3.5 h-3.5" />
              Daily Accounting Ledger
            </button>
            <button
              onClick={() => setActiveTab('journal')}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-bold transition ${
                activeTab === 'journal'
                  ? 'bg-blue-600 text-white shadow'
                  : 'text-gray-400 hover:text-gray-200'
              }`}
            >
              <BookOpen className="w-3.5 h-3.5" />
              Trading Journal & Reflections
            </button>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {activeTab === 'ledger' && (
            <a
              href={api.getLedgerCsvUrl()}
              download="crypto_arbitrage_daily_ledger.csv"
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1a2335] hover:bg-[#222e47] border border-[#2a3a59] text-xs font-mono font-medium text-gray-200 transition"
            >
              <Download className="w-3.5 h-3.5 text-blue-400" />
              Export Ledger CSV
            </a>
          )}
        </div>
      </div>

      {/* TAB 1: DAILY ACCOUNTING LEDGER */}
      {activeTab === 'ledger' && (
        <div className="p-5 space-y-5">
          {/* Today's Key Metrics Overview */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 font-mono">
            <div className="bg-[#121926] border border-[#1b2333] p-3 rounded-lg">
              <div className="text-[10px] text-gray-400 uppercase">Today's Date</div>
              <div className="text-sm font-bold text-white mt-0.5">{todayLedger.date}</div>
              <div className="text-[10px] text-gray-500">00:00 UTC cutoff</div>
            </div>

            <div className="bg-[#121926] border border-[#1b2333] p-3 rounded-lg">
              <div className="text-[10px] text-gray-400 uppercase">Net Profit ({currency})</div>
              <div
                className={`text-base font-bold mt-0.5 ${
                  (todayLedger.net_pnl_usd ?? 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'
                }`}
              >
                {(todayLedger.net_pnl_usd ?? 0) >= 0 ? '+' : ''}{formatMoney(todayLedger.net_pnl_usd ?? 0)}
              </div>
              <div className="text-[10px] text-gray-500">
                Gross: {formatMoney(todayLedger.gross_pnl_usd ?? 0)}
              </div>
            </div>

            <div className="bg-[#121926] border border-[#1b2333] p-3 rounded-lg">
              <div className="text-[10px] text-gray-400 uppercase">Fees Deducted</div>
              <div className="text-base font-bold text-rose-400 mt-0.5">
                -{formatMoney(todayLedger.total_fees_usd ?? 0)}
              </div>
              <div className="text-[10px] text-gray-500">0.20% dual taker fees</div>
            </div>

            <div className="bg-[#121926] border border-[#1b2333] p-3 rounded-lg">
              <div className="text-[10px] text-gray-400 uppercase">Win Rate %</div>
              <div className="text-base font-bold text-blue-400 mt-0.5">
                {(todayLedger.win_rate_pct ?? 0).toFixed(1)}%
              </div>
              <div className="text-[10px] text-gray-500">
                {todayLedger.winning_trades ?? 0} wins / {todayLedger.losing_trades ?? 0} losses
              </div>
            </div>

            <div className="bg-[#121926] border border-[#1b2333] p-3 rounded-lg">
              <div className="text-[10px] text-gray-400 uppercase">Volume Traded</div>
              <div className="text-base font-bold text-purple-300 mt-0.5">
                {formatMoney(todayLedger.volume_usd ?? 0)}
              </div>
              <div className="text-[10px] text-gray-500">{todayLedger.total_trades ?? 0} total trades</div>
            </div>

            <div className="bg-[#121926] border border-[#1b2333] p-3 rounded-lg">
              <div className="text-[10px] text-gray-400 uppercase">Closing Equity</div>
              <div className="text-base font-bold text-white mt-0.5">
                {formatMoney(todayLedger.ending_equity_usd ?? 100000)}
              </div>
              <div className="text-[10px] text-gray-500">
                Start: {formatMoney(todayLedger.starting_equity_usd ?? 100000)}
              </div>
            </div>
          </div>

          {/* Historical Daily Ledger Table */}
          <div className="bg-[#121926] border border-[#1b2333] rounded-lg overflow-x-auto">
            <div className="px-4 py-2.5 border-b border-[#1b2333] flex justify-between items-center">
              <span className="text-xs font-bold uppercase font-mono text-gray-300">
                Audit Ledger History (Day-by-Day Balance Tracking)
              </span>
              <span className="text-[10px] font-mono text-gray-500">Immutable Ledger</span>
            </div>
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-[#101724] text-gray-400 border-b border-[#172030]">
                <tr>
                  <th className="py-2.5 px-3">Date</th>
                  <th className="py-2.5 px-3">Opening ({currency})</th>
                  <th className="py-2.5 px-3">Closing ({currency})</th>
                  <th className="py-2.5 px-3">Trades</th>
                  <th className="py-2.5 px-3">Win Rate</th>
                  <th className="py-2.5 px-3">Fees Paid ({currency})</th>
                  <th className="py-2.5 px-3">Net Profit ({currency})</th>
                  <th className="py-2.5 px-3">Volume ({currency})</th>
                  <th className="py-2.5 px-3">Avg Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#172030]">
                {ledgers.length === 0 ? (
                  <tr>
                    <td colSpan={9} className="py-6 text-center text-gray-500">
                      Ledger is active. First daily balance entry recording...
                    </td>
                  </tr>
                ) : (
                  ledgers.map((l) => {
                    const isProfit = (l.net_pnl_usd ?? 0) >= 0;
                    return (
                      <tr key={l.date} className="hover:bg-[#141d2c] transition">
                        <td className="py-2.5 px-3 font-bold text-white">{l.date}</td>
                        <td className="py-2.5 px-3 text-gray-300">{formatMoney(l.starting_equity_usd ?? 0)}</td>
                        <td className="py-2.5 px-3 text-gray-200 font-semibold">{formatMoney(l.ending_equity_usd ?? 0)}</td>
                        <td className="py-2.5 px-3 text-gray-400">{l.total_trades ?? 0}</td>
                        <td className="py-2.5 px-3 text-blue-400">{l.win_rate_pct ?? 0}%</td>
                        <td className="py-2.5 px-3 text-rose-400">-{formatMoney(l.total_fees_usd ?? 0)}</td>
                        <td className={`py-2.5 px-3 font-bold ${isProfit ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {isProfit ? '+' : ''}{formatMoney(l.net_pnl_usd ?? 0)}
                        </td>
                        <td className="py-2.5 px-3 text-purple-300">{formatMoney(l.volume_usd ?? 0)}</td>
                        <td className="py-2.5 px-3 text-gray-400">{(l.avg_latency_ms ?? 0).toFixed(1)}ms</td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 2: QUANTITATIVE TRADING JOURNAL */}
      {activeTab === 'journal' && (
        <div className="p-5 space-y-4">
          {/* Outcome Filter Tags */}
          <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
            <span className="text-gray-400 flex items-center gap-1 text-[11px] mr-1">
              <Filter className="w-3 h-3 text-blue-400" />
              Outcome Filter:
            </span>
            <button
              onClick={() => setSelectedTag(null)}
              className={`px-2.5 py-1 rounded text-xs transition ${
                selectedTag === null
                  ? 'bg-blue-600 text-white font-bold'
                  : 'bg-[#151c2a] text-gray-300 hover:bg-[#1c2638]'
              }`}
            >
              All Trades
            </button>
            <button
              onClick={() => setSelectedTag('WIN_ARBITRAGE')}
              className={`px-2.5 py-1 rounded text-xs transition ${
                selectedTag === 'WIN_ARBITRAGE'
                  ? 'bg-emerald-600 text-white font-bold'
                  : 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
              }`}
            >
              ✓ Win Arbitrage
            </button>
            <button
              onClick={() => setSelectedTag('SLIPPAGE_LOSS')}
              className={`px-2.5 py-1 rounded text-xs transition ${
                selectedTag === 'SLIPPAGE_LOSS'
                  ? 'bg-amber-600 text-white font-bold'
                  : 'bg-amber-500/10 text-amber-400 border border-amber-500/30'
              }`}
            >
              ⚠ Slippage Loss
            </button>
            <button
              onClick={() => setSelectedTag('ORPHAN_HEDGED')}
              className={`px-2.5 py-1 rounded text-xs transition ${
                selectedTag === 'ORPHAN_HEDGED'
                  ? 'bg-rose-600 text-white font-bold'
                  : 'bg-rose-500/10 text-rose-400 border border-rose-500/30'
              }`}
            >
              ⚡ Orphan Hedged
            </button>
          </div>

          {/* Journal Entries List */}
          <div className="space-y-3 font-mono">
            {entries.length === 0 ? (
              <div className="py-12 text-center text-gray-500 text-xs">
                No journal entries found matching selected filter.
              </div>
            ) : (
              entries.map((entry) => {
                const isWin = entry.outcome_tag === 'WIN_ARBITRAGE';
                const isOrphan = entry.outcome_tag === 'ORPHAN_HEDGED';

                return (
                  <div
                    key={entry.id}
                    className="bg-[#121926] border border-[#1b2333] hover:border-[#26354f] rounded-lg p-4 transition shadow"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2 pb-2 border-b border-[#1b2333]">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-white text-xs">{entry.symbol}</span>
                        <span className="text-gray-500">|</span>
                        <span className="text-xs text-blue-400 font-bold">{entry.buy_exchange}</span>
                        <span className="text-gray-500 text-xs">→</span>
                        <span className="text-xs text-purple-400 font-bold">{entry.sell_exchange}</span>
                        <span className="text-gray-500">|</span>
                        <span className="text-[11px] text-gray-400">Qty: {entry.qty}</span>
                      </div>

                      <div className="flex items-center gap-2">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                            isWin
                              ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                              : isOrphan
                              ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                              : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                          }`}
                        >
                          {entry.outcome_tag}
                        </span>

                        <span
                          className={`text-xs font-bold ${
                            (entry.net_pnl_usd ?? 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'
                          }`}
                        >
                          {(entry.net_pnl_usd ?? 0) >= 0 ? '+' : ''}{formatMoney(entry.net_pnl_usd ?? 0)}
                        </span>
                      </div>
                    </div>

                    {/* Reflection & Analysis */}
                    <p className="text-xs text-gray-200 leading-relaxed mb-2">
                      {entry.reflection_notes || ''}
                    </p>

                    {/* Footer metrics & tags */}
                    <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-gray-400 pt-2 border-t border-[#182133]">
                      <div className="flex items-center gap-3">
                        <span>Buy: {formatMoney(entry.buy_price ?? 0)}</span>
                        <span>Sell: {formatMoney(entry.sell_price ?? 0)}</span>
                        <span>Fees: -{formatMoney(entry.fees_usd ?? 0)}</span>
                        <span>Latency: {(entry.latency_ms ?? 0).toFixed(1)}ms</span>
                      </div>

                      <div className="flex items-center gap-2">
                        <span className="text-blue-400/80">{entry.tags}</span>
                        <span className="text-gray-600">•</span>
                        <span className="text-gray-500">
                          {entry.timestamp ? new Date(entry.timestamp).toLocaleTimeString() : ''}
                        </span>
                      </div>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
};
