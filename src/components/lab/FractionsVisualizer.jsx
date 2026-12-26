import React, { useState, useMemo } from 'react';
import { RotateCcw, Plus, Minus } from 'lucide-react';

export default function FractionsVisualizer({ language = 'en' }) {
  const [denominator, setDenominator] = useState(8);
  const [selectedSlices, setSelectedSlices] = useState([0, 1, 2]);

  const selectedSet = useMemo(() => new Set(selectedSlices), [selectedSlices]);
  const numerator = selectedSlices.length;
  const remaining = denominator - numerator;
  const selectedPct = Math.round((numerator / denominator) * 100);
  const remainingPct = 100 - selectedPct;
  const decimal = (numerator / denominator).toFixed(2);

  const sliceGeometry = useMemo(() => {
    const cx = 120;
    const cy = 120;
    const r = 100;
    return Array.from({ length: denominator }, (_, i) => {
      const startAngle = (i * 2 * Math.PI) / denominator - Math.PI / 2;
      const endAngle = ((i + 1) * 2 * Math.PI) / denominator - Math.PI / 2;
      const x1 = cx + r * Math.cos(startAngle);
      const y1 = cy + r * Math.sin(startAngle);
      const x2 = cx + r * Math.cos(endAngle);
      const y2 = cy + r * Math.sin(endAngle);
      const largeArc = (2 * Math.PI) / denominator > Math.PI ? 1 : 0;
      const d = `M ${cx} ${cy} L ${x1} ${y1} A ${r} ${r} 0 ${largeArc} 1 ${x2} ${y2} Z`;
      const midAngle = (startAngle + endAngle) / 2;
      const lx = cx + r * 0.62 * Math.cos(midAngle);
      const ly = cy + r * 0.62 * Math.sin(midAngle);
      return { i, d, lx, ly };
    });
  }, [denominator]);

  const handleDenominatorChange = (newDenom) => {
    const clamped = Math.max(2, Math.min(12, newDenom));
    setDenominator(clamped);
    setSelectedSlices((prev) => prev.filter((i) => i < clamped));
  };

  const handleNumeratorChange = (newNum) => {
    const clamped = Math.max(0, Math.min(denominator, newNum));
    setSelectedSlices(Array.from({ length: clamped }, (_, i) => i));
  };

  const toggleSlice = (idx) => {
    setSelectedSlices((prev) =>
      prev.includes(idx) ? prev.filter((i) => i !== idx) : [...prev, idx]
    );
  };

  const handleReset = () => {
    setDenominator(8);
    setSelectedSlices([0, 1, 2]);
  };

  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
      {/* Center: Large Interactive Pizza + Remaining Fraction Visual */}
      <div className="flex flex-col items-center justify-between rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-5 xl:col-span-7">
        <div className="text-center">
          <p className="text-xs font-bold uppercase tracking-wider text-[#8B5CF6]">
            {language === 'te'
              ? 'ముక్కలపై క్లిక్ చేసి ఎంచుకోండి'
              : 'Click any slice to select or unselect'}
          </p>
        </div>

        <svg
          viewBox="0 0 240 240"
          className="my-4 h-60 w-60 select-none sm:h-64 sm:w-64"
          aria-label="Interactive fraction pizza"
        >
          {/* Outer crust ring */}
          <circle cx={120} cy={120} r={106} fill="#FDE68A" stroke="#F59E0B" strokeWidth="2" />
          {sliceGeometry.map(({ i, d, lx, ly }) => {
            const isSelected = selectedSet.has(i);

            return (
              <g
                key={i}
                onClick={() => toggleSlice(i)}
                className="cursor-pointer transition-opacity hover:opacity-90"
                role="button"
                tabIndex={0}
                aria-label={`Slice ${i + 1} ${isSelected ? 'selected' : 'unselected'}`}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    toggleSlice(i);
                  }
                }}
              >
                <path
                  d={d}
                  fill={isSelected ? '#4338CA' : '#FFFFFF'}
                  stroke="#DDD6FE"
                  strokeWidth="2.5"
                  className="transition-colors duration-200"
                />
                <text
                  x={lx}
                  y={ly + 4}
                  textAnchor="middle"
                  fontSize="11"
                  fontWeight="700"
                  fill={isSelected ? '#FFFFFF' : '#64748B'}
                >
                  {i + 1}
                </text>
              </g>
            );
          })}
        </svg>

        {/* Selected vs Remaining Fraction Bar */}
        <div className="w-full space-y-2">
          <div className="flex justify-between text-xs font-bold">
            <span className="text-[#4338CA]">
              Selected: {numerator}/{denominator} ({selectedPct}%)
            </span>
            <span className="text-[#16A34A]">
              Remaining: {remaining}/{denominator} ({remainingPct}%)
            </span>
          </div>
          <div className="flex h-7 w-full overflow-hidden rounded-xl border border-[#DDD6FE] bg-white">
            {Array.from({ length: denominator }, (_, i) => {
              const isSelected = selectedSet.has(i);
              return (
                <button
                  key={i}
                  type="button"
                  onClick={() => toggleSlice(i)}
                  className={`flex-1 border-r border-white last:border-r-0 transition-colors duration-200 ${
                    isSelected ? 'bg-[#4338CA]' : 'bg-emerald-100 hover:bg-emerald-200'
                  }`}
                  aria-label={`Bar segment ${i + 1}`}
                />
              );
            })}
          </div>
        </div>
      </div>

      {/* Right: Controls & Live Observations */}
      <div className="flex flex-col justify-between gap-4 xl:col-span-5">
        <div className="space-y-4 rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wider text-[#172033]">
              Controls
            </h3>
            <button
              type="button"
              onClick={handleReset}
              className="inline-flex items-center gap-1 rounded-lg border border-[#EDE9FE] bg-white px-2.5 py-1 text-xs font-semibold text-slate-600 hover:bg-[#EDE9FE]/50"
            >
              <RotateCcw className="h-3 w-3" />
              <span>Reset</span>
            </button>
          </div>

          {/* Numerator Control */}
          <div className="rounded-xl bg-white p-3.5 border border-[#EDE9FE]">
            <div className="flex items-center justify-between text-xs font-bold">
              <span>Numerator (లవం)</span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => handleNumeratorChange(numerator - 1)}
                  className="rounded-md bg-[#F8F7FF] p-1 text-[#4338CA] hover:bg-[#EDE9FE]"
                  aria-label="Decrease numerator"
                >
                  <Minus className="h-3.5 w-3.5" />
                </button>
                <span className="w-6 text-center text-sm text-[#4338CA]">{numerator}</span>
                <button
                  type="button"
                  onClick={() => handleNumeratorChange(numerator + 1)}
                  className="rounded-md bg-[#F8F7FF] p-1 text-[#4338CA] hover:bg-[#EDE9FE]"
                  aria-label="Increase numerator"
                >
                  <Plus className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
            <input
              type="range"
              min={0}
              max={denominator}
              value={numerator}
              onChange={(e) => handleNumeratorChange(Number(e.target.value))}
              className="mt-2 w-full accent-[#4338CA]"
            />
          </div>

          {/* Denominator Control (2–12) */}
          <div className="rounded-xl bg-white p-3.5 border border-[#EDE9FE]">
            <div className="flex items-center justify-between text-xs font-bold">
              <span>Denominator (హారం: 2–12)</span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => handleDenominatorChange(denominator - 1)}
                  className="rounded-md bg-[#F8F7FF] p-1 text-[#8B5CF6] hover:bg-[#EDE9FE]"
                  aria-label="Decrease denominator"
                >
                  <Minus className="h-3.5 w-3.5" />
                </button>
                <span className="w-6 text-center text-sm text-[#8B5CF6]">{denominator}</span>
                <button
                  type="button"
                  onClick={() => handleDenominatorChange(denominator + 1)}
                  className="rounded-md bg-[#F8F7FF] p-1 text-[#8B5CF6] hover:bg-[#EDE9FE]"
                  aria-label="Increase denominator"
                >
                  <Plus className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
            <input
              type="range"
              min={2}
              max={12}
              value={denominator}
              onChange={(e) => handleDenominatorChange(Number(e.target.value))}
              className="mt-2 w-full accent-[#8B5CF6]"
            />
          </div>
        </div>

        {/* Live Observations */}
        <div className="rounded-2xl border border-[#EDE9FE] bg-white p-4">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
            Live Observations
          </h3>
          <div className="mt-3 grid grid-cols-2 gap-2.5 text-center">
            <div className="rounded-xl bg-[#EDE9FE]/60 p-3">
              <span className="block text-[11px] font-semibold text-slate-500">
                Selected
              </span>
              <span className="text-lg font-extrabold text-[#4338CA]">
                {numerator}/{denominator}
              </span>
            </div>
            <div className="rounded-xl bg-emerald-50 p-3">
              <span className="block text-[11px] font-semibold text-slate-500">
                Remaining
              </span>
              <span className="text-lg font-extrabold text-[#16A34A]">
                {remaining}/{denominator}
              </span>
            </div>
            <div className="rounded-xl bg-[#F8F7FF] p-3">
              <span className="block text-[11px] font-semibold text-slate-500">
                Percentage
              </span>
              <span className="text-base font-extrabold text-[#172033]">
                {selectedPct}%
              </span>
            </div>
            <div className="rounded-xl bg-[#F8F7FF] p-3">
              <span className="block text-[11px] font-semibold text-slate-500">
                Decimal
              </span>
              <span className="text-base font-extrabold text-[#172033]">
                {decimal}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
