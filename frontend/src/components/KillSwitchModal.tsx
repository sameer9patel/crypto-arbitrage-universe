import React, { useState } from 'react';
import { ShieldAlert, ShieldCheck, X, AlertTriangle, Key } from 'lucide-react';
import { api } from '../services/api';

interface KillSwitchModalProps {
  isOpen: boolean;
  onClose: () => void;
  isKillSwitchActive: boolean;
  killSwitchReason?: string;
  onSuccess: () => void;
}

export const KillSwitchModal: React.FC<KillSwitchModalProps> = ({
  isOpen,
  onClose,
  isKillSwitchActive,
  killSwitchReason,
  onSuccess
}) => {
  const [reason, setReason] = useState('Manual risk operator halt');
  const [totpCode, setTotpCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleTrigger = async () => {
    setLoading(true);
    setError(null);
    try {
      await api.triggerKillSwitch(reason);
      onSuccess();
      onClose();
    } catch (err: any) {
      setError(err.message || 'Failed to trigger kill switch');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async () => {
    if (!totpCode || totpCode.length < 6) {
      setError('Please enter a valid 6-digit TOTP code');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      await api.resetKillSwitch(totpCode);
      onSuccess();
      onClose();
    } catch (err: any) {
      setError(err.message || 'Failed to reset kill switch: Invalid 2FA Code');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
      <div className="bg-[#111723] border border-[#232d42] rounded-xl max-w-md w-full shadow-2xl p-6 relative">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-gray-400 hover:text-white transition"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-3 mb-4">
          <div
            className={`p-3 rounded-lg ${
              isKillSwitchActive
                ? 'bg-emerald-500/10 border border-emerald-500/20 text-emerald-400'
                : 'bg-rose-500/10 border border-rose-500/20 text-rose-400'
            }`}
          >
            {isKillSwitchActive ? <ShieldCheck className="w-6 h-6" /> : <ShieldAlert className="w-6 h-6" />}
          </div>
          <div>
            <h3 className="text-lg font-bold text-white">
              {isKillSwitchActive ? 'Reset Kill-Switch (Resume Trading)' : 'Emergency Kill-Switch Trigger'}
            </h3>
            <p className="text-xs text-gray-400 font-mono">
              Server-Side Hard Risk Control
            </p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded bg-rose-950/40 border border-rose-500/40 text-rose-200 text-xs">
            {error}
          </div>
        )}

        {isKillSwitchActive ? (
          <div>
            <div className="p-3 mb-4 rounded bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs font-mono">
              <span className="font-bold">STATUS:</span> Trading is completely halted.
              <br />
              <span className="font-bold">HALT REASON:</span> {killSwitchReason || 'Manual Halt'}
            </div>

            <p className="text-xs text-gray-300 mb-3">
              Per production quantitative security guidelines, resetting the emergency kill-switch strictly requires 2-Factor Authentication (TOTP).
            </p>

            <div className="mb-4">
              <label className="block text-xs font-mono text-gray-400 mb-1.5 flex items-center gap-1.5">
                <Key className="w-3.5 h-3.5 text-blue-400" />
                Enter 6-Digit 2FA TOTP Code:
              </label>
              <input
                type="text"
                maxLength={6}
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value.trim())}
                placeholder="e.g. 123456"
                className="w-full bg-[#182030] border border-[#2a3752] rounded-lg px-3 py-2 text-white font-mono text-sm tracking-widest text-center focus:outline-none focus:border-blue-500"
              />
            </div>

            <div className="flex gap-3">
              <button
                onClick={onClose}
                className="flex-1 px-4 py-2 rounded-lg bg-[#182030] hover:bg-[#202b40] text-xs font-medium text-gray-300 transition"
              >
                Cancel
              </button>
              <button
                onClick={handleReset}
                disabled={loading}
                className="flex-1 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition disabled:opacity-50"
              >
                {loading ? 'Verifying 2FA...' : 'Verify & Resume Trading'}
              </button>
            </div>
          </div>
        ) : (
          <div>
            <div className="p-3 mb-4 rounded bg-amber-500/10 border border-amber-500/20 text-amber-300 text-xs flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
              <span>
                Triggering the kill-switch will immediately cancel all open orders across all exchanges and block new executions.
              </span>
            </div>

            <div className="mb-4">
              <label className="block text-xs font-mono text-gray-400 mb-1.5">Halt Reason / Notes:</label>
              <input
                type="text"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                className="w-full bg-[#182030] border border-[#2a3752] rounded-lg px-3 py-2 text-white text-xs focus:outline-none focus:border-rose-500"
              />
            </div>

            <div className="flex gap-3">
              <button
                onClick={onClose}
                className="flex-1 px-4 py-2 rounded-lg bg-[#182030] hover:bg-[#202b40] text-xs font-medium text-gray-300 transition"
              >
                Cancel
              </button>
              <button
                onClick={handleTrigger}
                disabled={loading}
                className="flex-1 px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold transition disabled:opacity-50"
              >
                {loading ? 'Halting...' : 'TRIGGER KILL-SWITCH'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
