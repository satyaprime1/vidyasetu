import React, { useState } from 'react';
import { Power, RotateCcw, Zap } from 'lucide-react';

function computeCircuitState({ hasBattery, hasBulb, switchClosed, hasResistor, voltage }) {
  const isCircuitComplete = hasBattery && hasBulb && switchClosed;
  const totalResistance = (hasBulb ? 3 : 0) + (hasResistor ? 3 : 0);
  const currentNum =
    isCircuitComplete && totalResistance > 0 ? voltage / totalResistance : 0;
  const brightnessPct = isCircuitComplete
    ? Math.min(100, Math.round((currentNum / 2) * 100))
    : 0;
  const flowDurationSec = Math.max(0.35, 1.5 - currentNum * 0.45);
  return {
    isCircuitComplete,
    totalResistance,
    currentStr: currentNum.toFixed(2),
    brightnessPct,
    flowDurationSec,
  };
}

export default function CircuitSimulator() {
  const [hasBattery, setHasBattery] = useState(true);
  const [hasBulb, setHasBulb] = useState(true);
  const [switchClosed, setSwitchClosed] = useState(true);
  const [hasResistor, setHasResistor] = useState(false);
  const [voltage, setVoltage] = useState(3);

  const {
    isCircuitComplete,
    totalResistance,
    currentStr,
    brightnessPct,
    flowDurationSec,
  } = computeCircuitState({
    hasBattery,
    hasBulb,
    switchClosed,
    hasResistor,
    voltage,
  });

  const handleReset = () => {
    setHasBattery(true);
    setHasBulb(true);
    setSwitchClosed(true);
    setHasResistor(false);
    setVoltage(3);
  };

  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
      {/* Center: Large Interactive Circuit Board */}
      <div className="flex flex-col justify-between rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-5 xl:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-bold">
          <span
            className={`rounded-xl px-3 py-1.5 ${
              isCircuitComplete
                ? 'bg-emerald-50 text-[#16A34A]'
                : 'bg-slate-200 text-slate-700'
            }`}
          >
            {isCircuitComplete
              ? 'Closed Circuit (Current Flowing)'
              : 'Open / Incomplete Circuit'}
          </span>
          <span className="rounded-xl bg-[#EDE9FE] px-3 py-1.5 text-[#4338CA]">
            Current: {currentStr} A
          </span>
        </div>

        <svg
          viewBox="0 0 380 220"
          className="my-3 h-56 w-full select-none"
          aria-label="Interactive electric circuit board"
        >
          {/* Base Wire Loop */}
          <rect
            x="55"
            y="40"
            width="270"
            height="140"
            rx="16"
            fill="none"
            stroke={isCircuitComplete ? '#4338CA' : '#94A3B8'}
            strokeWidth="4.5"
          />

          {/* Animated Current Flow Dots when Closed */}
          {isCircuitComplete && (
            <rect
              x="55"
              y="40"
              width="270"
              height="140"
              rx="16"
              fill="none"
              stroke="#FACC15"
              strokeWidth="4"
              strokeDasharray="6 18"
            >
              <animate
                attributeName="stroke-dashoffset"
                from="24"
                to="0"
                dur={`${flowDurationSec}s`}
                repeatCount="indefinite"
              />
            </rect>
          )}

          {/* Battery Slot (Left) */}
          <g onClick={() => setHasBattery((b) => !b)} className="cursor-pointer">
            <rect
              x="25"
              y="80"
              width="60"
              height="60"
              rx="12"
              fill={hasBattery ? '#FFFFFF' : '#F1F5F9'}
              stroke={hasBattery ? '#4338CA' : '#CBD5E1'}
              strokeWidth="2.5"
              strokeDasharray={hasBattery ? 'none' : '4 4'}
            />
            <text x="55" y="106" textAnchor="middle" fill="#4338CA" fontSize="11" fontWeight="800">
              {hasBattery ? `${voltage}V` : 'Empty'}
            </text>
            <text x="55" y="122" textAnchor="middle" fill="#64748B" fontSize="9" fontWeight="600">
              Battery
            </text>
          </g>

          {/* Switch Slot (Top) */}
          <g onClick={() => setSwitchClosed((s) => !s)} className="cursor-pointer">
            <rect
              x="140"
              y="22"
              width="100"
              height="36"
              rx="10"
              fill="#FFFFFF"
              stroke={switchClosed ? '#16A34A' : '#8B5CF6'}
              strokeWidth="2.5"
            />
            <text x="190" y="44" textAnchor="middle" fill="#172033" fontSize="11" fontWeight="800">
              {switchClosed ? 'Switch: ON' : 'Switch: OFF'}
            </text>
          </g>

          {/* Bulb Slot (Right) */}
          <g onClick={() => setHasBulb((b) => !b)} className="cursor-pointer">
            <circle
              cx="325"
              cy="110"
              r="30"
              fill={
                isCircuitComplete
                  ? `rgba(250, 204, 21, ${0.25 + (brightnessPct / 100) * 0.75})`
                  : '#FFFFFF'
              }
              stroke={hasBulb ? (isCircuitComplete ? '#EAB308' : '#64748B') : '#CBD5E1'}
              strokeWidth="3"
              strokeDasharray={hasBulb ? 'none' : '4 4'}
            />
            <text x="325" y="114" textAnchor="middle" fill="#172033" fontSize="11" fontWeight="800">
              {hasBulb ? 'Bulb' : 'No Bulb'}
            </text>
          </g>

          {/* Resistor Slot (Bottom) */}
          <g onClick={() => setHasResistor((r) => !r)} className="cursor-pointer">
            <rect
              x="140"
              y="162"
              width="100"
              height="34"
              rx="10"
              fill={hasResistor ? '#EDE9FE' : '#FFFFFF'}
              stroke={hasResistor ? '#4338CA' : '#CBD5E1'}
              strokeWidth="2"
            />
            <text x="190" y="183" textAnchor="middle" fill="#172033" fontSize="10" fontWeight="700">
              {hasResistor ? 'Resistor (+3Ω)' : 'Wire (0Ω)'}
            </text>
          </g>
        </svg>

        <p className="text-center text-[11px] font-semibold text-slate-500">
          Tip: Click Battery, Switch, Bulb, or Resistor directly on the board!
        </p>
      </div>

      {/* Right: Controls & Observations */}
      <div className="flex flex-col justify-between gap-4 xl:col-span-5">
        <div className="space-y-3 rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wider text-[#172033]">
              Circuit Board Controls
            </h3>
            <button
              type="button"
              onClick={handleReset}
              className="inline-flex items-center gap-1 rounded-lg border border-[#EDE9FE] bg-white px-2.5 py-1 text-xs font-semibold text-slate-600"
            >
              <RotateCcw className="h-3 w-3" />
              <span>Reset</span>
            </button>
          </div>

          <button
            type="button"
            onClick={() => setSwitchClosed((s) => !s)}
            className={`flex w-full items-center justify-center gap-1.5 rounded-xl py-2.5 text-xs font-bold ${
              switchClosed
                ? 'bg-[#16A34A] text-white'
                : 'bg-slate-200 text-slate-700'
            }`}
          >
            <Power className="h-3.5 w-3.5" />
            <span>{switchClosed ? 'Switch Closed (ON)' : 'Switch Open (OFF)'}</span>
          </button>

          <div className="rounded-xl border border-[#EDE9FE] bg-white p-3">
            <p className="text-xs font-bold text-[#172033]">Battery Voltage</p>
            <div className="mt-2 flex gap-2">
              {[1.5, 3, 6].map((v) => (
                <button
                  key={v}
                  type="button"
                  onClick={() => {
                    setHasBattery(true);
                    setVoltage(v);
                  }}
                  className={`flex-1 rounded-lg py-1.5 text-xs font-bold ${
                    hasBattery && voltage === v
                      ? 'bg-[#4338CA] text-white'
                      : 'bg-[#F8F7FF] text-slate-600'
                  }`}
                >
                  {v}V
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => setHasResistor((r) => !r)}
              className={`rounded-xl py-2 text-xs font-bold ${
                hasResistor
                  ? 'bg-[#8B5CF6] text-white'
                  : 'border border-[#EDE9FE] bg-white text-slate-700'
              }`}
            >
              {hasResistor ? 'Remove Resistor' : 'Add Resistor (+3Ω)'}
            </button>
            <button
              type="button"
              onClick={() => setHasBulb((b) => !b)}
              className={`rounded-xl py-2 text-xs font-bold ${
                hasBulb
                  ? 'border border-[#EDE9FE] bg-white text-slate-700'
                  : 'bg-rose-50 text-rose-700 border border-rose-200'
              }`}
            >
              {hasBulb ? 'Remove Bulb' : 'Connect Bulb'}
            </button>
          </div>
        </div>

        {/* Live Observations */}
        <div className="rounded-2xl border border-[#EDE9FE] bg-white p-4">
          <div className="flex items-center justify-between text-xs font-bold">
            <span className="text-slate-400 uppercase tracking-wider">
              Observations
            </span>
            <span className="inline-flex items-center gap-1 text-[#4338CA]">
              <Zap className="h-3.5 w-3.5" />
              Brightness: {brightnessPct}%
            </span>
          </div>
          <div className="mt-2.5 h-2.5 w-full overflow-hidden rounded-full bg-[#EDE9FE]">
            <div
              className="h-full rounded-full bg-amber-400 transition-all duration-300"
              style={{ width: `${brightnessPct}%` }}
            />
          </div>
          <p className="mt-3 text-xs text-slate-600">
            I = V / R = {hasBattery ? voltage : 0}V ÷ {totalResistance}Ω ={' '}
            <strong className="text-[#4338CA]">{currentStr} A</strong>
          </p>
        </div>
      </div>
    </div>
  );
}
