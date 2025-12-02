export type ModelProbas = {
  xgboost?: number[];
  random_forest?: number[];
  gradient_boosting?: number[];
};

export type Prediction = {
  symbol: string;
  price: number;
  signal: "BUY" | "SELL" | "HOLD" | "LONG" | "SHORT";
  confidence: number;
  // ensemble probabilities can be either a mapping or a flat array
  probabilities: { [label: string]: number } | number[] | Record<string, number[]>;
  timestamp: string;
  indicators?: Record<string, number>;
};

export type MLStatus = {
  success: boolean;
  models_trained: boolean;
  models_found: string[];
  num_features: number;
  telemetry_count?: number;
  avg_training_duration_seconds?: number;
  last_training?: string;
  [k: string]: any;
};

const API_URL = process.env.REACT_APP_API_URL || "http://localhost:8000";

async function fetchJson<T = any>(input: RequestInfo, init?: RequestInit, timeoutMs = 20000): Promise<T> {
  const controller = new AbortController();
  const id = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(input, { ...(init || {}), signal: controller.signal });
    const text = await res.text();
    try {
      return JSON.parse(text) as T;
    } catch (err) {
      // Non-JSON responses (e.g., empty) fallback
      return (text as unknown) as T;
    }
  } finally {
    clearTimeout(id);
  }
}

export async function getPredictions(): Promise<Prediction[]> {
  const url = `${API_URL}/api/predictions`;
  const data = await fetchJson<{ success?: boolean; data?: Prediction[] }>(url);
  return data?.data || [];
}

export async function getPrediction(symbol: string): Promise<Prediction | null> {
  const url = `${API_URL}/api/v1/ml/predict/${encodeURIComponent(symbol)}`;
  const data = await fetchJson<{ success?: boolean; prediction?: Prediction }>(url);
  return data?.prediction ?? null;
}

export async function getMLStatus(): Promise<MLStatus> {
  const url = `${API_URL}/api/v1/ml/status`;
  const data = await fetchJson<MLStatus>(url);
  return data;
}

export type Ohlc = { time: string; open: number; high: number; low: number; close: number; volume?: number };

/**
 * Fetch OHLC data. Tries several common backend endpoints and falls back gracefully.
 */
export async function getOHLC(symbol: string, interval = "1h", limit = 500): Promise<Ohlc[]> {
  const candidates = [
    `${API_URL}/api/ohlcv?symbol=${encodeURIComponent(symbol)}&interval=${interval}&limit=${limit}`,
    `${API_URL}/api/v1/market/ohlcv?symbol=${encodeURIComponent(symbol)}&interval=${interval}&limit=${limit}`,
    `${API_URL}/api/v1/ohlcv/${encodeURIComponent(symbol)}?interval=${interval}&limit=${limit}`,
  ];

  for (const url of candidates) {
    try {
      const res = await fetchJson<any>(url);
      if (!res) continue;
      // try common shapes
      if (Array.isArray(res)) return res as Ohlc[];
      if (Array.isArray(res.data)) return res.data as Ohlc[];
      if (res.ohlcv && Array.isArray(res.ohlcv)) return res.ohlcv as Ohlc[];
    } catch (e) {
      // try next
    }
  }
  return [];
}

/**
 * Fetch historical ML predictions for a symbol (if backend provides them)
 */
export async function getHistoricalPredictions(symbol: string, interval = "1h", limit = 1000): Promise<Prediction[]> {
  const candidates = [
    `${API_URL}/api/predictions/historical?symbol=${encodeURIComponent(symbol)}&interval=${interval}&limit=${limit}`,
    `${API_URL}/api/v1/ml/predictions/historical?symbol=${encodeURIComponent(symbol)}&interval=${interval}&limit=${limit}`,
  ];
  for (const url of candidates) {
    try {
      const res = await fetchJson<any>(url);
      if (!res) continue;
      if (Array.isArray(res)) return res as Prediction[];
      if (Array.isArray(res.data)) return res.data as Prediction[];
    } catch (e) { }
  }
  return [];
}

