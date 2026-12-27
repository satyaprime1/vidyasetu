import React, { useState, useRef, useEffect } from 'react';
import {
  RefreshCw,
  CheckCircle2,
  WifiOff,
  AlertTriangle,
  Clock,
} from 'lucide-react';

export default function SyncStatusIndicator({
  syncStatus,
  isAuthenticated,
  onSyncNow,
}) {
  const [open, setOpen] = useState(false);
  const popRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    const handleOutside = (e) => {
      if (popRef.current && !popRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, [open]);

  if (!syncStatus) return null;

  const {
    state = 'idle',
    isSyncing = false,
    pendingCount = 0,
    conflictCount = 0,
    rejectedCount = 0,
    lastSyncAt,
    lastError,
  } = syncStatus;

  let label = 'Synced';
  let pillClass = 'bg-emerald-50 text-[#16A34A]';
  let Icon = CheckCircle2;

  if (state === 'offline') {
    label = pendingCount > 0 ? `Offline (${pendingCount})` : 'Offline';
    pillClass = 'bg-amber-50 text-amber-700';
    Icon = WifiOff;
  } else if (isSyncing || state === 'syncing') {
    label = 'Syncing...';
    pillClass = 'bg-[#EDE9FE] text-[#4338CA]';
    Icon = RefreshCw;
  } else if (conflictCount > 0 || state === 'conflict') {
    label = `Conflict (${conflictCount})`;
    pillClass = 'bg-amber-50 text-amber-700';
    Icon = AlertTriangle;
  } else if (state === 'error' || rejectedCount > 0) {
    label = 'Sync Failed';
    pillClass = 'bg-rose-50 text-rose-700';
    Icon = AlertTriangle;
  } else if (pendingCount > 0) {
    label = `Pending (${pendingCount})`;
    pillClass = 'bg-[#EDE9FE] text-[#4338CA]';
    Icon = Clock;
  }

  return (
    <div className="relative hidden md:block" ref={popRef}>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-label="Synchronization status"
        className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${pillClass}`}
      >
        <Icon className={`h-3.5 w-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
        <span>{label}</span>
      </button>

      {open && (
        <div className="vs-glass-popover vs-popover-enter absolute right-0 mt-2 w-72 rounded-2xl border border-[#EDE9FE] p-4 text-xs">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
            <span className="font-bold text-[#172033]">Offline Sync Status</span>
            <span className="font-semibold text-[#4338CA]">{label}</span>
          </div>

          <div className="mt-3 space-y-1.5 text-slate-600">
            <p className="flex justify-between">
              <span>Pending events</span>
              <strong className="tabular-nums text-[#172033]">{pendingCount}</strong>
            </p>
            <p className="flex justify-between">
              <span>Conflicts</span>
              <strong className="tabular-nums text-amber-700">{conflictCount}</strong>
            </p>
            <p className="flex justify-between">
              <span>Rejected</span>
              <strong className="tabular-nums text-rose-600">{rejectedCount}</strong>
            </p>
            {lastSyncAt && (
              <p className="pt-1 text-[11px] text-slate-400">
                Last synced: {new Date(lastSyncAt).toLocaleTimeString()}
              </p>
            )}
            {lastError && (
              <p className="rounded-lg bg-rose-50 p-2 text-[11px] text-rose-700">
                {lastError}
              </p>
            )}
          </div>

          <button
            type="button"
            disabled={!isAuthenticated || isSyncing || state === 'offline'}
            onClick={() => onSyncNow?.()}
            className="mt-3 flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#4338CA] py-2 text-xs font-semibold text-white hover:bg-[#3730A3] disabled:opacity-40"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
            <span>{isAuthenticated ? 'Sync Now' : 'Sign In to Sync'}</span>
          </button>
        </div>
      )}
    </div>
  );
}
