"use client";

import React from "react";
import katex from "katex";
import { RichSegment } from "@/lib/types";

interface RichTextProps {
  segments?: RichSegment[] | null;
  fallbackText?: string | null;
  className?: string;
}

const DOUBLE_SLASH_CMD_RE = /\\\\(?=[a-zA-Z])/g;
const FALLBACK_MATH_SPLIT_RE =
  /(\\[a-zA-Z]+(?:_\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}|\^\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}|\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})*)/g;

function sanitizeMathSegment(raw: string): string {
  let s = raw.trim();
  if ((s.startsWith("$") && s.endsWith("$")) || (s.startsWith("\\(") && s.endsWith("\\)"))) {
    s = s.replace(/^\$\$?|\$\$?$/g, "").replace(/^\\\(|\\\)$/g, "").trim();
  }
  if (DOUBLE_SLASH_CMD_RE.test(s)) {
    const fixed = s.replace(DOUBLE_SLASH_CMD_RE, "\\");
    if (process.env.NODE_ENV !== "production") {
      console.warn("[RichText] Fixed doubled backslash in math segment:", { raw, fixed });
    }
    s = fixed;
  }
  return s;
}

function renderKatexWithDevWarning(latex: string, displayMode = false): string {
  const cleanLatex = sanitizeMathSegment(latex);
  const html = katex.renderToString(cleanLatex, {
    displayMode,
    throwOnError: false,
  });

  if (process.env.NODE_ENV !== "production" && html.includes("katex-error")) {
    const titleMatch = html.match(/title="([^"]*)"/);
    console.warn("KaTeX parse error:", {
      latex: cleanLatex,
      error: titleMatch ? titleMatch[1] : "Unknown KaTeX parse error",
    });
  }
  return html;
}

function fallbackSegmentize(text: string): RichSegment[] {
  return text
    .split(FALLBACK_MATH_SPLIT_RE)
    .filter(Boolean)
    .map((part) => ({
      type: part.startsWith("\\") ? "math" : "text",
      value: part,
    }));
}

export function RichText({
  segments,
  fallbackText,
  className = "",
}: RichTextProps) {
  const resolved: RichSegment[] =
    segments && segments.length > 0
      ? segments
      : fallbackText
      ? fallbackSegmentize(fallbackText)
      : [];

  if (resolved.length === 0) return null;

  return (
    <span className={className}>
      {resolved.map((seg, idx) => {
        if (seg.type === "math") {
          const html = renderKatexWithDevWarning(seg.value, false);
          return (
            <span
              key={idx}
              data-rich-segment="math"
              className="mx-0.5 inline-block align-baseline text-ink"
              dangerouslySetInnerHTML={{ __html: html }}
            />
          );
        }
        return (
          <span key={idx} data-rich-segment="text" className="font-khmer">
            {seg.value}
          </span>
        );
      })}
    </span>
  );
}