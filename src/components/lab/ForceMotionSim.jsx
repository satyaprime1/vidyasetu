import React, { useState, useEffect, useRef } from 'react';
import { Play, Pause, RotateCcw } from 'lucide-react';

const SURFACES = {
  ice: { label: 'Smooth Ice', frictionMax: 0, trackClass: 'bg-sky-100' },
  wood: { label: 'Rough Wood', frictionMax: 15, trackClass: 'bg-amber-200/80' },
  sand: { label: 'Sandpaper', frictionMax: 30, trackClass: 'bg-orange-200' },
};

export default function ForceMotionSim() {
  const [appliedForce, setAppliedForce] = useState(45);
  const [mass, setMass] = useState(5);
  const [surface, setSurface] = useState('wood');
  const [isRunning, setIsRunning] = useState(false);
  const [positionM, setPositionM] = useState(0); // 0 to 50 meters
  const [velocity, setVelocity] = useState(0);

  const velRef = useRef(velocity);
  velRef.current = velocity;
  const posRef = useRef(positionM);
  posRef.current = positionM;

  const maxFric = SURFACES[surface].frictionMax;
  const frictionForce = appliedForce > 0 ? Math.min(appliedForce, maxFric) : 0;
  const netForce = Math.max(0, appliedForce - frictionForce);
  const acceleration = mass > 0 ? netForce / mass : 0;

  useEffect(() => {
    if (!isRunning) return;
    let frameId;
    let lastTime = performance.now();
    let lastCommit = lastTime;

    const step = (now) => {
      const dt = Math.min(0.05, (now - lastTime) / 1000);
      lastTime = now;

      const nextVel = Math.min(30, velRef.current + acceleration * dt);
      const nextPos = posRef.current + nextVel * dt;

      velRef.current = nextVel;

      if (nextPos >= 50) {
        posRef.current = 50;
        setVelocity(nextVel);
        setPositionM(50);
        setIsRunning(false);
        return;
      }

      posRef.current = nextPos;
      if (now - lastCommit >= 40) {
        lastCommit = now;
        setVelocity(nextVel);
        setPositionM(nextPos);
      }
      frameId = requestAnimationFrame(step);
    };

    frameId = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frameId);
  }, [isRunning, acceleration]);

  const handleStart = () => {
    if (positionM >= 50) {
      setPositionM(0);
      setVelocity(0);
    }
    setIsRunning(true);
  };

  const handleReset = () => {
    setIsRunning(false);
    setPositionM(0);
    setVelocity(0);
    setAppliedForce(45);
    setMass(5);
    setSurface('wood');
  };

  const blockLeftPct = 6 + (positionM / 50) * 74;
  const appliedArrowWidth = Math.min(90, Math.max(16, appliedForce * 0.9));
  const frictionArrowWidth = Math.min(70, frictionForce * 1.6);

  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
      {/* Center: Large Physics Playground Canvas */}
      <div className="flex flex-col justify-between rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-5 xl:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-bold">
          <span className="rounded-xl bg-[#4338CA] px-3 py-1.5 text-white">
            Net Force: {netForce} N
          </span>
          <span className="rounded-xl bg-[#EDE9FE] px-3 py-1.5 text-[#4338CA]">
            Accel (a): {acceleration.toFixed(2)} m/s²
          </span>
          <span className="rounded-xl bg-emerald-50 px-3 py-1.5 text-[#16A34A]">
            Velocity (v): {velocity.toFixed(1)} m/s
          </span>
        </div>

        {/* Simulation Track */}
        <div className="relative my-5 h-48 w-full overflow-hidden rounded-2xl border border-[#DDD6FE] bg-white">
          {/* Distance markers */}
          <div className="flex justify-between px-6 pt-3 text-[10px] font-bold text-slate-400">
            <span>0 m</span>
            <span>12.5 m</span>
            <span>25 m</span>
            <span>37.5 m</span>
            <span>50 m</span>
          </div>

          {/* Surface strip */}
          <div className={`absolute inset-x-0 bottom-0 h-7 ${SURFACES[surface].trackClass}`} />

          {/* Moving Block + Force Arrows */}
          <div
            className="absolute bottom-7 flex items-center"
            style={{ left: `${blockLeftPct}%` }}
          >
            {/* Friction Arrow (leftward) */}
            {frictionForce > 0 && (
              <div
                className="mr-1 flex items-center justify-end"
                style={{ width: `${frictionArrowWidth}px` }}
                title={`Friction: ${frictionForce} N`}
              >
                <div className="h-0 w-0 border-y-4 border-r-8 border-y-transparent border-r-amber-500" />
                <div className="h-1.5 flex-1 bg-amber-500" />
              </div>
            )}

            {/* Crate */}
            <div className="flex h-16 w-16 flex-col items-center justify-center rounded-xl bg-[#4338CA] text-white shadow-md">
              <span className="text-xs font-extrabold">{mass} kg</span>
              <span className="text-[9px] text-indigo-200">
                {velocity.toFixed(1)} m/s
              </span>
            </div>

            {/* Applied Force Arrow (rightward) */}
            {appliedForce > 0 && (
              <div
                className="ml-1 flex items-center"
                style={{ width: `${appliedArrowWidth}px` }}
                title={`Applied Force: ${appliedForce} N`}
              >
                <div className="h-1.5 flex-1 bg-[#16A34A]" />
                <div className="h-0 w-0 border-y-4 border-l-8 border-y-transparent border-l-[#16A34A]" />
              </div>
            )}
          </div>
        </div>

        {/* Play / Pause / Reset */}
        <div className="flex flex-wrap items-center gap-2">
          {!isRunning ? (
            <button
              type="button"
              onClick={handleStart}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#16A34A] px-4 py-2 text-xs font-bold text-white hover:bg-emerald-700"
            >
              <Play className="h-3.5 w-3.5" />
              <span>Start Motion</span>
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setIsRunning(false)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-4 py-2 text-xs font-bold text-white hover:bg-amber-600"
            >
              <Pause className="h-3.5 w-3.5" />
              <span>Pause</span>
            </button>
          )}

          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#EDE9FE] bg-white px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-[#EDE9FE]/40"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span>Reset</span>
          </button>

          <span className="ml-auto text-xs font-semibold text-slate-500">
            Position: {positionM.toFixed(1)} m / 50 m
          </span>
        </div>
      </div>

      {/* Right: Controls & Observations */}
      <div className="flex flex-col justify-between gap-4 xl:col-span-5">
        <div className="space-y-4 rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-4">
          <h3 className="text-xs font-bold uppercase tracking-wider text-[#172033]">
            Physics Controls
          </h3>

          <div className="rounded-xl border border-[#EDE9FE] bg-white p-3.5">
            <div className="flex justify-between text-xs font-bold">
              <span>Applied Force</span>
              <span className="text-[#4338CA]">{appliedForce} N</span>
            </div>
            <input
              type="range"
              min={0}
              max={100}
              step={5}
              value={appliedForce}
              onChange={(e) => setAppliedForce(Number(e.target.value))}
              className="mt-2 w-full accent-[#4338CA]"
            />
          </div>

          <div className="rounded-xl border border-[#EDE9FE] bg-white p-3.5">
            <p className="text-xs font-bold text-[#172033]">Block Mass</p>
            <div className="mt-2 flex gap-2">
              {[2, 5, 10].map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMass(m)}
                  className={`flex-1 rounded-lg py-1.5 text-xs font-bold ${
                    mass === m
                      ? 'bg-[#4338CA] text-white'
                      : 'bg-[#F8F7FF] text-slate-600'
                  }`}
                >
                  {m} kg
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-[#EDE9FE] bg-white p-3.5">
            <p className="text-xs font-bold text-[#172033]">Surface Friction</p>
            <div className="mt-2 grid grid-cols-3 gap-2">
              {Object.entries(SURFACES).map(([key, cfg]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setSurface(key)}
                  className={`rounded-lg py-1.5 text-[11px] font-bold ${
                    surface === key
                      ? 'bg-[#8B5CF6] text-white'
                      : 'bg-[#F8F7FF] text-slate-600'
                  }`}
                >
                  {cfg.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Formula Readout */}
        <div className="rounded-2xl border border-[#EDE9FE] bg-white p-4 text-xs">
          <p className="font-bold uppercase tracking-wider text-slate-400">
            Live Calculation
          </p>
          <p className="mt-2 font-semibold text-[#172033]">
            Net Force = {appliedForce} N − {frictionForce} N ={' '}
            <span className="text-[#4338CA]">{netForce} N</span>
          </p>
          <p className="mt-1 font-semibold text-[#172033]">
            Acceleration = {netForce} N ÷ {mass} kg ={' '}
            <span className="text-[#16A34A]">{acceleration.toFixed(2)} m/s²</span>
          </p>
        </div>
      </div>
    </div>
  );
}
