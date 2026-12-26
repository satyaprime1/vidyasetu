import React, { useState, useMemo } from 'react';
import { RotateCcw, CheckCircle2, Plus, Minus, Divide } from 'lucide-react';

const PRESETS = [
  { id: 'p1', label: '2x + 4 = 12', a: 2, b: 4, c: 12 },
  { id: 'p2', label: '3x + 3 = 15', a: 3, b: 3, c: 15 },
  { id: 'p3', label: '2x + 2 = 10', a: 2, b: 2, c: 10 },
];

function formatSide(xCount, cVal) {
  const parts = [];
  if (xCount > 0) parts.push(xCount === 1 ? 'x' : `${xCount}x`);
  if (cVal > 0) parts.push(`${cVal}`);
  return parts.length > 0 ? parts.join(' + ') : '0';
}

export default function AlgebraBalanceSim() {
  const [presetIdx, setPresetIdx] = useState(0);
  const [lhsX, setLhsX] = useState(2);
  const [lhsConst, setLhsConst] = useState(4);
  const [rhsConst, setRhsConst] = useState(12);
  const [steps, setSteps] = useState(['Start: 2x + 4 = 12']);

  const preset = PRESETS[presetIdx] || PRESETS[0];
  const trueX = (preset.c - preset.b) / (preset.a || 1);
  const lhsWeight = lhsX * trueX + lhsConst;
  const rhsWeight = rhsConst;
  const diff = lhsWeight - rhsWeight;
  const isBalanced = diff === 0;
  const isSolved = isBalanced && lhsX === 1 && lhsConst === 0;
  const tiltDeg = Math.max(-14, Math.min(14, diff * 1.6));
  const lhsText = useMemo(() => formatSide(lhsX, lhsConst), [lhsX, lhsConst]);

  const appendStep = (line) =>
    setSteps((prev) => [...prev.slice(-14), line]);

  const loadPreset = (idx) => {
    const p = PRESETS[idx];
    setPresetIdx(idx);
    setLhsX(p.a);
    setLhsConst(p.b);
    setRhsConst(p.c);
    setSteps([`Start: ${p.a}x + ${p.b} = ${p.c}`]);
  };

  const applyBothSides = (delta) => {
    if (lhsConst + delta < 0 || rhsConst + delta < 0) return;
    const nextLhsC = lhsConst + delta;
    const nextRhsC = rhsConst + delta;
    setLhsConst(nextLhsC);
    setRhsConst(nextRhsC);
    const opText = delta > 0 ? `+ ${delta}` : `− ${Math.abs(delta)}`;
    appendStep(`Both sides ${opText} → ${formatSide(lhsX, nextLhsC)} = ${nextRhsC}`);
  };

  const divideBothSides = () => {
    if (lhsX <= 1 || lhsConst !== 0 || rhsConst % lhsX !== 0) return;
    const divisor = lhsX;
    const nextRhs = rhsConst / divisor;
    setLhsX(1);
    setRhsConst(nextRhs);
    appendStep(`Divide both sides by ${divisor} → x = ${nextRhs}`);
  };

  const addLeftOnlyDemo = () => {
    setLhsConst((c) => c + 2);
    appendStep(
      `Added +2 ONLY to LHS → Unbalanced! (${formatSide(lhsX, lhsConst + 2)} ≠ ${rhsConst})`
    );
  };

  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
      {/* Center: Large Animated Balance Beam + Physical Weight Blocks */}
      <div className="flex flex-col justify-between rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-5 xl:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="rounded-xl bg-[#4338CA] px-3.5 py-1.5 text-sm font-extrabold text-white">
            {lhsText} = {rhsConst}
          </span>

          {isSolved ? (
            <span className="inline-flex items-center gap-1 rounded-xl bg-emerald-50 px-3 py-1.5 text-xs font-bold text-[#16A34A]">
              <CheckCircle2 className="h-4 w-4" />
              Solved! x = {rhsConst}
            </span>
          ) : isBalanced ? (
            <span className="rounded-xl bg-emerald-50 px-3 py-1.5 text-xs font-bold text-[#16A34A]">
              Scale Balanced
            </span>
          ) : (
            <span className="rounded-xl bg-rose-50 px-3 py-1.5 text-xs font-bold text-rose-600">
              Unbalanced ({lhsWeight} vs {rhsWeight})
            </span>
          )}
        </div>

        <svg
          viewBox="0 0 380 210"
          className="my-3 h-56 w-full"
          aria-label="Interactive algebra balance scale"
        >
          {/* Stand */}
          <line x1="190" y1="45" x2="190" y2="188" stroke="#4338CA" strokeWidth="6" strokeLinecap="round" />
          <line x1="130" y1="188" x2="250" y2="188" stroke="#4338CA" strokeWidth="6" strokeLinecap="round" />

          {/* Tilting Beam */}
          <g
            style={{
              transform: `rotate(${-tiltDeg}deg)`,
              transformOrigin: '190px 55px',
              transition: 'transform 300ms ease',
            }}
          >
            <line x1="55" y1="55" x2="325" y2="55" stroke="#8B5CF6" strokeWidth="6" strokeLinecap="round" />
            <circle cx="190" cy="55" r="8" fill="#4338CA" />

            {/* Left Pan */}
            <line x1="75" y1="55" x2="75" y2="95" stroke="#94A3B8" strokeWidth="2.5" />
            <rect
              x="18"
              y="95"
              width="114"
              height="68"
              rx="12"
              fill="#FFFFFF"
              stroke={isBalanced ? '#16A34A' : '#EF4444'}
              strokeWidth="2.5"
            />
            <text x="75" y="114" textAnchor="middle" fill="#64748B" fontSize="10" fontWeight="700">
              LHS ({lhsText})
            </text>
            {/* Visual x blocks */}
            {Array.from({ length: lhsX }, (_, i) => (
              <g key={`x-${i}`}>
                <rect x={26 + i * 24} y="122" width="20" height="22" rx="5" fill="#4338CA" />
                <text x={36 + i * 24} y="137" textAnchor="middle" fill="#FFFFFF" fontSize="10" fontWeight="800">
                  x
                </text>
              </g>
            ))}
            {lhsConst > 0 && (
              <g>
                <rect x="26" y="148" width="98" height="11" rx="4" fill="#EDE9FE" />
                <text x="75" y="157" textAnchor="middle" fill="#4338CA" fontSize="9" fontWeight="800">
                  +{lhsConst} units
                </text>
              </g>
            )}

            {/* Right Pan */}
            <line x1="305" y1="55" x2="305" y2="95" stroke="#94A3B8" strokeWidth="2.5" />
            <rect
              x="248"
              y="95"
              width="114"
              height="68"
              rx="12"
              fill="#FFFFFF"
              stroke={isBalanced ? '#16A34A' : '#EF4444'}
              strokeWidth="2.5"
            />
            <text x="305" y="114" textAnchor="middle" fill="#64748B" fontSize="10" fontWeight="700">
              RHS ({rhsConst})
            </text>
            <rect x="265" y="124" width="80" height="28" rx="8" fill="#16A34A" fillOpacity="0.15" />
            <text x="305" y="143" textAnchor="middle" fill="#16A34A" fontSize="14" fontWeight="800">
              {rhsConst}
            </text>
          </g>
        </svg>

        {/* Preset Switcher */}
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-bold text-slate-500">Equations:</span>
          {PRESETS.map((p, idx) => (
            <button
              key={p.id}
              type="button"
              onClick={() => loadPreset(idx)}
              className={`rounded-lg px-3 py-1.5 text-xs font-bold transition-colors ${
                presetIdx === idx
                  ? 'bg-[#4338CA] text-white'
                  : 'bg-white text-[#172033] border border-[#EDE9FE]'
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {/* Right: Operations & Step-by-Step Solver Log */}
      <div className="flex flex-col justify-between gap-4 xl:col-span-5">
        <div className="space-y-3 rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wider text-[#172033]">
              Balance Operations
            </h3>
            <button
              type="button"
              onClick={() => loadPreset(presetIdx)}
              className="inline-flex items-center gap-1 rounded-lg border border-[#EDE9FE] bg-white px-2.5 py-1 text-xs font-semibold text-slate-600"
            >
              <RotateCcw className="h-3 w-3" />
              <span>Reset</span>
            </button>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              disabled={lhsConst < 1 || rhsConst < 1}
              onClick={() => applyBothSides(-1)}
              className="inline-flex items-center justify-center gap-1 rounded-xl bg-white border border-[#EDE9FE] py-2.5 text-xs font-bold text-[#4338CA] hover:bg-[#EDE9FE] disabled:opacity-40"
            >
              <Minus className="h-3.5 w-3.5" />
              <span>1 Both Sides</span>
            </button>

            <button
              type="button"
              onClick={() => applyBothSides(1)}
              className="inline-flex items-center justify-center gap-1 rounded-xl bg-white border border-[#EDE9FE] py-2.5 text-xs font-bold text-[#4338CA] hover:bg-[#EDE9FE]"
            >
              <Plus className="h-3.5 w-3.5" />
              <span>1 Both Sides</span>
            </button>
          </div>

          <button
            type="button"
            disabled={lhsX <= 1 || lhsConst !== 0 || rhsConst % lhsX !== 0}
            onClick={divideBothSides}
            className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#4338CA] py-2.5 text-xs font-bold text-white hover:bg-[#3730A3] disabled:opacity-40"
          >
            <Divide className="h-3.5 w-3.5" />
            <span>Divide Both Sides by {lhsX}</span>
          </button>

          <button
            type="button"
            onClick={addLeftOnlyDemo}
            className="w-full rounded-xl border border-rose-200 bg-rose-50/70 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100"
          >
            Test: Add +2 to LHS Only (See Tilt!)
          </button>
        </div>

        {/* Step-by-Step Solving Log */}
        <div className="flex-1 rounded-2xl border border-[#EDE9FE] bg-white p-4">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
            Step-by-Step Solution
          </h3>
          <ol className="mt-2.5 max-h-40 space-y-1.5 overflow-y-auto text-xs">
            {steps.map((s, idx) => (
              <li
                key={idx}
                className="rounded-lg bg-[#F8F7FF] px-3 py-1.5 font-medium text-[#172033]"
              >
                {idx + 1}. {s}
              </li>
            ))}
          </ol>
        </div>
      </div>
    </div>
  );
}
