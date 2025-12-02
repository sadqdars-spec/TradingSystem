import React, { useEffect, useState } from "react";
import {
  getPredictions,
  getMLStatus,
  Prediction,
  createPredictionRealtimeClient,
  getOHLC,
  getHistoricalPredictions,
  trainModel,
} from "../services/api";
import SymbolTable from "../components/SymbolTable";
import ModelPanel from "../components/ModelPanel";
import MLChartLoader from "../components/charts/MLChartLoader";

export default function Dashboard() {
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [mlStatus, setMlStatus] = useState<any>(null);
  const [wsConnected, setWsConnected] = useState<boolean>(false);
  const [lastReceived, setLastReceived] = useState<string | null>(null);
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
  const [timeframe, setTimeframe] = useState<string>("1h");
  const [mode, setMode] = useState<"realtime" | "historical">("realtime");
  const [ohlcData, setOhlcData] = useState<any[]>([]);
  const [markers, setMarkers] = useState<any[]>([]);
  const [indicators, setIndicators] = useState<{ ema: boolean; rsi: boolean; macd: boolean; volume: boolean }>({ ema: true, rsi: false, macd: false, volume: true });

  useEffect(() => {
    async function load() {
      try {
        const res = await getPredictions();
        if (res) setPredictions(res);
      } catch (e) {
        console.error(e);
      }
      try {
        const s = await getMLStatus();
        setMlStatus(s);
      } catch (e) { }
    }
    load();
    const iv = setInterval(load, 2000);
    return () => clearInterval(iv);
  }, []);

  useEffect(() => {
    // create realtime client and subscribe to predictions
    const realtime = createPredictionRealtimeClient();

    realtime.client.onOpen(() => setWsConnected(true));
    realtime.client.onClose(() => setWsConnected(false));

    realtime.onPrediction((p: Prediction) => {
      setPredictions((prev) => {
        const idx = prev.findIndex((x) => x.symbol === p.symbol);
        if (idx >= 0) {
          const copy = [...prev];
          copy[idx] = p;
          return copy;
        }
        // prepend newest prediction, cap list to 200
        return [p, ...prev].slice(0, 200);
      });
      // if the incoming prediction matches currently selected symbol, add a marker
      if (selectedSymbol && p.symbol === selectedSymbol) {
        const newMarker = mapPredictionToMarker(p);
        setMarkers((m) => [...(m || []), newMarker]);
      }
      // update last-received timestamp (ISO stored)
      try {
        setLastReceived(new Date().toISOString());
      } catch (e) {
        setLastReceived(null);
      }
    });

    return () => {
      try {
        realtime.client.close();
      } catch (e) { }
    };
  }, []);

  // helper to map a Prediction to a chart marker
  function mapPredictionToMarker(p: Prediction) {
    const signal = p.signal.toUpperCase();
    if (signal === "BUY") {
      return { time: new Date(p.timestamp).getTime() / 1000, position: "belowBar", color: "#16a34a", shape: "arrowUp", text: "BUY" };
    }
    if (signal === "SELL") {
      return { time: new Date(p.timestamp).getTime() / 1000, position: "aboveBar", color: "#ef4444", shape: "arrowDown", text: "SELL" };
    }
    if (signal === "HOLD") {
      return { time: new Date(p.timestamp).getTime() / 1000, position: "aboveBar", color: "#f59e0b", shape: "circle", text: "HOLD" };
    }
    if (signal === "LONG") {
      return { time: new Date(p.timestamp).getTime() / 1000, position: "belowBar", color: "#fb923c", shape: "arrowUp", text: "LONG" };
    }
    if (signal === "SHORT") {
      return { time: new Date(p.timestamp).getTime() / 1000, position: "aboveBar", color: "#7c3aed", shape: "arrowDown", text: "SHORT" };
    }
    return { time: new Date(p.timestamp).getTime() / 1000, position: "aboveBar", color: "#94a3b8", shape: "circle", text: signal };
  }

  // load OHLC and historical markers when selection/timeframe/mode changes
  useEffect(() => {
    let cancelled = false;
    async function loadChart() {
      if (!selectedSymbol) return setOhlcData([]);
      try {
        const ohlc = await getOHLC(selectedSymbol, timeframe, 500);
        if (cancelled) return;
        setOhlcData(ohlc.map((d) => ({ ...d })));
      } catch (e) {
        console.error("Failed to load OHLC", e);
        setOhlcData([]);
      }

      if (mode === "historical") {
        try {
          const hist = await getHistoricalPredictions(selectedSymbol, timeframe, 1000);
          if (cancelled) return;
          const mapped = hist.map(mapPredictionToMarker);
          setMarkers(mapped || []);
        } catch (e) {
          console.error("Failed to load historical predictions", e);
          setMarkers([]);
        }
      } else {
        // realtime mode: derive markers from the latest predictions snapshot
        const latest = predictions.filter((p) => p.symbol === selectedSymbol);
        if (latest.length > 0) setMarkers(latest.map(mapPredictionToMarker));
      }
    }
    loadChart();
    return () => {
      cancelled = true;
    };
  }, [selectedSymbol, timeframe, mode, predictions]);

  async function handleTrain() {
    if (!selectedSymbol) {
      alert("Please select a symbol from the table first.");
      return;
    }
    try {
      const res = await trainModel(selectedSymbol);
      alert(res.message || "Training started successfully");
      // reload status
      getMLStatus().then(setMlStatus);
    } catch (e) {
      alert("Training failed: " + String(e));
    }
  }

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold">Trading Dashboard</h1>
        <div className="flex items-center space-x-4">
          <button
            onClick={handleTrain}
            className="px-4 py-2 bg-indigo-600 text-white rounded hover:bg-indigo-700 transition-colors text-sm font-medium"
          >
            Train Model
          </button>
          <div className="flex items-center space-x-2">
            <span
              className={`w-3 h-3 rounded-full ${wsConnected ? "bg-green-500" : "bg-red-500"
                }`}
              aria-label={wsConnected ? "Connected" : "Disconnected"}
              title={
                wsConnected
                  ? `Live: connected${lastReceived ? ' — last: ' + new Date(lastReceived).toLocaleString() : ''}`
                  : "Disconnected"
              }
            />
            <span className="text-sm text-gray-600">{wsConnected ? "Live" : "Disconnected"}</span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="col-span-2">
          <SymbolTable
            items={predictions.map((p) => ({
              symbol: p.symbol,
              price: p.price,
              signal: p.signal,
              confidence: p.confidence,
              probabilities: p.probabilities,
              timestamp: p.timestamp,
            }))}
            onSelect={(s) => setSelectedSymbol(s)}
          />
        </div>

        <div>
          <ModelPanel
            predictions={predictions.find((x) => x.symbol === selectedSymbol) || predictions[0] || {}}
            featureImportance={mlStatus?.last_training?.feature_importance || []}
          />
        </div>
      </div>

      <div className="mt-6">
        <h2 className="font-semibold mb-2">Chart</h2>

        <div className="flex items-center gap-3 mb-3">
          <label className="text-sm">Mode:</label>
          <div className="flex items-center space-x-2">
            <button
              onClick={() => setMode("realtime")}
              className={`px-3 py-1 rounded ${mode === "realtime" ? "bg-blue-500 text-white" : "bg-gray-100"}`}
            >
              Real-time
            </button>
            <button
              onClick={() => setMode("historical")}
              className={`px-3 py-1 rounded ${mode === "historical" ? "bg-blue-500 text-white" : "bg-gray-100"}`}
            >
              Historical
            </button>
          </div>

          <label className="text-sm ml-4">Timeframe:</label>
          <select value={timeframe} onChange={(e) => setTimeframe(e.target.value)} className="p-1 border rounded">
            <option value="1m">1m</option>
            <option value="5m">5m</option>
            <option value="15m">15m</option>
            <option value="1h">1h</option>
            <option value="4h">4h</option>
            <option value="1d">1d</option>
          </select>

          <div className="ml-auto flex items-center gap-2">
            <label className="text-sm">Indicators:</label>
            <label className="text-xs"><input type="checkbox" checked={indicators.ema} onChange={() => setIndicators(i => ({ ...i, ema: !i.ema }))} /> EMA</label>
            <label className="text-xs"><input type="checkbox" checked={indicators.rsi} onChange={() => setIndicators(i => ({ ...i, rsi: !i.rsi }))} /> RSI</label>
            <label className="text-xs"><input type="checkbox" checked={indicators.macd} onChange={() => setIndicators(i => ({ ...i, macd: !i.macd }))} /> MACD</label>
            <label className="text-xs"><input type="checkbox" checked={indicators.volume} onChange={() => setIndicators(i => ({ ...i, volume: !i.volume }))} /> Volume</label>
          </div>
        </div>

        <MLChartLoader data={ohlcData.length ? ohlcData : []} markers={markers} />
      </div>
    </div>
  );
}
