import React from 'react';

const LATEX_SYMBOLS = [
  [/\\left\b|\\right\b/g, ''],
  [/\\text\{([^}]*)\}/g, '$1'],
  [/\\mathrm\{([^}]*)\}/g, '$1'],
  [/\\mathbf\{([^}]*)\}/g, '$1'],
  [/\\operatorname\{([^}]*)\}/g, '$1'],
  [/\\rightarrow|\\to\b/g, '→'],
  [/\\leftarrow/g, '←'],
  [/\\Rightarrow/g, '⇒'],
  [/\\Leftrightarrow/g, '⇔'],
  [/\\times/g, '×'],
  [/\\div/g, '÷'],
  [/\\cdot/g, '·'],
  [/\\pm/g, '±'],
  [/\\mp/g, '∓'],
  [/\\approx/g, '≈'],
  [/\\neq|\\ne\b/g, '≠'],
  [/\\leq|\\le\b/g, '≤'],
  [/\\geq|\\ge\b/g, '≥'],
  [/\\infty/g, '∞'],
  [/\\degree|\^\\circ|\\circ/g, '°'],
  [/\\angle/g, '∠'],
  [/\\triangle/g, '△'],
  [/\\perp/g, '⊥'],
  [/\\parallel/g, '∥'],
  [/\\equiv/g, '≡'],
  [/\\sim/g, '∼'],
  [/\\therefore/g, '∴'],
  [/\\because/g, '∵'],
  [/\\pi\b/g, 'π'],
  [/\\theta\b/g, 'θ'],
  [/\\alpha\b/g, 'α'],
  [/\\beta\b/g, 'β'],
  [/\\gamma\b/g, 'γ'],
  [/\\sigma\b/g, 'σ'],
  [/\\mu\b/g, 'μ'],
  [/\\lambda\b/g, 'λ'],
  [/\\Delta\b/g, 'Δ'],
  [/\\Sigma\b/g, '∑'],
  [/\\quad|\\qquad|\\,|\\;|\\!/g, ' '],
  [/\\\{/g, '{'],
  [/\\\}/g, '}'],
  [/\\([%$&])/g, '$1'],
];

/**
 * Pure text normalization for LaTeX commands & plain multiplication `2^2 x 5 x 7`.
 * Preserves algebraic variables like `2x + 5` or `ax^2`.
 */
export function normalizeMathSymbols(raw) {
  let out = String(raw || '');
  for (const [pattern, replacement] of LATEX_SYMBOLS) {
    out = out.replace(pattern, replacement);
  }
  // Convert standalone multiplication ` x ` between numbers, powers, or closing/opening parens
  // Run twice to handle chained expressions like `2^2 x 5 x 7`.
  const multPattern = /((?:\d+|\^[0-9a-zA-Z+-]+|\)|²|³|⁴))\s+x\s+(?=\d+|\(|√|sqrt)/g;
  out = out.replace(multPattern, '$1 × ');
  out = out.replace(multPattern, '$1 × ');
  // Normalize `!=`, `<=`, `>=` in math contexts
  out = out.replace(/\s!=\s/g, ' ≠ ');
  out = out.replace(/\s<=\s/g, ' ≤ ');
  out = out.replace(/\s>=\s/g, ' ≥ ');
  return out;
}

function renderRadical(inner, key) {
  return (
    <span key={key} className="inline-flex items-baseline whitespace-nowrap font-medium">
      <span className="text-[1.08em] leading-none select-none" aria-hidden="true">
        √
      </span>
      <span className="border-t border-current px-[2px] leading-[1.15]">
        {renderMathExpr(inner, `${key}-r`)}
      </span>
      <span className="sr-only">square root of {inner}</span>
    </span>
  );
}

function renderFraction(num, den, key) {
  return (
    <span
      key={key}
      className="mx-0.5 inline-flex flex-col items-center align-middle leading-none text-[0.86em]"
    >
      <span className="border-b border-current px-1 pb-[1px]">
        {renderMathExpr(num.trim(), `${key}-n`)}
      </span>
      <span className="px-1 pt-[1px]">{renderMathExpr(den.trim(), `${key}-d`)}</span>
    </span>
  );
}

