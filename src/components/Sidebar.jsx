import React from 'react';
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
  WifiOff,
  FlaskConical,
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
}) {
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
        className={`fixed inset-y-0 left-0 z-50 flex w-68 flex-col border-r border-[#EDE9FE] bg-white transition-transform duration-200 ease-out lg:static lg:translate-x-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Brand Header */}
        <div className="flex h-16 items-center justify-between border-b border-[#EDE9FE] px-5">
          <button
            type="button"
            onClick={() => handleNav('dashboard')}
            className="flex items-center gap-3 text-left focus:outline-none"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#4338CA] text-white shadow-sm">
              <GraduationCap className="h-5 w-5" />
            </div>
            <div>
              <span className="block text-lg font-bold tracking-tight text-[#172033]">
                VidyaSetu
              </span>
              <span className="block text-[11px] font-medium text-[#8B5CF6]">
                Class 8 • తెలుగు & EN
              </span>
            </div>
          </button>

          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-[#F8F7FF] hover:text-[#172033] lg:hidden"
            aria-label="Close navigation menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Main Navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive =
              activePage === item.id ||
              (activePage === 'lesson-details' && item.id === 'explore');

            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleNav(item.id)}
                className={`group flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all ${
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
                <span className="truncate">
                  {language === 'te' ? item.labelTe : item.label}
                </span>
                {item.id === 'ai-assistant' && (
                  <span className="ml-auto rounded-full bg-[#4338CA] px-2 py-0.5 text-[10px] font-semibold text-white">
                    AI
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Bottom Offline-Ready Visual Card (UI only) */}
        <div className="p-4">
          <div className="rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-3.5">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#EDE9FE] text-[#4338CA]">
                <WifiOff className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-xs font-semibold text-[#172033]">
                  Offline-First Mode
                </p>
                <p className="truncate text-[11px] text-slate-500">
                  Class 8 Vault Ready
                </p>
              </div>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