export async function trainModel(symbol = "BTCUSDT", limit = 10000, horizon = 12): Promise<any> {
  const url = `${API_URL}/api/v1/ml/train?symbol=${encodeURIComponent(symbol)}&limit=${limit}&horizon=${horizon}`;
  const res = await fetchJson<any>(url, { method: "POST" }, 60000);
  return res;
}

export async function postTelemetry(payload: any): Promise<any> {
  const url = `${API_URL}/api/v1/telemetry/training`;
  return fetchJson(await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }).then(r => r.text()).then(t => t || '{}').then(JSON.parse).catch(() => ({} as any)) as any);
}

// Simple reconnecting WebSocket client for realtime updates (predictions, market data, etc.)
type WSHandler = (event: MessageEvent) => void;

export class ReconnectingWebSocketClient {
  private url: string;
  private protocols?: string | string[];
  private ws: WebSocket | null = null;
  private shouldReconnect = true;
  private reconnectInterval = 1000; // start
  private readonly maxReconnect = 30000;
  private handlers: { open: (() => void)[]; close: (() => void)[]; error: ((e: any) => void)[]; message: WSHandler[] } = { open: [], close: [], error: [], message: [] };

  constructor(url: string, protocols?: string | string[]) {
    this.url = url;
    this.protocols = protocols;
    this.connect();
  }

  private connect() {
    try {
      this.ws = this.protocols ? new WebSocket(this.url, this.protocols) : new WebSocket(this.url);
    } catch (err) {
      this.scheduleReconnect();
      return;
    }

    this.ws.onopen = () => {
      this.reconnectInterval = 1000;
      this.handlers.open.forEach(h => h());
    };

    this.ws.onclose = () => {
      this.handlers.close.forEach(h => h());
      if (this.shouldReconnect) this.scheduleReconnect();
    };

    this.ws.onerror = (e) => {
      this.handlers.error.forEach(h => h(e));
      // let onclose handle reconnect
    };

    this.ws.onmessage = (m) => {
      this.handlers.message.forEach(h => h(m));
    };
  }

  private scheduleReconnect() {
    setTimeout(() => {
      if (!this.shouldReconnect) return;
      this.reconnectInterval = Math.min(this.reconnectInterval * 1.5, this.maxReconnect);
      this.connect();
    }, this.reconnectInterval);
  }

  onOpen(cb: () => void) { this.handlers.open.push(cb); }
  onClose(cb: () => void) { this.handlers.close.push(cb); }
  onError(cb: (e: any) => void) { this.handlers.error.push(cb); }
  onMessage(cb: WSHandler) { this.handlers.message.push(cb); }

  send(payload: any) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(typeof payload === 'string' ? payload : JSON.stringify(payload));
    }
  }

  close() {
    this.shouldReconnect = false;
    try { this.ws && this.ws.close(); } catch (e) { }
    this.ws = null;
  }
}

// Helper to create a prediction stream client. Backend should expose a WS endpoint like ws://host/ws/predictions
export function createPredictionRealtimeClient(wsUrl?: string) {
  const url = wsUrl || (() => {
    const base = (process.env.REACT_APP_API_URL || 'http://localhost:8000').replace(/^http/, 'ws');
    return `${base.replace(/\/$/, '')}/ws/predictions`;
  })();

  const client = new ReconnectingWebSocketClient(url);

  return {
    client,
    onPrediction: (cb: (p: Prediction) => void) => {
      client.onMessage((m) => {
        try {
          const payload = JSON.parse(m.data);
          // attempt to map different shapes
          if (payload && payload.prediction) cb(payload.prediction as Prediction);
          else if (payload && payload.symbol) cb(payload as Prediction);
        } catch (e) {
          // ignore parse errors
        }
      });
    },
  };
}

export default {
  getPredictions,
  getPrediction,
  getMLStatus,
  trainModel,
  postTelemetry,
  ReconnectingWebSocketClient,
  createPredictionRealtimeClient,
};
