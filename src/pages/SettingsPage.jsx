import React, { useState, useRef, useEffect } from 'react';
import {
  User,
  Globe,
  Bell,
  CheckCircle2,
  Sun,
  Moon,
  Monitor,
  Palette,
} from 'lucide-react';
import { STUDENT_PROFILE } from '../data/mockData';
import { useTheme } from '../context/ThemeContext';

const THEME_OPTIONS = [
  {
    id: 'light',
    label: 'Light',
    desc: 'Bright lavender workspace',
    icon: Sun,
  },
  {
    id: 'dark',
    label: 'Dark',
    desc: 'Low-glare indigo night theme',
    icon: Moon,
  },
  {
    id: 'system',
    label: 'System Default',
    desc: 'Follows device appearance',
    icon: Monitor,
  },
];

export default function SettingsPage({
  language,
  student = STUDENT_PROFILE,
  onToggleLanguage,
  onSaveSettings,
  isAuthenticated = false,
}) {
  const { theme, setTheme, resolvedTheme } = useTheme();
  const [name, setName] = useState(student.name);
  const [school, setSchool] = useState(student.school);
  const [dailyGoal, setDailyGoal] = useState(student.dailyGoalMinutes);
  const [reminders, setReminders] = useState(true);
  const [bilingualHints, setBilingualHints] = useState(true);
  const [savedToast, setSavedToast] = useState(false);
  const toastTimerRef = useRef(null);

  useEffect(() => {
    setName(student?.name || '');
    setSchool(student?.school || '');
    setDailyGoal(student?.dailyGoalMinutes || 45);
  }, [student?.name, student?.school, student?.dailyGoalMinutes]);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    };
  }, []);

  const handleSave = (e) => {
    e.preventDefault();
    onSaveSettings?.({
      name: name.trim() || student.name,
      school: school.trim() || student.school,
      dailyGoalMinutes: dailyGoal,
      reminders,
      bilingualHints,
    });
    setSavedToast(true);
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    toastTimerRef.current = setTimeout(() => setSavedToast(false), 2500);
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172033]">
          {language === 'te' ? 'సెట్టింగ్స్' : 'Settings'}
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Personalize your VidyaSetu Class 8 workspace, appearance, and language preferences.
        </p>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        {/* Appearance Section */}
        <section
          aria-labelledby="appearance-heading"
          className="vs-card rounded-2xl border border-[#EDE9FE] bg-white p-6"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <Palette className="h-5 w-5 text-[#4338CA]" />
              <h2
                id="appearance-heading"
                className="text-base font-bold text-[#172033]"
              >
                Appearance
              </h2>
            </div>
            <span className="rounded-full bg-[#EDE9FE] px-2.5 py-0.5 text-[11px] font-semibold text-[#4338CA]">
              Active: {resolvedTheme === 'dark' ? 'Dark' : 'Light'}
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Customize how VidyaSetu looks on your device.
          </p>

          <div
            className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3"
            role="radiogroup"
            aria-label="Theme mode"
          >
            {THEME_OPTIONS.map((opt) => {
              const Icon = opt.icon;
              const isSelected = theme === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  role="radio"
                  aria-checked={isSelected}
                  onClick={() => setTheme(opt.id)}
                  className={`flex flex-col items-start gap-2 rounded-2xl border p-4 text-left transition-all ${
                    isSelected
                      ? 'border-[#4338CA] bg-[#EDE9FE]/70 ring-2 ring-[#4338CA]/30'
                      : 'border-[#EDE9FE] bg-[#F8F7FF]/60 hover:border-[#8B5CF6]/50'
                  }`}
                >
                  <div
                    className={`flex h-9 w-9 items-center justify-center rounded-xl ${
                      isSelected
                        ? 'bg-[#4338CA] text-white'
                        : 'bg-white text-slate-500'
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-sm font-bold text-[#172033]">
                      {opt.label}
                    </p>
                    <p className="mt-0.5 text-[11px] text-slate-500">
                      {opt.desc}
                    </p>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Student Profile */}
        <div className="rounded-2xl border border-[#EDE9FE] bg-white p-6 shadow-xs">
          <div className="flex items-center gap-2.5">
            <User className="h-5 w-5 text-[#4338CA]" />
            <h2 className="text-base font-bold text-[#172033]">
              Student Profile
            </h2>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-500">
                Student Name
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3.5 py-2.5 text-sm font-medium text-[#172033] focus:border-[#4338CA] focus:bg-white focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-500">
                School ({student.grade})
              </label>
              <input
                type="text"
                value={school}
                onChange={(e) => setSchool(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3.5 py-2.5 text-sm font-medium text-[#172033] focus:border-[#4338CA] focus:bg-white focus:outline-none"
              />
            </div>
          </div>
        </div>

        {/* Language & Learning Preferences */}
        <div className="rounded-2xl border border-[#EDE9FE] bg-white p-6 shadow-xs">
          <div className="flex items-center gap-2.5">
            <Globe className="h-5 w-5 text-[#4338CA]" />
            <h2 className="text-base font-bold text-[#172033]">
              Language & Study Goal
            </h2>
          </div>

          <div className="mt-4 space-y-5">
            <div>
              <p className="text-xs font-semibold text-slate-500">
                Preferred Interface Language
              </p>
              <div className="mt-2 flex gap-3">
                <button
                  type="button"
                  onClick={() => onToggleLanguage('en')}
                  className={`rounded-xl px-4 py-2 text-xs font-semibold transition-all ${
                    language === 'en'
                      ? 'bg-[#4338CA] text-white'
                      : 'border border-[#EDE9FE] bg-[#F8F7FF] text-slate-600'
                  }`}
                >
                  English
                </button>
                <button
                  type="button"
                  onClick={() => onToggleLanguage('te')}
                  className={`rounded-xl px-4 py-2 text-xs font-semibold transition-all ${
                    language === 'te'
                      ? 'bg-[#4338CA] text-white'
                      : 'border border-[#EDE9FE] bg-[#F8F7FF] text-slate-600'
                  }`}
                >
                  తెలుగు (Telugu)
                </button>
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-500">
                  Daily Study Goal
                </span>
                <span className="font-bold text-[#4338CA]">
                  {dailyGoal} minutes / day
                </span>
              </div>
              <input
                type="range"
                min={15}
                max={90}
                step={15}
                value={dailyGoal}
                onChange={(e) => setDailyGoal(Number(e.target.value))}
                className="mt-2 w-full accent-[#4338CA]"
              />
            </div>
          </div>
        </div>

        {/* Notifications & Accessibility */}
        <div className="rounded-2xl border border-[#EDE9FE] bg-white p-6 shadow-xs">
          <div className="flex items-center gap-2.5">
            <Bell className="h-5 w-5 text-[#4338CA]" />
            <h2 className="text-base font-bold text-[#172033]">
              Preferences
            </h2>
          </div>

          <div className="mt-4 space-y-3">
            <label className="flex items-center justify-between rounded-xl bg-[#F8F7FF] p-3.5 text-sm">
              <span className="font-medium text-[#172033]">
                Daily Study Streak Reminders
              </span>
              <input
                type="checkbox"
                checked={reminders}
                onChange={(e) => setReminders(e.target.checked)}
                className="h-4 w-4 accent-[#4338CA]"
              />
            </label>

            <label className="flex items-center justify-between rounded-xl bg-[#F8F7FF] p-3.5 text-sm">
              <span className="font-medium text-[#172033]">
                Show Telugu Explanations Alongside English
              </span>
              <input
                type="checkbox"
                checked={bilingualHints}
                onChange={(e) => setBilingualHints(e.target.checked)}
                className="h-4 w-4 accent-[#4338CA]"
              />
            </label>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <button
            type="submit"
            className="rounded-xl bg-[#4338CA] px-6 py-2.5 text-sm font-semibold text-white shadow-xs transition-colors hover:bg-[#3730A3]"
          >
            Save Preferences
          </button>

          {savedToast && (
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#16A34A]">
              <CheckCircle2 className="h-4 w-4" />
              Preferences saved!
            </span>
          )}
        </div>
      </form>
    </div>
  );
}
