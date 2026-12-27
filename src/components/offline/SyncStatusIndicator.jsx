import React, { useState, useRef, useEffect } from 'react';
import {
  RefreshCw,
  CheckCircle2,
  WifiOff,
  AlertTriangle,
  Clock,
  RotateCcw,
} from 'lucide-react';

export default function SyncStatusIndicator({
  syncStatus,
  isAuthenticated,
  onSyncNow,
  onOpenAuth,
  onRetryConflict,
  onKeepServerConflict,
  onKeepLocalConflict,
}) {
  const [open, setOpen] = useState(false);
  const [busyEventId, setBusyEventId] = useState(null);
  const [actionError, setActionError] = useState(null);
  const popRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    const handleOutside = (e) => {
      if (popRef.current && !popRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    const handleEsc = (e) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', handleOutside);
    document.addEventListener('keydown', handleEsc);
    return () => {
      document.removeEventListener('mousedown', handleOutside);
      document.removeEventListener('keydown', handleEsc);
    };
  }, [open]);

  if (!syncStatus) return null;

  const {
    state = 'idle',
    isSyncing = false,
    pendingCount = 0,
    conflictCount = 0,
    rejectedCount = 0,
    conflicts = [],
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
  } else if (state === 'reconnecting') {
    label = pendingCount > 0 ? `Reconnecting (${pendingCount})` : 'Reconnecting...';
    pillClass = 'bg-amber-50 text-amber-700';
    Icon = RefreshCw;
  } else if (isSyncing || state === 'syncing') {
    label = 'Syncing...';
    pillClass = 'bg-[#EDE9FE] text-[#4338CA]';
    Icon = RefreshCw;
  } else if (state === 'auth_required') {
    label = pendingCount > 0 ? `Sign in (${pendingCount})` : 'Sign in';
    pillClass = 'bg-amber-50 text-amber-700';
    Icon = AlertTriangle;
  } else if (conflictCount > 0 || state === 'conflict') {
    label = `Conflict (${conflictCount})`;
    pillClass = 'bg-amber-50 text-amber-700';
    Icon = AlertTriangle;
  } else if (state === 'error' || rejectedCount > 0) {
    label = rejectedCount > 0 ? `Sync Failed (${rejectedCount})` : 'Sync Failed';
    pillClass = 'bg-rose-50 text-rose-700';
    Icon = AlertTriangle;
  } else if (pendingCount > 0) {
    label = `Pending (${pendingCount})`;
    pillClass = 'bg-[#EDE9FE] text-[#4338CA]';
    Icon = Clock;
  }

  const runConflictAction = async (eventId, handler) => {
    if (!handler || !eventId) return;
    setActionError(null);
    setBusyEventId(eventId);
    try {
      const res = await handler(eventId);
      if (res && res.ok === false) {
        setActionError(res.error || 'Could not update conflict. Event preserved safely.');
      }
    } catch {
      setActionError('Network error while resolving conflict. Event preserved safely.');
    } finally {
      setBusyEventId(null);
    }
  };

  const badgeCount = pendingCount + conflictCount + rejectedCount;

  return (
    <div className="relative" ref={popRef}>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-label="Synchronization status"
        className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1.5 text-xs font-semibold transition-colors sm:px-3 ${pillClass}`}
      >
        <Icon
          className={`h-3.5 w-3.5 shrink-0 ${
            isSyncing || state === 'reconnecting' ? 'animate-spin' : ''
          }`}
        />
        <span className="hidden md:inline">{label}</span>
        {badgeCount > 0 && (
          <span className="inline-flex h-4 min-w-4 items-center justify-center rounded-full bg-current/15 px-1 text-[10px] font-bold tabular-nums md:hidden">
            {badgeCount}
          </span>
        )}
      </button>

      {open && (
        <div className="vs-glass-popover vs-popover-enter fixed right-3 left-3 top-16 z-50 rounded-2xl border border-[#EDE9FE] p-4 text-xs sm:absolute sm:top-auto sm:left-auto sm:right-0 sm:mt-2 sm:w-80">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
            <span className="font-bold text-[#172033]">Offline Sync Status</span>
            <span className="font-semibold text-[#4338CA]">{label}</span>
          </div>

          {(state === 'offline' || state === 'reconnecting') && pendingCount > 0 && (
            <p className="mt-2.5 rounded-xl bg-amber-50 p-2.5 text-[11px] leading-relaxed text-amber-800">
              Your work is saved safely on this device. It will sync automatically when the internet connection returns.
            </p>
          )}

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
            {(lastError || actionError) && (
              <p className="rounded-lg bg-rose-50 p-2 text-[11px] text-rose-700">
                {actionError || lastError}
              </p>
            )}
          </div>

          {conflicts.length > 0 && (
            <div className="mt-3 space-y-2 border-t border-slate-100 pt-3">
              <p className="text-[11px] font-bold text-amber-800">
                Conflicts needing review ({conflicts.length})
              </p>
              <div className="max-h-40 space-y-2 overflow-y-auto pr-0.5">
                {conflicts.map((conf) => {
                  const isBusy = busyEventId === conf.event_id;
                  return (
                    <div
                      key={conf.event_id}
                      className="rounded-xl border border-amber-200 bg-amber-50/60 p-2.5"
                    >
                      <p className="truncate font-semibold text-[#172033]">
                        {conf.entity_type} #{conf.entity_id || '—'}
                      </p>
                      <p className="mt-0.5 text-[10px] text-slate-600">
                        {conf.conflict_reason || 'Conflict with server state'}
                      </p>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {onRetryConflict && (
                          <button
                            type="button"
                            disabled={isBusy || !isAuthenticated || state === 'offline'}
                            onClick={() => runConflictAction(conf.event_id, onRetryConflict)}
                            className="inline-flex items-center gap-1 rounded-lg border border-[#EDE9FE] bg-white px-2 py-1 text-[10px] font-semibold text-[#4338CA] hover:bg-[#F8F7FF] disabled:opacity-40"
                          >
                            <RotateCcw className="h-3 w-3" />
                            <span>Retry</span>
                          </button>
                        )}
                        {onKeepServerConflict && (
                          <button
                            type="button"
                            disabled={isBusy || !isAuthenticated || state === 'offline'}
                            onClick={() =>
                              runConflictAction(conf.event_id, onKeepServerConflict)
                            }
                            className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-[10px] font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-40"
                          >
                            Keep Server
                          </button>
                        )}
                        {onKeepLocalConflict && (
                          <button
                            type="button"
                            disabled={isBusy || !isAuthenticated || state === 'offline'}
                            onClick={() =>
                              runConflictAction(conf.event_id, onKeepLocalConflict)
                            }
                            className="rounded-lg bg-[#4338CA] px-2 py-1 text-[10px] font-semibold text-white hover:bg-[#3730A3] disabled:opacity-40"
                          >
                            Keep Local
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          <button
            type="button"
            disabled={isAuthenticated && (isSyncing || state === 'offline')}
            onClick={() => {
              if (!isAuthenticated) {
                setOpen(false);
                onOpenAuth?.();
                return;
              }
              onSyncNow?.();
            }}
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
