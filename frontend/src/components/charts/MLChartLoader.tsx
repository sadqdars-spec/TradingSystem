import React, { useEffect, useState } from "react";

type Ohlc = { time: any; open: number; high: number; low: number; close: number; volume?: number };

type Props = { data: Ohlc[]; markers?: any[] };

export default function MLChartLoader({ data, markers }: Props) {
  const [Comp, setComp] = useState<React.ComponentType<Props> | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    import("./MLChart")
      .then((m) => {
        if (!mounted) return;
        setComp(() => m.default);
      })
      .catch((e) => {
        console.error("Failed to load MLChart module:", e);
        if (mounted) setErr(String(e?.message || e));
      });
    return () => {
      mounted = false;
    };
  }, []);

  if (err) {
    return (
      <div className="p-6 bg-white rounded shadow text-sm text-gray-700">
        <div className="font-semibold text-gray-900">Chart unavailable</div>
        <div className="mt-2">The chart library failed to load: {err}</div>
        <div className="mt-2 text-xs text-gray-500">You can still use the dashboard; charts will be re-enabled once `lightweight-charts` is installed and the dev server restarted.</div>
      </div>
    );
  }

  if (!Comp) {
    return (
      <div className="p-6 bg-white rounded shadow text-sm text-gray-700">Loading chart...</div>
    );
  }

  return <Comp data={data} markers={markers} />;
}
