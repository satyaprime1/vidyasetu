import React, { useState, useMemo } from 'react';
import { Search, HardDriveDownload, Trash2, BookOpen } from 'lucide-react';
import { LESSONS, UI_TEXT } from '../data/mockData';
import LessonCard from '../components/LessonCard';
import EmptyState from '../components/EmptyState';
import SubjectPieCard from '../components/progress/SubjectPieCard';
import { estimateLessonSizeKb } from '../offline/lessonVault';

const TABS = [
  { id: 'in_progress', label: 'In Progress' },
  { id: 'completed', label: 'Completed' },
  { id: 'saved', label: 'Saved' },
  { id: 'offline', label: 'Offline Vault' },
];

const VAULT_SUBJECTS = ['All', 'Mathematics', 'Science', 'English', 'Social Studies', 'Telugu'];
const VAULT_LANGUAGES = [
  { id: 'All', label: 'All Languages' },
  { id: 'en', label: 'English' },
  { id: 'te', label: 'తెలుగు' },
  { id: 'bilingual', label: 'Bilingual' },
];

export default function MyLearningPage({
  lessons = LESSONS,
  language,
  onOpenLesson,
  onNavigate,
  downloadedLessons = [],
  downloadedIds,
  downloadingIds,
  onDownloadLesson,
  onRemoveDownload,
}) {
  const [activeTab, setActiveTab] = useState('in_progress');
  const [query, setQuery] = useState('');
  const [vaultSubject, setVaultSubject] = useState('All');
  const [vaultLang, setVaultLang] = useState('All');
  const t = UI_TEXT[language];

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return lessons.filter((lesson) => {
      const matchesTab =
        activeTab === 'saved' ? lesson.saved : lesson.status === activeTab;
      const matchesQuery =
        !q ||
        lesson.title.toLowerCase().includes(q) ||
        lesson.titleTe.toLowerCase().includes(q) ||
        lesson.subject.toLowerCase().includes(q);
      return matchesTab && matchesQuery;
    });
  }, [lessons, activeTab, query]);

  const filteredVault = useMemo(() => {
    const q = query.trim().toLowerCase();
    return downloadedLessons.filter((lesson) => {
      const matchSub = vaultSubject === 'All' || lesson.subject === vaultSubject;
      const lessonLang = lesson.language || 'bilingual';
      const matchLang = vaultLang === 'All' || lessonLang === vaultLang;
      const matchQ =
        !q ||
        (lesson.title || '').toLowerCase().includes(q) ||
        (lesson.titleTe || '').toLowerCase().includes(q) ||
        (lesson.subject || '').toLowerCase().includes(q);
      return matchSub && matchLang && matchQ;
    });
  }, [downloadedLessons, vaultSubject, vaultLang, query]);

  const totalVaultKb = useMemo(
    () => downloadedLessons.reduce((sum, l) => sum + estimateLessonSizeKb(l), 0),
    [downloadedLessons]
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172033]">
            {language === 'te' ? 'నా అభ్యాసం' : 'My Learning'}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Track your active, completed, and saved Class 8 lessons across all subjects.
          </p>
        </div>

        {/* Search input */}
        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t.searchPlaceholder}
            className="w-full rounded-xl border border-[#EDE9FE] bg-white py-2.5 pr-4 pl-10 text-sm text-[#172033] placeholder:text-slate-400 focus:border-[#4338CA] focus:outline-none"
          />
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-[#EDE9FE] pb-3">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`rounded-xl px-4 py-2 text-xs font-semibold transition-all sm:text-sm ${
              activeTab === tab.id
                ? 'bg-[#4338CA] text-white shadow-xs'
                : 'bg-white text-slate-600 hover:bg-[#EDE9FE] hover:text-[#4338CA]'
            }`}
          >
            {tab.label}
            {tab.id === 'offline' && (
              <span className="ml-1.5 rounded-full bg-[#EDE9FE] px-2 py-0.5 text-[11px] font-bold text-[#4338CA]">
                {downloadedLessons.length}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Lessons + Combined Subject Pie Chart */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-8 xl:col-span-9">
          {activeTab === 'offline' ? (
            <div className="space-y-4">
              {/* Vault Storage Summary & Filters */}
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#EDE9FE] bg-white p-4 shadow-xs">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-[#16A34A]">
                    <HardDriveDownload className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-xs font-bold text-[#172033]">
                      Offline Lesson Vault ({downloadedLessons.length} saved)
                    </p>
                    <p className="text-[11px] text-slate-500">
                      ~{totalVaultKb} KB stored locally in IndexedDB • Progress & quizzes preserved on removal
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <select
                    aria-label="Filter vault by subject"
                    value={vaultSubject}
                    onChange={(e) => setVaultSubject(e.target.value)}
                    className="rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3 py-1.5 text-xs font-semibold text-[#172033] focus:border-[#4338CA] focus:outline-none"
                  >
                    {VAULT_SUBJECTS.map((s) => (
                      <option key={s} value={s}>
                        {s === 'All' ? 'All Subjects' : s}
                      </option>
                    ))}
                  </select>
                  <select
                    aria-label="Filter vault by language"
                    value={vaultLang}
                    onChange={(e) => setVaultLang(e.target.value)}
                    className="rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3 py-1.5 text-xs font-semibold text-[#172033] focus:border-[#4338CA] focus:outline-none"
                  >
                    {VAULT_LANGUAGES.map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {filteredVault.length === 0 ? (
                <EmptyState
                  title={
                    downloadedLessons.length === 0
                      ? 'No downloaded lessons yet'
                      : 'No downloaded lessons match your filters'
                  }
                  description={
                    downloadedLessons.length === 0
                      ? 'Download lessons from Explore Lessons to study anytime without an internet connection.'
                      : 'Try clearing your search or subject/language filters.'
                  }
                  actionLabel="Explore Lessons"
                  onAction={() => onNavigate('explore')}
                />
              ) : (
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  {filteredVault.map((dl) => (
                    <div
                      key={dl.id}
                      className="flex flex-col justify-between rounded-2xl border border-[#EDE9FE] bg-white p-5 shadow-xs"
                    >
                      <div>
                        <div className="flex items-start justify-between gap-2">
                          <span className="rounded-full bg-[#EDE9FE] px-2.5 py-0.5 text-[11px] font-semibold text-[#4338CA]">
                            {language === 'te' ? dl.subjectTe || dl.subject : dl.subject}
                          </span>
                          <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-bold text-[#16A34A]">
                            {estimateLessonSizeKb(dl)} KB • Offline
                          </span>
                        </div>
                        <h3 className="mt-3 text-base font-bold text-[#172033]">
                          {language === 'te' ? dl.titleTe || dl.title : dl.title}
                        </h3>
                        <p className="mt-1 text-xs text-slate-500">
                          {dl.grade || 'Class 8'} • {dl.language || 'bilingual'}
                          {dl.downloaded_at
                            ? ` • Saved ${new Date(dl.downloaded_at).toLocaleDateString()}`
                            : ''}
                        </p>
                      </div>

                      <div className="mt-4 flex items-center gap-2 border-t border-slate-100 pt-3">
                        <button
                          type="button"
                          onClick={() => onOpenLesson(dl)}
                          className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-[#4338CA] px-3 py-2 text-xs font-semibold text-white hover:bg-[#3730A3]"
                        >
                          <BookOpen className="h-3.5 w-3.5" />
                          <span>Open Offline</span>
                        </button>
                        {onRemoveDownload && (
                          <button
                            type="button"
                            onClick={() => onRemoveDownload(dl.id)}
                            aria-label={`Remove ${dl.title} from offline vault`}
                            className="inline-flex items-center gap-1 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-semibold text-red-600 hover:bg-red-100"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                            <span>Remove</span>
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : filtered.length === 0 ? (
            <EmptyState
              title="No matching lessons"
              description="You don't have any lessons matching this filter yet."
              actionLabel="Explore All Lessons"
              onAction={() => onNavigate('explore')}
            />
          ) : (
            <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
              {filtered.map((lesson) => (
                <LessonCard
                  key={lesson.id}
                  lesson={lesson}
                  language={language}
                  onOpenLesson={onOpenLesson}
                  isDownloaded={Boolean(downloadedIds?.has?.(String(lesson.id)))}
                  isDownloading={Boolean(downloadingIds?.has?.(String(lesson.id)))}
                  onDownloadLesson={onDownloadLesson}
                />
              ))}
            </div>
          )}
        </div>

        <aside className="lg:col-span-4 xl:col-span-3">
          <SubjectPieCard lessons={lessons} language={language} />
        </aside>
      </div>
    </div>
  );
}
