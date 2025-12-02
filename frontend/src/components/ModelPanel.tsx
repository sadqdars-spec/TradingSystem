import React from "react";

export default function ModelPanel({
  predictions,
  featureImportance,
}: {
  predictions?: any;
  featureImportance?: any[];
}) {
  const probs = predictions?.probabilities || {};
  const indicators = predictions?.indicators || {};

  return (
    <div className="p-4 border rounded bg-white shadow-sm">
      <h3 className="font-bold mb-3 text-lg text-gray-800">Model Transparency</h3>

      <div className="space-y-4">
        {/* Model Votes */}
        <div>
          <h4 className="text-sm font-semibold text-gray-600 mb-2">Ensemble Votes</h4>
          <div className="grid grid-cols-3 gap-2">
            {predictions?.model_votes && Object.entries(predictions.model_votes).map(([model, vote]) => (
              <div key={model} className="bg-gray-50 p-2 rounded border text-center">
                <div className="text-xs text-gray-500 capitalize">{model.replace('_', ' ')}</div>
                <div className={`font-bold text-sm ${vote === 'BUY' ? 'text-green-600' :
                    vote === 'SELL' ? 'text-red-600' : 'text-gray-600'
                  }`}>
                  {vote as string}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Indicators */}
        <div>
          <h4 className="text-sm font-semibold text-gray-600 mb-2">Key Indicators</h4>
          <div className="grid grid-cols-2 gap-3">
            <div className="flex justify-between items-center bg-gray-50 p-2 rounded">
              <span className="text-sm text-gray-600">RSI (14)</span>
              <span className={`font-mono font-bold ${indicators.rsi > 70 ? 'text-red-500' :
                  indicators.rsi < 30 ? 'text-green-500' : 'text-gray-700'
                }`}>
                {indicators.rsi?.toFixed(2) || '-'}
              </span>
            </div>
            <div className="flex justify-between items-center bg-gray-50 p-2 rounded">
              <span className="text-sm text-gray-600">MACD</span>
              <span className="font-mono font-bold text-gray-700">
                {indicators.macd?.toFixed(4) || '-'}
              </span>
            </div>
          </div>
        </div>

        {/* Feature Importance */}
        <div>
          <h4 className="text-sm font-semibold text-gray-600 mb-2">Top Feature Importance</h4>
          <div className="space-y-1 max-h-40 overflow-y-auto pr-1">
            {(featureImportance || []).slice(0, 8).map((f, i) => (
              <div key={i} className="flex items-center text-xs">
                <div className="w-24 truncate text-gray-600" title={f.feature}>{f.feature}</div>
                <div className="flex-1 mx-2 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-indigo-500 rounded-full"
                    style={{ width: `${Math.min(f.importance * 100 * 2, 100)}%` }}
                  />
                </div>
                <div className="w-12 text-right text-gray-500 font-mono">
                  {Number(f.importance).toFixed(3)}
                </div>
              </div>
            ))}
            {(!featureImportance || featureImportance.length === 0) && (
              <div className="text-xs text-gray-400 italic">No feature data available</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
