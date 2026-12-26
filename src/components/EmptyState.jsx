import React from 'react';
import { BookOpen } from 'lucide-react';

export default function EmptyState({
  title = 'No lessons found',
  description = 'Try clearing your search or choosing a different subject filter.',
  actionLabel,
  onAction,
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#8B5CF6]/40 bg-white px-6 py-12 text-center">
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#EDE9FE] text-[#4338CA]">
        <BookOpen className="h-7 w-7" />
      </div>
      <h3 className="mt-4 text-base font-bold text-[#172033]">{title}</h3>
      <p className="mt-1.5 max-w-sm text-sm text-slate-500">{description}</p>
      {actionLabel && onAction && (
        <button
          type="button"
          onClick={onAction}
          className="mt-5 rounded-xl bg-[#4338CA] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#3730A3]"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}
