import React, { useState, useEffect } from 'react';
import {
  Home,
  BookOpen,
  Compass,
  ClipboardCheck,
  Sparkles,
  BarChart3,
  Settings,
  GraduationCap,
  X,
  Wifi,
  WifiOff,
  FlaskConical,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Home', labelTe: 'హోమ్', icon: Home },
  { id: 'my-learning', label: 'My Learning', labelTe: 'నా అభ్యాసం', icon: BookOpen },
  { id: 'explore', label: 'Explore Lessons', labelTe: 'పాఠాలు చూడండి', icon: Compass },
  { id: 'concept-lab', label: 'Concept Lab', labelTe: 'కాన్సెప్ట్ ల్యాబ్', icon: FlaskConical },
  { id: 'quizzes', label: 'Practice & Quizzes', labelTe: 'క్విజ్‌లు', icon: ClipboardCheck },
  { id: 'ai-assistant', label: 'AI Learning Assistant', labelTe: 'AI సహాయకుడు', icon: Sparkles },
  { id: 'progress', label: 'My Progress', labelTe: 'నా పురోగతి', icon: BarChart3 },
  { id: 'settings', label: 'Settings', labelTe: 'సెట్టింగ్స్', icon: Settings },
];

export default function Sidebar({
  activePage,
  onNavigate,
  language,
  mobileOpen,
  onCloseMobile,
  collapsed = false,
  onToggleCollapse,
}) {
  const [isOnline, setIsOnline] = useState(() =>
    typeof navigator === 'undefined' ? true : navigator.onLine !== false
  );

  useEffect(() => {
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);
  const handleNav = (id) => {
    onNavigate(id);
    onCloseMobile?.();
  };

  return (
    <>
      {/* Mobile backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-[#172033]/40 backdrop-blur-xs lg:hidden"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}

      <aside
        className={`vs-nav-elevated fixed inset-y-0 left-0 z-50 flex flex-col border-r border-[#EDE9FE] bg-white transition-all duration-300 ease-in-out lg:static lg:translate-x-0 ${
          mobileOpen ? 'translate-x-0 w-68' : '-translate-x-full'
        } ${collapsed ? 'lg:w-20' : 'lg:w-68'}`}
      >
        {/* Brand Header */}
        <div
          className={`flex h-16 items-center border-b border-[#EDE9FE] ${
            collapsed ? 'lg:justify-center lg:px-2 px-5 justify-between' : 'justify-between px-5'
          }`}
        >
          <button
            type="button"
            onClick={() => handleNav('dashboard')}
            title="VidyaSetu"
            className="flex items-center gap-3 text-left focus:outline-none"
          >
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#4338CA] text-white shadow-sm">
              <GraduationCap className="h-5 w-5" />
            </div>
            <div className={collapsed ? 'lg:hidden' : ''}>
              <span className="block text-lg font-bold tracking-tight text-[#172033]">
                VidyaSetu
              </span>
              <span className="block text-[11px] font-medium text-[#8B5CF6]">
                Class 8 • తెలుగు & EN
              </span>
            </div>
          </button>

          {/* Mobile close button */}
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-[#F8F7FF] hover:text-[#172033] lg:hidden"
            aria-label="Close navigation menu"
          >
            <X className="h-5 w-5" />
          </button>

          {/* Desktop collapse/expand toggle */}
          {!collapsed && (
            <button
              type="button"
              onClick={onToggleCollapse}
              aria-label="Collapse sidebar"
              aria-expanded="true"
              title="Collapse sidebar"
              className="hidden rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-[#F8F7FF] hover:text-[#4338CA] lg:inline-flex"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
          )}
        </div>

        {/* Expand button when collapsed */}
        {collapsed && (
          <div className="hidden justify-center border-b border-[#EDE9FE] py-2 lg:flex">
            <button
              type="button"
              onClick={onToggleCollapse}
              aria-label="Expand sidebar"
              aria-expanded="false"
              title="Expand sidebar"
              className="rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-[#F8F7FF] hover:text-[#4338CA]"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* Navigation Links */}
        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Main Navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive =
              activePage === item.id ||
              (activePage === 'lesson-details' && item.id === 'explore');
            const label = language === 'te' ? item.labelTe : item.label;

            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleNav(item.id)}
                title={collapsed ? label : undefined}
                aria-label={label}
                className={`group flex w-full items-center rounded-xl py-2.5 text-sm font-medium transition-all ${
                  collapsed ? 'lg:justify-center lg:px-0 gap-3 px-3.5' : 'gap-3 px-3.5'
                } ${
                  isActive
                    ? 'bg-[#EDE9FE] text-[#4338CA] shadow-2xs'
                    : 'text-slate-600 hover:bg-[#F8F7FF] hover:text-[#172033]'
                }`}
              >
                <Icon
                  className={`h-[18px] w-[18px] shrink-0 transition-colors ${
                    isActive
                      ? 'text-[#4338CA]'
                      : 'text-slate-400 group-hover:text-[#4338CA]'
                  }`}
                />
                <span className={`truncate ${collapsed ? 'lg:hidden' : ''}`}>
                  {label}
                </span>
                {item.id === 'ai-assistant' && (
                  <span
                    className={`ml-auto rounded-full bg-[#4338CA] px-2 py-0.5 text-[10px] font-semibold text-white ${
                      collapsed ? 'lg:hidden' : ''
                    }`}
                  >
                    AI
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Bottom Connectivity Status Card */}
        <div className={collapsed ? 'lg:p-3 p-4' : 'p-4'}>
          <div
            title={
              collapsed
                ? isOnline
                  ? 'Online Mode: Live AI & Sync Ready'
                  : 'Offline Mode: Class 8 Vault Ready'
                : undefined
            }
            className={`rounded-2xl border ${
              isOnline
                ? 'border-emerald-500/30 bg-emerald-50/70'
                : 'border-[#EDE9FE] bg-[#F8F7FF]'
            } ${
              collapsed ? 'lg:flex lg:justify-center lg:p-2.5 p-3.5' : 'p-3.5'
            }`}
          >
            <div className="flex items-center gap-2.5">
              <div
                className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                  isOnline
                    ? 'bg-emerald-100 text-emerald-700'
                    : 'bg-[#EDE9FE] text-[#4338CA]'
                }`}
              >
                {isOnline ? (
                  <Wifi className="h-4 w-4" />
                ) : (
                  <WifiOff className="h-4 w-4" />
                )}
              </div>
              <div className={`min-w-0 ${collapsed ? 'lg:hidden' : ''}`}>
                <p className="truncate text-xs font-semibold text-[#172033]">
                  {isOnline ? 'Online Mode' : 'Offline Mode'}
                </p>
                <p className="truncate text-[11px] text-slate-500">
                  {isOnline ? 'Live AI & Sync Ready' : 'Class 8 Vault Ready'}
                </p>
              </div>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
