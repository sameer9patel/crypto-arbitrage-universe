import React, { useState, useEffect } from 'react';
import {
  Key,
  Shield,
  ShieldCheck,
  ShieldAlert,
  Lock,
  RefreshCw,
  Trash2,
  CheckCircle2,
  AlertTriangle,
  Eye,
  EyeOff,
  Copy,
  ExternalLink,
  Power,
  X,
  Server,
  Zap
} from 'lucide-react';
import { api } from '../services/api';
import { ExchangeApiKey, SupportedExchange, SupportedExchangesResponse } from '../types';

interface ApiKeyModalProps {
  isOpen: boolean;
  onClose: () => void;
  onKeysChanged?: () => void;
}

export const ApiKeyModal: React.FC<ApiKeyModalProps> = ({
  isOpen,
  onClose,
  onKeysChanged
}) => {
  const [activeTab, setActiveTab] = useState<'list' | 'add'>('list');
  const [keys, setKeys] = useState<ExchangeApiKey[]>([]);
  const [supportedExchanges, setSupportedExchanges] = useState<SupportedExchange[]>([]);
  const [staticEgressIp, setStaticEgressIp] = useState<string>('198.51.100.42');
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Form states
  const [selectedExchange, setSelectedExchange] = useState<string>('binance');
  const [label, setLabel] = useState<string>('');
  const [apiKey, setApiKey] = useState<string>('');
  const [apiSecret, setApiSecret] = useState<string>('');
  const [passphrase, setPassphrase] = useState<string>('');
  const [isTestnet, setIsTestnet] = useState<boolean>(false);
  const [totpCode, setTotpCode] = useState<string>('');
  const [showSecret, setShowSecret] = useState<boolean>(false);
  const [copiedIp, setCopiedIp] = useState<boolean>(false);

  // Testing key state
  const [testingKeyId, setTestingKeyId] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, any>>({});

  // Delete modal state
  const [deletingKeyId, setDeletingKeyId] = useState<string | null>(null);
  const [deleteTotpCode, setDeleteTotpCode] = useState<string>('');

  const loadData = async () => {
    setIsLoading(true);
    setErrorMsg(null);
    try {
      const [keysRes, supportedRes] = await Promise.all([
        api.getApiKeys(),
        api.getSupportedExchanges()
      ]);
      setKeys(keysRes.keys || []);
      setSupportedExchanges(supportedRes.supported_exchanges || []);
      if (supportedRes.static_egress_ip) {
        setStaticEgressIp(supportedRes.static_egress_ip);
      }
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to load API keys');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      loadData();
      setErrorMsg(null);
      setSuccessMsg(null);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const currentExchangeMeta = supportedExchanges.find((e) => e.id === selectedExchange);

  const handleCopyIp = () => {
    navigator.clipboard.writeText(staticEgressIp);
    setCopiedIp(true);
    setTimeout(() => setCopiedIp(false), 2000);
  };

  const handleAddKey = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setSuccessMsg(null);

    if (!apiKey.trim() || !apiSecret.trim() || !label.trim()) {
      setErrorMsg('Please enter an account nickname, API key, and API secret.');
      return;
    }

    if (currentExchangeMeta?.requires_passphrase && !passphrase.trim()) {
      setErrorMsg(`API Passphrase is required for ${currentExchangeMeta.name}.`);
      return;
    }

    if (!totpCode.trim() || totpCode.length !== 6) {
      setErrorMsg('A valid 6-digit 2FA TOTP code is required for administrative authorization.');
      return;
    }

    setIsLoading(true);
    try {
      const res = await api.createApiKey({
        exchange: selectedExchange,
        label: label.trim(),
        api_key: apiKey.trim(),
        api_secret: apiSecret.trim(),
        passphrase: passphrase.trim() || undefined,
        testnet: isTestnet,
        has_withdrawal: false,
        totp_code: totpCode.trim(),
        ip_whitelist: `${staticEgressIp}/32`
      });

      setSuccessMsg(res.message || 'API key securely encrypted with AES-256-GCM and registered!');
      setApiKey('');
      setApiSecret('');
      setPassphrase('');
      setLabel('');
      setTotpCode('');
      setActiveTab('list');
      await loadData();
      if (onKeysChanged) onKeysChanged();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to register API key.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleTestKey = async (keyId: string) => {
    setTestingKeyId(keyId);
    setErrorMsg(null);
    try {
      const res = await api.testApiKeyConnection(keyId);
      setTestResults((prev) => ({ ...prev, [keyId]: res }));
      await loadData();
    } catch (err: any) {
      setTestResults((prev) => ({
        ...prev,
        [keyId]: { success: false, message: err.message || 'Connection test failed' }
      }));
    } finally {
      setTestingKeyId(null);
    }
  };

  const handleToggleActive = async (keyId: string) => {
    try {
      await api.toggleApiKey(keyId);
      await loadData();
      if (onKeysChanged) onKeysChanged();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to toggle key status');
    }
  };

  const handleDeleteKey = async () => {
    if (!deletingKeyId) return;
    if (!deleteTotpCode.trim() || deleteTotpCode.length !== 6) {
      setErrorMsg('A valid 6-digit 2FA TOTP code is required to revoke API credentials.');
      return;
    }

    setIsLoading(true);
    try {
      await api.deleteApiKey(deletingKeyId, deleteTotpCode.trim());
      setSuccessMsg('API key credentials permanently revoked.');
      setDeletingKeyId(null);
      setDeleteTotpCode('');
      await loadData();
      if (onKeysChanged) onKeysChanged();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to revoke API key');
    } finally {
      setIsLoading(false);
    }
  };

  const exchangeColor: Record<string, string> = {
    binance: 'text-amber-400 border-amber-500/30 bg-amber-500/10',
    bybit: 'text-orange-400 border-orange-500/30 bg-orange-500/10',
    okx: 'text-blue-400 border-blue-500/30 bg-blue-500/10',
    kucoin: 'text-emerald-400 border-emerald-500/30 bg-emerald-500/10',
    kraken: 'text-purple-400 border-purple-500/30 bg-purple-500/10',
    coinbase: 'text-sky-400 border-sky-500/30 bg-sky-500/10',
    gateio: 'text-rose-400 border-rose-500/30 bg-rose-500/10'
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fadeIn">
      <div className="bg-[#0e1422] border border-[#1e293b] rounded-2xl w-full max-w-4xl shadow-2xl overflow-hidden flex flex-col max-h-[92vh]">
        {/* Header */}
        <div className="p-5 border-b border-[#1e293b] flex items-center justify-between bg-[#121929]/70">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-xl bg-blue-500/10 border border-blue-500/20 text-blue-400">
              <Key className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white flex items-center gap-2">
                Exchange API Key Vault
                <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/20 text-emerald-400">
                  AES-256-GCM ENCRYPTED
                </span>
              </h2>
              <p className="text-xs text-gray-400 font-mono">
                Spot Trading & Read Only • Zero-Downtime Hot Swapping • 90-Day Rotation
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-gray-400 hover:text-white hover:bg-[#1a2333] transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Global Alerts */}
        {errorMsg && (
          <div className="px-6 py-2.5 bg-rose-500/10 border-b border-rose-500/20 text-rose-400 text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}
        {successMsg && (
          <div className="px-6 py-2.5 bg-emerald-500/10 border-b border-emerald-500/20 text-emerald-400 text-xs flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
            <span>{successMsg}</span>
          </div>
        )}

        {/* Tabs Bar */}
        <div className="flex border-b border-[#1e293b] bg-[#0c121e] px-6">
          <button
            onClick={() => setActiveTab('list')}
            className={`py-3 px-4 font-mono text-xs font-semibold border-b-2 flex items-center gap-2 transition ${
              activeTab === 'list'
                ? 'border-blue-500 text-blue-400 bg-blue-500/5'
                : 'border-transparent text-gray-400 hover:text-gray-200'
            }`}
          >
            <Server className="w-4 h-4" />
            Configured Exchanges
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-[#1e293b] text-gray-300">
              {keys.length}
            </span>
          </button>

          <button
            onClick={() => setActiveTab('add')}
            className={`py-3 px-4 font-mono text-xs font-semibold border-b-2 flex items-center gap-2 transition ${
              activeTab === 'add'
                ? 'border-blue-500 text-blue-400 bg-blue-500/5'
                : 'border-transparent text-gray-400 hover:text-gray-200'
            }`}
          >
            <Zap className="w-4 h-4" />
            Add / Rotate Key
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto flex-1 space-y-6">
          {activeTab === 'list' ? (
            /* TAB 1: CONFIGURED KEYS LIST */
            <div className="space-y-4">
              {keys.length === 0 ? (
                <div className="text-center py-12 px-4 border border-dashed border-[#1e293b] rounded-xl bg-[#0b101a]">
                  <Key className="w-10 h-10 text-gray-600 mx-auto mb-3" />
                  <h3 className="text-sm font-semibold text-gray-300">No Exchange Keys Configured Yet</h3>
                  <p className="text-xs text-gray-500 max-w-md mx-auto mt-1 mb-4 font-mono">
                    Currently executing in Paper Trading simulation mode. Add your exchange API keys to enable live cross-exchange order execution.
                  </p>
                  <button
                    onClick={() => setActiveTab('add')}
                    className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-medium transition shadow-lg shadow-blue-600/20"
                  >
                    + Add First Exchange API Key
                  </button>
                </div>
              ) : (
                keys.map((k) => {
                  const testResult = testResults[k.id];
                  const colorClass = exchangeColor[k.exchange] || 'text-gray-400 border-gray-500/30 bg-gray-500/10';

                  return (
                    <div
                      key={k.id}
                      className={`p-4 rounded-xl border transition ${
                        k.is_active ? 'border-[#1e293b] bg-[#111726]' : 'border-[#1e293b]/50 bg-[#0c101a] opacity-75'
                      }`}
                    >
                      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
                        {/* Exchange & Label */}
                        <div className="flex items-center space-x-3">
                          <div className={`px-2.5 py-1 rounded-lg border font-mono font-bold text-xs uppercase ${colorClass}`}>
                            {k.exchange}
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <h4 className="text-sm font-bold text-white">{k.label}</h4>
                              {k.testnet && (
                                <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-amber-500/10 border border-amber-500/20 text-amber-400 font-semibold">
                                  TESTNET
                                </span>
                              )}
                              <span
                                className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold ${
                                  k.is_active
                                    ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                                    : 'bg-gray-500/10 text-gray-400 border border-gray-500/20'
                                }`}
                              >
                                {k.is_active ? 'ACTIVE' : 'INACTIVE'}
                              </span>
                            </div>
                            <div className="flex items-center gap-2 text-xs font-mono text-gray-400 mt-1">
                              <span>Key: <code className="text-gray-300 font-bold">{k.api_key_masked}</code></span>
                              <span>•</span>
                              <span className="text-emerald-400 flex items-center gap-1">
                                <ShieldCheck className="w-3.5 h-3.5" />
                                Spot + Read Only (Withdrawals Blocked)
                              </span>
                            </div>
                          </div>
                        </div>

                        {/* Actions */}
                        <div className="flex items-center gap-2 w-full md:w-auto justify-end">
                          <button
                            onClick={() => handleTestKey(k.id)}
                            disabled={testingKeyId === k.id}
                            className="px-3 py-1.5 rounded-lg bg-[#1a2336] hover:bg-[#232f48] border border-[#2a3852] text-xs font-mono font-medium text-gray-200 flex items-center gap-1.5 transition"
                          >
                            <RefreshCw className={`w-3.5 h-3.5 text-blue-400 ${testingKeyId === k.id ? 'animate-spin' : ''}`} />
                            {testingKeyId === k.id ? 'Testing...' : 'Test Ping'}
                          </button>

                          <button
                            onClick={() => handleToggleActive(k.id)}
                            className={`p-1.5 rounded-lg border transition ${
                              k.is_active
                                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20'
                                : 'bg-gray-500/10 border-gray-500/30 text-gray-400 hover:bg-gray-500/20'
                            }`}
                            title={k.is_active ? 'Deactivate Key' : 'Activate Key'}
                          >
                            <Power className="w-4 h-4" />
                          </button>

                          <button
                            onClick={() => setDeletingKeyId(k.id)}
                            className="p-1.5 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/30 text-rose-400 transition"
                            title="Revoke and Delete Key"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </div>

                      {/* 90-Day Rotation Progress & Status */}
                      <div className="mt-3 pt-3 border-t border-[#1a2336] flex flex-wrap items-center justify-between gap-2 text-xs font-mono text-gray-400">
                        <div className="flex items-center gap-2">
                          <span>Rotation Cycle:</span>
                          <span className={k.rotation_warning ? 'text-amber-400 font-bold' : 'text-gray-300'}>
                            {k.days_since_rotation}d elapsed ({k.days_until_rotation}d remaining)
                          </span>
                          {k.rotation_warning && (
                            <span className="px-1.5 py-0.2 rounded bg-amber-500/10 text-amber-300 border border-amber-500/20 text-[10px]">
                              Rotation Due Soon
                            </span>
                          )}
                        </div>

                        {k.last_tested_at && (
                          <div className="text-[11px] text-gray-500">
                            Last tested: {new Date(k.last_tested_at).toLocaleTimeString()}
                          </div>
                        )}
                      </div>

                      {/* Live Test Results Box */}
                      {testResult && (
                        <div
                          className={`mt-2.5 p-2.5 rounded-lg border text-xs font-mono flex items-center justify-between ${
                            testResult.success
                              ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-300'
                              : 'bg-rose-500/10 border-rose-500/20 text-rose-300'
                          }`}
                        >
                          <div className="flex items-center gap-2">
                            {testResult.success ? (
                              <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                            ) : (
                              <AlertTriangle className="w-4 h-4 text-rose-400 flex-shrink-0" />
                            )}
                            <span>{testResult.message}</span>
                          </div>
                          {testResult.latency_ms && (
                            <span className="font-bold text-gray-200">
                              {testResult.latency_ms}ms RTT
                            </span>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          ) : (
            /* TAB 2: ADD / ROTATE KEY FORM */
            <form onSubmit={handleAddKey} className="space-y-5">
              {/* Select Exchange */}
              <div>
                <label className="block text-xs font-mono uppercase tracking-wider text-gray-300 mb-2">
                  1. Select Exchange
                </label>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  {supportedExchanges.map((ex) => {
                    const isSelected = selectedExchange === ex.id;
                    const colorClass = exchangeColor[ex.id] || 'text-gray-300';
                    return (
                      <button
                        key={ex.id}
                        type="button"
                        onClick={() => setSelectedExchange(ex.id)}
                        className={`p-3 rounded-xl border text-left transition flex flex-col justify-between ${
                          isSelected
                            ? 'border-blue-500 bg-blue-500/10 ring-1 ring-blue-500'
                            : 'border-[#1e293b] bg-[#111726] hover:bg-[#151c2e]'
                        }`}
                      >
                        <span className={`text-xs font-bold font-mono uppercase ${colorClass}`}>
                          {ex.name}
                        </span>
                        <span className="text-[10px] text-gray-500 font-mono mt-1">
                          {ex.rate_limit_info}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Account Label & Testnet Switch */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-mono uppercase tracking-wider text-gray-300 mb-1.5">
                    2. Account Label / Nickname
                  </label>
                  <input
                    type="text"
                    required
                    value={label}
                    onChange={(e) => setLabel(e.target.value)}
                    placeholder="e.g. Binance Spot Master Sub-1"
                    className="w-full px-3.5 py-2.5 rounded-lg bg-[#0c121e] border border-[#1e293b] text-gray-100 placeholder-gray-600 text-xs font-mono focus:border-blue-500 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-mono uppercase tracking-wider text-gray-300 mb-1.5">
                    Trading Environment
                  </label>
                  <div className="flex items-center gap-3 h-[42px] px-3.5 bg-[#0c121e] border border-[#1e293b] rounded-lg">
                    <label className="flex items-center gap-2 cursor-pointer text-xs font-mono">
                      <input
                        type="checkbox"
                        checked={isTestnet}
                        onChange={(e) => setIsTestnet(e.target.checked)}
                        className="rounded border-gray-700 bg-gray-900 text-blue-500 focus:ring-0"
                      />
                      <span className="text-gray-200">Route to Testnet / Paper Sandbox</span>
                    </label>
                  </div>
                </div>
              </div>

              {/* API Credentials */}
              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-mono uppercase tracking-wider text-gray-300 mb-1.5">
                    3. API Key
                  </label>
                  <input
                    type="text"
                    required
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    placeholder="Paste exchange API Key"
                    className="w-full px-3.5 py-2.5 rounded-lg bg-[#0c121e] border border-[#1e293b] text-gray-100 placeholder-gray-600 text-xs font-mono focus:border-blue-500 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-mono uppercase tracking-wider text-gray-300 mb-1.5">
                    4. API Secret
                  </label>
                  <div className="relative">
                    <input
                      type={showSecret ? 'text' : 'password'}
                      required
                      value={apiSecret}
                      onChange={(e) => setApiSecret(e.target.value)}
                      placeholder="Paste exchange API Secret"
                      className="w-full px-3.5 py-2.5 pr-10 rounded-lg bg-[#0c121e] border border-[#1e293b] text-gray-100 placeholder-gray-600 text-xs font-mono focus:border-blue-500 focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() => setShowSecret(!showSecret)}
                      className="absolute right-3 top-2.5 text-gray-400 hover:text-gray-200"
                    >
                      {showSecret ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>

                {currentExchangeMeta?.requires_passphrase && (
                  <div>
                    <label className="block text-xs font-mono uppercase tracking-wider text-amber-400 mb-1.5 flex items-center gap-1.5">
                      <Lock className="w-3.5 h-3.5" />
                      5. API Passphrase (Mandatory for {currentExchangeMeta.name})
                    </label>
                    <input
                      type="password"
                      required
                      value={passphrase}
                      onChange={(e) => setPassphrase(e.target.value)}
                      placeholder={`Enter ${currentExchangeMeta.name} Passphrase`}
                      className="w-full px-3.5 py-2.5 rounded-lg bg-[#0c121e] border border-amber-500/30 text-gray-100 placeholder-gray-600 text-xs font-mono focus:border-amber-500 focus:outline-none"
                    />
                  </div>
                )}
              </div>

              {/* Security Mandates & Static IP Whitelisting Box */}
              <div className="p-4 rounded-xl bg-[#0a0f18] border border-[#1e293b] space-y-3">
                <div className="flex items-center justify-between text-xs font-mono">
                  <span className="text-gray-300 font-bold flex items-center gap-2">
                    <Shield className="w-4 h-4 text-blue-400" />
                    Static Egress IP for Whitelisting:
                  </span>
                  <div className="flex items-center gap-2">
                    <code className="px-2 py-0.5 rounded bg-[#162032] border border-[#23314c] text-emerald-400 font-bold">
                      {staticEgressIp}
                    </code>
                    <button
                      type="button"
                      onClick={handleCopyIp}
                      className="p-1 rounded bg-[#1e293b] hover:bg-[#2a3850] text-gray-300 text-xs flex items-center gap-1 transition"
                      title="Copy IP"
                    >
                      <Copy className="w-3.5 h-3.5" />
                      {copiedIp ? 'Copied' : 'Copy'}
                    </button>
                  </div>
                </div>

                {/* Hard Security Rule Check */}
                <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs font-mono flex items-start gap-2.5">
                  <ShieldAlert className="w-5 h-5 flex-shrink-0 text-rose-400 mt-0.5" />
                  <div>
                    <span className="font-bold text-rose-200">NON-NEGOTIABLE SECURITY POLICY:</span>
                    <p className="text-[11px] text-rose-300/90 mt-0.5">
                      On the exchange API dashboard, enable <strong>Spot Trading</strong> and <strong>Read Only</strong>.
                      <strong> NEVER enable Withdrawal permissions</strong>. Any key with withdrawal permissions will be hard-rejected by the arbitrage engine.
                    </p>
                  </div>
                </div>

                {/* Locked Spot Permissions indicator */}
                <div className="flex items-center gap-2 text-xs font-mono text-emerald-400">
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Enforcing Spot Trading + Read Only profile (Withdrawals strictly locked out)</span>
                </div>
              </div>

              {/* 2FA Confirmation Code */}
              <div>
                <label className="block text-xs font-mono uppercase tracking-wider text-amber-400 mb-1.5 flex items-center gap-1.5">
                  <Lock className="w-3.5 h-3.5" />
                  Administrative 2FA (TOTP) Code
                </label>
                <input
                  type="text"
                  maxLength={6}
                  required
                  value={totpCode}
                  onChange={(e) => setTotpCode(e.target.value.replace(/\D/g, ''))}
                  placeholder="Enter 6-digit Authenticator code"
                  className="w-full px-3.5 py-2.5 rounded-lg bg-[#0c121e] border border-amber-500/40 text-amber-300 placeholder-gray-600 text-xs font-mono tracking-widest font-bold focus:border-amber-400 focus:outline-none"
                />
                <p className="text-[11px] text-gray-500 font-mono mt-1">
                  TOTP 2-Factor Authentication is required for all credential modifications.
                </p>
              </div>

              {/* Submit Button */}
              <button
                type="submit"
                disabled={isLoading}
                className="w-full py-3 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-mono font-bold uppercase tracking-wider transition shadow-lg shadow-blue-600/25 flex items-center justify-center gap-2 disabled:opacity-50"
              >
                <Lock className="w-4 h-4" />
                {isLoading ? 'Encrypting & Storing in Vault...' : 'Encrypt & Register Key (AES-256-GCM)'}
              </button>
            </form>
          )}
        </div>

        {/* Delete Confirmation Sub-modal */}
        {deletingKeyId && (
          <div className="fixed inset-0 z-60 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm">
            <div className="bg-[#121929] border border-rose-500/40 rounded-xl p-5 max-w-md w-full shadow-2xl space-y-4">
              <div className="flex items-center gap-3 text-rose-400">
                <ShieldAlert className="w-6 h-6 flex-shrink-0" />
                <h3 className="text-sm font-bold text-white">Revoke Exchange API Key</h3>
              </div>
              <p className="text-xs text-gray-300 font-mono">
                This will permanently remove this key from the AES-256-GCM vault and disconnect automated order routing for this exchange.
              </p>

              <div>
                <label className="block text-xs font-mono text-gray-400 mb-1">
                  Confirm with 2FA TOTP Code:
                </label>
                <input
                  type="text"
                  maxLength={6}
                  value={deleteTotpCode}
                  onChange={(e) => setDeleteTotpCode(e.target.value.replace(/\D/g, ''))}
                  placeholder="6-digit code"
                  className="w-full px-3 py-2 rounded-lg bg-[#0c121e] border border-rose-500/40 text-rose-300 text-xs font-mono tracking-widest focus:outline-none"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => {
                    setDeletingKeyId(null);
                    setDeleteTotpCode('');
                  }}
                  className="px-3 py-1.5 rounded-lg bg-[#1e293b] hover:bg-[#2a3850] text-xs font-mono text-gray-300"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={handleDeleteKey}
                  disabled={isLoading || deleteTotpCode.length !== 6}
                  className="px-4 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-mono font-bold disabled:opacity-50"
                >
                  {isLoading ? 'Revoking...' : 'Permanently Revoke'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
