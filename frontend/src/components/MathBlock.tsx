"use client";

import katex from "katex";
import { useMemo } from "react";

interface MathBlockProps {
  latex: string;
  displayMode?: boolean;
  className?: string;
}

export function MathBlock({
  latex,
  displayMode = true,
  className = "",
}: MathBlockProps) {
  const html = useMemo(() => {
    try {
      return katex.renderToString(latex, {
        displayMode,
        throwOnError: false,
        strict: false,
      });
    } catch {
      return "";
    }
  }, [latex, displayMode]);

  if (!html) {
    return <code className="text-sm text-ink-muted">{latex}</code>;
  }

  if (!displayMode) {
    return (
      <span
        className={`inline-block align-middle ${className}`}
        dangerouslySetInnerHTML={{ __html: html }}
      />
    );
  }

  return (
    <div
      className={`katex-scroll ${className}`}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}