import React from 'react';
import { renderMathExpr } from './MathText';

function renderInline(text, keyPrefix = 'in') {
  const tokenRegex = /(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\$[^$\n]+\$|\\\([\s\S]+?\\\)|\*\*[^*]+\*\*|\*[^*\n]+\*|`[^`]+`)/g;
  const tokens = text.split(tokenRegex);
  return tokens.map((tok, idx) => {
    if (!tok) return null;
    const key = `${keyPrefix}-${idx}`;
    if (
      (tok.startsWith('$$') && tok.endsWith('$$')) ||
      (tok.startsWith('\\[') && tok.endsWith('\\]'))
    ) {
      return (
        <span key={key} className="font-semibold text-indigo-700 dark:text-indigo-300">
          {renderMathExpr(tok.slice(2, -2), key)}
        </span>
      );
    }
    if (
      (tok.startsWith('$') && tok.endsWith('$')) ||
      (tok.startsWith('\\(') && tok.endsWith('\\)'))
    ) {
      const inner = tok.startsWith('$') ? tok.slice(1, -1) : tok.slice(2, -2);
      return (
        <span key={key} className="font-medium text-indigo-700 dark:text-indigo-300">
          {renderMathExpr(inner, key)}
        </span>
      );
    }
    if (tok.startsWith('**') && tok.endsWith('**')) {
      return (
        <strong key={key} className="font-bold">
          {renderInline(tok.slice(2, -2), key)}
        </strong>
      );
    }
    if (tok.startsWith('*') && tok.endsWith('*') && tok.length > 2) {
      return (
        <em key={key} className="italic">
          {renderInline(tok.slice(1, -1), key)}
        </em>
      );
    }
    if (tok.startsWith('`') && tok.endsWith('`')) {
      return (
        <code
          key={key}
          className="rounded bg-black/10 px-1 py-0.5 font-mono text-[0.85em]"
        >
          {tok.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={key}>{renderMathExpr(tok, key)}</React.Fragment>;
  });
}

export default function FormattedMessage({ text }) {
  if (!text) return null;

  const lines = String(text).replace(/\r\n/g, '\n').split('\n');
  const blocks = [];
  let listItems = [];
  let listType = null;

  const flushList = () => {
    if (listItems.length === 0) return;
    if (listType === 'ol') {
      blocks.push(
        <ol
          key={`ol-${blocks.length}`}
          className="my-1.5 list-decimal space-y-1.5 pl-5"
        >
          {listItems.map((item, i) => (
            <li key={i} className="leading-relaxed">
              {renderInline(item, `ol-${blocks.length}-${i}`)}
            </li>
          ))}
        </ol>
      );
    } else {
      blocks.push(
        <ul
          key={`ul-${blocks.length}`}
          className="my-1.5 list-disc space-y-1.5 pl-5"
        >
          {listItems.map((item, i) => (
            <li key={i} className="leading-relaxed">
              {renderInline(item, `ul-${blocks.length}-${i}`)}
            </li>
          ))}
        </ul>
      );
    }
    listItems = [];
    listType = null;
  };

  lines.forEach((rawLine, idx) => {
    const line = rawLine.trim();
    if (!line) {
      flushList();
      return;
    }

    if (/^---+$/.test(line)) {
      flushList();
      blocks.push(
        <hr key={`hr-${idx}`} className="my-2 border-t border-current/15" />
      );
      return;
    }

    const headingMatch = line.match(/^(#{1,4})\s+(.+)$/);
    if (headingMatch) {
      flushList();
      blocks.push(
        <h4
          key={`h-${idx}`}
          className="mt-2.5 mb-1 text-[0.95em] font-bold tracking-tight first:mt-0"
        >
          {renderInline(headingMatch[2], `h-${idx}`)}
        </h4>
      );
      return;
    }

    const olMatch = line.match(/^\d+\.\s+(.+)$/);
    if (olMatch) {
      if (listType && listType !== 'ol') flushList();
      listType = 'ol';
      listItems.push(olMatch[1]);
      return;
    }

    const ulMatch = line.match(/^[-*•]\s+(.+)$/);
    if (ulMatch) {
      if (listType && listType !== 'ul') flushList();
      listType = 'ul';
      listItems.push(ulMatch[1]);
      return;
    }

    flushList();
    blocks.push(
      <p key={`p-${idx}`} className="my-1 leading-relaxed first:mt-0 last:mb-0">
        {renderInline(line, `p-${idx}`)}
      </p>
    );
  });

  flushList();

  return <div className="space-y-1 text-sm">{blocks}</div>;
}
