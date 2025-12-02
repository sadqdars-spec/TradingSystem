import React, { useState } from "react";
import PredictionCard from "./PredictionCard";

type Sym = {
  symbol: string;
  price: number;
  signal: string;
  confidence: number;
  probabilities?: any;
  timestamp?: string;
};

export default function SymbolTable({ items, onSelect }: { items: Sym[]; onSelect?: (symbol: string) => void }) {
  const [sortBy, setSortBy] = useState<
    "confidence" | "volatility" | "direction"
  >("confidence");

  const sorted = [...items].sort((a, b) => {
    if (sortBy === "confidence") return b.confidence - a.confidence;
    if (sortBy === "direction") return a.signal.localeCompare(b.signal);
    return 0;
  });

  return (
    <div>
      <div className="mb-3 flex items-center gap-3">
        <label className="text-sm">Sort:</label>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as any)}
          className="p-1 border rounded"
        >
          <option value="confidence">Confidence</option>
          <option value="direction">Direction</option>
        </select>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {sorted.map((s) => (
          <PredictionCard
            key={s.symbol}
            symbol={s.symbol}
            price={s.price}
            signal={s.signal}
            confidence={s.confidence}
            probabilities={s.probabilities}
            timestamp={s.timestamp}
            onClick={() => onSelect && onSelect(s.symbol)}
          />
        ))}
      </div>
    </div>
  );
}
