import React, { useEffect, useRef } from "react";
// Import as any to avoid type resolution issues with the library's missing types
// (we provide a lightweight ambient declaration in `src/types`, but the
// dev typechecker can still intermittently complain). Using require keeps
// compilation stable while we use a small set of API surface.
// eslint-disable-next-line @typescript-eslint/no-var-requires
import { createChart } from "lightweight-charts";

type Ohlc = {
  time: string | number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
};
type Marker = {
  time: string | number;
  position: "aboveBar" | "belowBar";
  color: string;
  shape: "arrowUp" | "arrowDown" | "circle";
  text?: string;
};

export default function MLChart({
  data,
  markers,
  tradeSetup,
}: {
  data: Ohlc[];
  markers?: Marker[];
  tradeSetup?: {
    stopLoss: number;
    takeProfit: number;
    entryPrice: number;
    signal: string;
  };
}) {
  const ref = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<any | null>(null);
  const seriesRef = useRef<any | null>(null);

  useEffect(() => {
    if (!ref.current) return;

    // Initialize Chart
    chartRef.current = createChart(ref.current, {
      width: ref.current.clientWidth,
      height: 320,
      layout: { background: { color: "#ffffff" }, textColor: "#000000" },
      grid: {
        vertLines: { color: "#f0f3fa" },
        horzLines: { color: "#f0f3fa" },
      },
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
      },
    });

    // Add Series
    const candlestickSeries = chartRef.current.addCandlestickSeries({
      upColor: "#26a69a",
      downColor: "#ef5350",
      borderVisible: false,
      wickUpColor: "#26a69a",
      wickDownColor: "#ef5350",
    });
    seriesRef.current = candlestickSeries;

    // Set Data
    console.log("MLChart received data:", data.length, "candles");
    if (data.length > 0) {
      console.log("Sample candle:", data[0]);
    }

    const formatted = data.map(
      (d) =>
        ({
          time:
            typeof d.time === "string"
              ? d.time
              : (d.time as number),
          open: d.open,
          high: d.high,
          low: d.low,
          close: d.close,
        }) as any,
    );
    candlestickSeries.setData(formatted);

    // Set Markers
    if (markers && markers.length > 0) {
      const m = markers.map((x) => ({
        time: x.time as any,
        position: x.position,
        color: x.color,
        shape: x.shape,
        text: x.text,
      }));
      candlestickSeries.setMarkers(m as any);
    }

    // Draw Trade Setup (SL/TP)
    if (tradeSetup) {
      // Stop Loss
      candlestickSeries.createPriceLine({
        price: tradeSetup.stopLoss,
        color: "#ef5350",
        lineWidth: 2,
        lineStyle: 2, // Dashed
        axisLabelVisible: true,
        title: "SL",
      });

      // Take Profit
      candlestickSeries.createPriceLine({
        price: tradeSetup.takeProfit,
        color: "#26a69a",
        lineWidth: 2,
        lineStyle: 2, // Dashed
        axisLabelVisible: true,
        title: "TP",
      });

      // Entry
      candlestickSeries.createPriceLine({
        price: tradeSetup.entryPrice,
        color: "#2962FF",
        lineWidth: 1,
        lineStyle: 0, // Solid
        axisLabelVisible: true,
        title: "ENTRY",
      });
    }

    const resize = () =>
      chartRef.current &&
      chartRef.current.resize(ref.current!.clientWidth, 320);
    window.addEventListener("resize", resize);
    return () => {
      window.removeEventListener("resize", resize);
      chartRef.current && chartRef.current.remove();
    };
  }, [data, markers, tradeSetup]);

  return <div ref={ref} style={{ width: "100%", height: "320px", backgroundColor: "#f0f0f0" }} />;
}
