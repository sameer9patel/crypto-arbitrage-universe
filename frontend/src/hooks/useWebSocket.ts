import { useEffect, useRef, useState, useCallback } from 'react';
import { SpreadOpportunity, PnLRecord } from '../types';

interface WSMessage {
  channel: string;
  data: any;
}

export function useWebSocket() {
  const [isConnected, setIsConnected] = useState(false);
  const [latencyMs, setLatencyMs] = useState(18);
  const [latestSpreads, setLatestSpreads] = useState<Record<string, SpreadOpportunity>>({});
  const [recentFills, setRecentFills] = useState<PnLRecord[]>([]);
  const [killSwitchAlert, setKillSwitchAlert] = useState<{ active: boolean; reason?: string } | null>(null);
  const [orphanAlert, setOrphanAlert] = useState<{ symbol: string; details: string; timestamp: number } | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<any>(null);

  const connect = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/live`;

    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        // Ping every 10s for RTT measurement
        const pingInterval = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            const t0 = performance.now();
            ws.send('ping');
            ws.addEventListener('message', function onPong(e) {
              if (e.data === 'pong') {
                const rtt = Math.round(performance.now() - t0);
                setLatencyMs(rtt);
                ws.removeEventListener('message', onPong);
              }
            });
          }
        }, 10000);
        (ws as any)._pingInterval = pingInterval;
      };

      ws.onmessage = (event) => {
        try {
          if (event.data === 'pong') return;
          const msg: WSMessage = JSON.parse(event.data);

          if (msg.channel === 'spreads') {
            const opp: SpreadOpportunity = msg.data;
            const key = `${opp.symbol}_${opp.buy_exchange}_${opp.sell_exchange}`;
            setLatestSpreads((prev) => ({ ...prev, [key]: opp }));
          } else if (msg.channel === 'executions') {
            setRecentFills((prev) => [msg.data, ...prev.slice(0, 49)]);
          } else if (msg.channel === 'risk_kill_switch') {
            setKillSwitchAlert(msg.data);
          } else if (msg.channel === 'orphans') {
            setOrphanAlert(msg.data);
          }
        } catch (e) {
          // ignore non-json
        }
      };

      ws.onclose = () => {
        setIsConnected(false);
        if ((ws as any)._pingInterval) clearInterval((ws as any)._pingInterval);
        reconnectTimeoutRef.current = setTimeout(connect, 2000);
      };

      ws.onerror = () => {
        ws.close();
      };
    } catch (e) {
      reconnectTimeoutRef.current = setTimeout(connect, 3000);
    }
  }, []);

  useEffect(() => {
    connect();
    return () => {
      if (wsRef.current) wsRef.current.close();
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
    };
  }, [connect]);

  return {
    isConnected,
    latencyMs,
    latestSpreads,
    recentFills,
    killSwitchAlert,
    orphanAlert,
  };
}
