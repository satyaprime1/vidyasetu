import React, { useState, useRef, useEffect } from 'react';
import { Bell, Menu, Flame, CheckCircle2, Zap, LogIn, Lock } from 'lucide-react';
import { NOTIFICATIONS, STUDENT_PROFILE } from '../data/mockData';
import LanguageToggle from './common/LanguageToggle';
import SyncStatusIndicator from './offline/SyncStatusIndicator';

export default function TopNav({
  language,
  student = null,
  onToggleLanguage,
  onOpenMobileMenu,
  onNavigate,
  onOpenAuth,
  onLockSession,
  onSwitchStudent,
  isAuthenticated = false,
  syncStatus,
  onSyncNow,
  onRetryConflict,
  onKeepServerConflict,
  onKeepLocalConflict,
  xp = 0,
  notifications = NOTIFICATIONS,
  onMarkNotificationRead,
  onMarkAllNotificationsRead,
}) {
  const safeStudent = student || {
    name: 'Student',
    firstName: 'Student',
    avatarInitials: 'ST',
    grade: 'Class 8',
    school: 'VidyaSetu',
    streakDays: 0,
  };
  const [showNotifications, setShowNotifications] = useState(false);
  const [xpDelta, setXpDelta] = useState(null);
  const notifRef = useRef(null);
  const prevXpRef = useRef(xp);
  const notifList = Array.isArray(notifications) ? notifications : NOTIFICATIONS;
  const unreadCount = notifList.filter((n) => n.unread || n.is_read === false).length;

  useEffect(() => {
    if (xp > prevXpRef.current) {
      const diff = xp - prevXpRef.current;
      setXpDelta(diff);
      const timer = setTimeout(() => setXpDelta(null), 1800);
      prevXpRef.current = xp;
      return () => clearTimeout(timer);
    }
    prevXpRef.current = xp;
  }, [xp]);

  useEffect(() => {
    if (!showNotifications) return;
    const handleClickOutside = (e) => {
      if (notifRef.current && !notifRef.current.contains(e.target)) {
        setShowNotifications(false);
      }
    };
    const handleEscape = (e) => {
      if (e.key === 'Escape') setShowNotifications(false);
    };
    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleEscape);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleEscape);
    };
  }, [showNotifications]);

  return (
    <header className="vs-glass-nav sticky top-0 z-30 flex h-16 items-center justify-between border-b border-[#EDE9FE] px-4 sm:px-6 lg:px-8">
      {/* Left: Mobile menu + Welcome message */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="rounded-xl p-2 text-slate-600 hover:bg-[#F8F7FF] hover:text-[#172033] lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div>
          <p className="text-sm font-semibold text-[#172033] sm:text-base">
            {language === 'te'
              ? `నమస్కారం, ${safeStudent.firstName}!`
              : `Hello, ${safeStudent.firstName}!`}
          </p>
          <p className="hidden text-xs text-slate-500 sm:block">
            {safeStudent.grade} • {safeStudent.school}
          </p>
        </div>
      </div>

      {/* Right: Sync, XP, Streak, Language Selector, Notifications, Profile */}
      <div className="flex items-center gap-2 sm:gap-3">
        <SyncStatusIndicator
          syncStatus={syncStatus}
          isAuthenticated={isAuthenticated}
          onSyncNow={onSyncNow}
          onOpenAuth={onOpenAuth}
          onRetryConflict={onRetryConflict}
          onKeepServerConflict={onKeepServerConflict}
          onKeepLocalConflict={onKeepLocalConflict}
        />

        {/* XP pill with floating +XP feedback */}
        <div
          className="relative hidden items-center gap-1 rounded-full bg-amber-50 px-3 py-1.5 text-xs font-bold tabular-nums text-amber-700 sm:flex"
          title="Total XP earned"
        >
          <Zap className="h-3.5 w-3.5 text-amber-500" />
          <span>{xp} XP</span>
          {xpDelta !== null && (
            <span className="vs-xp-pop pointer-events-none absolute top-full left-1/2 mt-1 -translate-x-1/2 whitespace-nowrap rounded-full bg-[#4338CA] px-2 py-0.5 text-[10px] font-extrabold text-white shadow-sm">
              +{xpDelta} XP
            </span>
          )}
        </div>

        {/* Streak pill with gentle flame pulse */}
        <div
          className="hidden items-center gap-1.5 rounded-full bg-[#EDE9FE] px-3 py-1.5 text-xs font-semibold text-[#4338CA] md:flex"
          title="Current learning streak"
        >
          <Flame className="vs-flame-pulse h-3.5 w-3.5 text-[#8B5CF6]" />
          <span>{safeStudent.streakDays}d streak</span>
        </div>

        {/* Language Selector (English / తెలుగు) */}
        <LanguageToggle
          value={language}
          onChange={onToggleLanguage}
          enLabel="EN"
          teLabel="తెలుగు"
        />

        {/* Notification Bell */}
        <div className="relative" ref={notifRef}>
          <button
            type="button"
            onClick={() => setShowNotifications((prev) => !prev)}
            className="relative rounded-xl border border-[#EDE9FE] bg-white p-2 text-slate-600 transition-colors hover:bg-[#F8F7FF] hover:text-[#4338CA]"
            aria-label="Notifications"
          >
            <Bell className="h-4 w-4 sm:h-[18px] sm:w-[18px]" />
            {unreadCount > 0 && (
              <span className="vs-unread-dot absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-[#8B5CF6]" />
            )}
          </button>

          {showNotifications && (
            <div className="vs-glass-popover vs-popover-enter absolute right-0 mt-2 w-72 rounded-2xl border border-[#EDE9FE] p-3 sm:w-80">
              <div className="mb-2 flex items-center justify-between px-1">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Notifications
                </span>
                <div className="flex items-center gap-2">
                  {unreadCount > 0 && onMarkAllNotificationsRead && (
                    <button
                      type="button"
                      onClick={onMarkAllNotificationsRead}
                      className="text-[11px] font-semibold text-[#4338CA] hover:underline"
                    >
                      Mark all read
                    </button>
                  )}
                  <span className="rounded-full bg-[#EDE9FE] px-2 py-0.5 text-[11px] font-semibold text-[#4338CA]">
                    {unreadCount} new
                  </span>
                </div>
              </div>
              <div className="max-h-72 space-y-2 overflow-y-auto">
                {notifList.length === 0 ? (
                  <p className="py-4 text-center text-xs text-slate-400">
                    No notifications yet
                  </p>
                ) : (
                  notifList.map((n) => {
                    const isUnread = Boolean(n.unread || n.is_read === false);
                    return (
                      <button
                        key={n.id}
                        type="button"
                        onClick={() => isUnread && onMarkNotificationRead?.(n.id)}
                        className={`w-full rounded-xl p-2.5 text-left text-xs transition-colors ${
                          isUnread ? 'bg-[#F8F7FF] hover:bg-[#EDE9FE]/50' : 'bg-white'
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <p className="font-semibold text-[#172033]">{n.title}</p>
                          <span className="shrink-0 text-[10px] text-slate-400">
                            {n.time || (n.created_at ? new Date(n.created_at).toLocaleDateString() : '')}
                          </span>
                        </div>
                        <p className="mt-0.5 text-slate-600">{n.desc || n.message}</p>
                      </button>
                    );
                  })
                )}
              </div>
            </div>
          )}
        </div>

        {/* Lock & Session Buttons */}
        {onLockSession && (
          <button
            type="button"
            onClick={onLockSession}
            title="Lock screen"
            aria-label="Lock screen"
            className="hidden items-center gap-1 rounded-xl border border-[#EDE9FE] bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-600 transition-colors hover:bg-[#F8F7FF] hover:text-[#4338CA] sm:inline-flex"
          >
            <Lock className="h-3.5 w-3.5" />
            <span>Lock</span>
          </button>
        )}

        {onOpenAuth && (
          <button
            type="button"
            onClick={onOpenAuth}
            className="hidden items-center gap-1.5 rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3 py-1.5 text-xs font-semibold text-[#4338CA] transition-colors hover:bg-[#EDE9FE] sm:inline-flex"
          >
            <LogIn className="h-3.5 w-3.5" />
            <span>{isAuthenticated ? 'Session' : 'Account'}</span>
          </button>
        )}

        {/* Student Profile */}
        <button
          type="button"
          onClick={() => onNavigate('settings')}
          className="flex items-center gap-2.5 rounded-xl border border-[#EDE9FE] bg-white py-1 pr-2.5 pl-1.5 transition-colors hover:bg-[#F8F7FF]"
        >
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-[#4338CA] to-[#8B5CF6] text-xs font-bold text-white">
            {safeStudent.avatarInitials}
          </div>
          <div className="hidden text-left md:block">
            <p className="text-xs font-semibold text-[#172033] leading-tight">
              {safeStudent.name}
            </p>
            <p className="flex items-center gap-1 text-[10px] font-medium text-[#16A34A]">
              <CheckCircle2 className="h-2.5 w-2.5" />
              {safeStudent.grade} Student
            </p>
          </div>
        </button>
      </div>
    </header>
  );
}
