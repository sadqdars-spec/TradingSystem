import React from "react";

type Props = {
  symbol: string;
  price: number;
  signal: string;
  confidence: number;
  probabilities?: { [model: string]: number[] } | number[];
  timestamp?: string;
  key?: React.Key;
};

const colorFor = (signal: string) => {
  switch (signal.toUpperCase()) {
    case "BUY":
      return "bg-green-400";
    case "SELL":
      return "bg-red-400";
    case "HOLD":
      return "bg-blue-300";
    case "LONG":
      return "bg-orange-300";
    case "SHORT":
      return "bg-purple-300";
    default:
      return "bg-gray-200";
  }
};

const PredictionCard: React.FC<Props & { onClick?: (symbol: string) => void }> = ({
  symbol,
  price,
  signal,
  confidence,
  probabilities,
  timestamp,
  onClick,
}) => {
  return (
    <div
      onClick={() => onClick && onClick(symbol)}
      className="p-4 border rounded shadow-sm bg-white hover:shadow cursor-pointer"
    >
      <div className="flex items-center justify-between">
        <div>
          <div className="text-sm text-gray-500">{symbol}</div>
          <div className="text-xl font-bold">${price.toLocaleString()}</div>
        </div>
        <div className={`px-3 py-1 rounded ${colorFor(signal)} text-white`}>
          {signal}
        </div>
      </div>

      <div className="mt-3">
        <div className="text-sm text-gray-600">
          Confidence: <strong>{(confidence * 100).toFixed(1)}%</strong>
        </div>
        <div className="text-xs text-gray-500 mt-1">Timestamp: {timestamp}</div>
      </div>

      {probabilities && (
        <div className="mt-3 text-xs text-gray-700">
          <div className="font-semibold mb-1">Model Probabilities</div>
          <div className="space-y-1">
            {Object.entries(probabilities).map(([key, val]) => {
              // val might be a number or an array, handle both if needed, 
              // but based on API it seems to be a number (0-1)
              const pct = typeof val === 'number' ? val * 100 : 0;
              return (
                <div key={key} className="flex items-center justify-between">
                  <span className="w-12">{key}</span>
                  <div className="flex-1 mx-2 h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-blue-500"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <span className="w-8 text-right">{pct.toFixed(0)}%</span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};

export default PredictionCard;