/**
 * Finds the matching closing brace `}` for the `{` at `openIdx`.
 */
function findMatchingBrace(str, openIdx) {
  let depth = 0;
  for (let i = openIdx; i < str.length; i += 1) {
    if (str[i] === '{') depth += 1;
    else if (str[i] === '}') {
      depth -= 1;
      if (depth === 0) return i;
    }
  }
  return -1;
}

/**
 * Finds the matching closing paren `)` for the `(` at `openIdx`.
 */
function findMatchingParen(str, openIdx) {
  let depth = 0;
  for (let i = openIdx; i < str.length; i += 1) {
    if (str[i] === '(') depth += 1;
    else if (str[i] === ')') {
      depth -= 1;
      if (depth === 0) return i;
    }
  }
  return -1;
}

/**
 * Recursively renders inline mathematical expressions into clean React nodes:
 * - `\frac{a}{b}` stacked fractions
 * - `\sqrt{x}`, `sqrt(x)`, `√(x)`, `√2` overbar radicals
 * - `x^2`, `x^{2n}`, `2^2` superscripts
 * - `f_1`, `x_{12}` subscripts (preserving snake_case identifiers)
 */
export function renderMathExpr(input, keyPrefix = 'm') {
  const str = normalizeMathSymbols(input);
  const nodes = [];
  let i = 0;
  let buf = '';
  let tokIdx = 0;

  const flushBuf = () => {
    if (buf) {
      nodes.push(<React.Fragment key={`${keyPrefix}-t-${tokIdx++}`}>{buf}</React.Fragment>);
      buf = '';
    }
  };

  while (i < str.length) {
    // 1. \frac{num}{den}
    if (str.startsWith('\\frac{', i)) {
      const numStart = i + 5;
      const numEnd = findMatchingBrace(str, numStart);
      if (numEnd !== -1 && str[numEnd + 1] === '{') {
        const denStart = numEnd + 1;
        const denEnd = findMatchingBrace(str, denStart);
        if (denEnd !== -1) {
          flushBuf();
          nodes.push(
            renderFraction(
              str.slice(numStart + 1, numEnd),
              str.slice(denStart + 1, denEnd),
              `${keyPrefix}-f-${tokIdx++}`
            )
          );
          i = denEnd + 1;
          continue;
        }
      }
    }

    // 2. \sqrt{...}
    if (str.startsWith('\\sqrt{', i)) {
      const open = i + 5;
      const close = findMatchingBrace(str, open);
      if (close !== -1) {
        flushBuf();
        nodes.push(renderRadical(str.slice(open + 1, close), `${keyPrefix}-sq-${tokIdx++}`));
        i = close + 1;
        continue;
      }
    }

    // 3. sqrt(...) or √(...)
    const sqrtParenMatch = str.slice(i).match(/^(?:sqrt|√)\s*\(/i);
    if (sqrtParenMatch) {
      const prevChar = i > 0 ? str[i - 1] : '';
      const isStandaloneWord =
        sqrtParenMatch[0].startsWith('√') || !/[a-zA-Z]/.test(prevChar);
      if (isStandaloneWord) {
        const open = i + sqrtParenMatch[0].length - 1;
        const close = findMatchingParen(str, open);
        if (close !== -1) {
          flushBuf();
          nodes.push(renderRadical(str.slice(open + 1, close), `${keyPrefix}-sqp-${tokIdx++}`));
          i = close + 1;
          continue;
        }
      }
    }

    // 4. Bare √2, √3, √144, √x
    if (str[i] === '√') {
      const bareMatch = str.slice(i + 1).match(/^(\d+(?:\.\d+)?|[a-zA-Z])/);
      if (bareMatch) {
        flushBuf();
        nodes.push(renderRadical(bareMatch[1], `${keyPrefix}-sqb-${tokIdx++}`));
        i += 1 + bareMatch[0].length;
        continue;
      }
    }

    // 5. Superscripts: ^{...} or ^[0-9a-zA-Z+-]+ (only after a math base)
    if (str[i] === '^') {
      const prevChar = i > 0 ? str[i - 1] : '';
      if (/[0-9a-zA-Z)\]√]/.test(prevChar) || str[i - 1] === ' ') {
        if (str[i + 1] === '{') {
          const close = findMatchingBrace(str, i + 1);
          if (close !== -1) {
            flushBuf();
            nodes.push(
              <sup
                key={`${keyPrefix}-sup-${tokIdx++}`}
                className="ml-[0.5px] align-super text-[0.72em] font-semibold leading-none"
              >
                {renderMathExpr(str.slice(i + 2, close), `${keyPrefix}-sb-${tokIdx}`)}
              </sup>
            );
            i = close + 1;
            continue;
          }
        } else {
          const expMatch = str.slice(i + 1).match(/^([+-]?\d+|[a-zA-Z])/);
          if (expMatch) {
            flushBuf();
            nodes.push(
              <sup
                key={`${keyPrefix}-sup-${tokIdx++}`}
                className="ml-[0.5px] align-super text-[0.72em] font-semibold leading-none"
              >
                {expMatch[1]}
              </sup>
            );
            i += 1 + expMatch[1].length;
            continue;
          }
        }
      }
    }

    // 6. Subscripts: single-letter base + _{...} or _digit (skips snake_case words like lesson_id)
    if (str[i] === '_' && i > 0) {
      const prevChar = str[i - 1];
      const beforePrev = i > 1 ? str[i - 2] : '';
      const isSingleVar = /[a-zA-Z]/.test(prevChar) && !/[a-zA-Z]/.test(beforePrev);
      if (isSingleVar) {
        if (str[i + 1] === '{') {
          const close = findMatchingBrace(str, i + 1);
          if (close !== -1) {
            flushBuf();
            nodes.push(
              <sub
                key={`${keyPrefix}-sub-${tokIdx++}`}
                className="ml-[0.5px] align-sub text-[0.72em] leading-none"
              >
                {str.slice(i + 2, close)}
              </sub>
            );
            i = close + 1;
            continue;
          }
        } else {
          const subMatch = str.slice(i + 1).match(/^(\d+)(?![a-zA-Z_])/);
          if (subMatch) {
            flushBuf();
            nodes.push(
              <sub
                key={`${keyPrefix}-sub-${tokIdx++}`}
                className="ml-[0.5px] align-sub text-[0.72em] leading-none"
              >
                {subMatch[1]}
              </sub>
            );
            i += 1 + subMatch[1].length;
            continue;
          }
        }
      }
    }

    buf += str[i];
    i += 1;
  }

  flushBuf();
  return nodes;
}

/**
 * Renders text that may contain inline math (`$...$`, `$$...$$`, `\(...\)`, `\[...\]`)
 * or plain textbook notation (`sqrt(2)`, `2^2 x 5 x 7`, `ax^3 + bx^2 + cx + d = 0`).
 */
export default function MathText({ text, className = '' }) {
  if (text === null || text === undefined || text === '') return null;
  const raw = String(text);

  const delimRegex = /(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\$[^$\n]+\$|\\\([\s\S]+?\\\))/g;
  const parts = raw.split(delimRegex);

  return (
    <span className={className}>
      {parts.map((part, idx) => {
        if (!part) return null;
        const key = `mt-${idx}`;

        if (
          (part.startsWith('$$') && part.endsWith('$$')) ||
          (part.startsWith('\\[') && part.endsWith('\\]'))
        ) {
          const expr = part.slice(2, -2).trim();
          return (
            <span
              key={key}
              className="mx-0.5 inline-flex items-center font-semibold text-[#4338CA] dark:text-indigo-300"
            >
              {renderMathExpr(expr, key)}
            </span>
          );
        }

        if (
          (part.startsWith('$') && part.endsWith('$')) ||
          (part.startsWith('\\(') && part.endsWith('\\)'))
        ) {
          const expr =
            part.startsWith('$') ? part.slice(1, -1).trim() : part.slice(2, -2).trim();
          return (
            <span
              key={key}
              className="inline-flex items-baseline font-medium text-[#4338CA] dark:text-indigo-300"
            >
              {renderMathExpr(expr, key)}
            </span>
          );
        }

        return <React.Fragment key={key}>{renderMathExpr(part, key)}</React.Fragment>;
      })}
    </span>
  );
}
