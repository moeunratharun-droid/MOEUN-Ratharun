import React from "react";

export function HistoryClockIcon({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.85}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
      <path d="M3 3v5h5" />
      <path d="M12 7v5l3.2 2" />
    </svg>
  );
}

export function ArrowLeftIcon({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.9}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      <path d="M19 12H5" />
      <path d="M11 6l-6 6 6 6" />
    </svg>
  );
}

export function ArrowRightIcon({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.9}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      <path d="M5 12h14" />
      <path d="M13 6l6 6-6 6" />
    </svg>
  );
}

export function ReturnEnterIcon({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.9}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      <path d="M19 6v5a2 2 0 0 1-2 2H6" />
      <path d="M10 9l-4 4 4 4" />
    </svg>
  );
}

export function BackspaceKeyIcon({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.85}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      <path d="M9 5h10a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-6-7 6-7z" />
      <path d="M12 9.5l5 5" />
      <path d="M17 9.5l-5 5" />
    </svg>
  );
}

/** Custom key glyph renderers matching the dotted-box placeholders in the reference */
export function KeySymbolGlyph({
  keyDef,
  useKhmerDigits,
}: {
  keyDef: {
    label: string;
    khmerLabel?: string;
    symbolKind?: "fraction" | "sqrt" | "square" | "parenBox" | "plain";
  };
  useKhmerDigits: boolean;
}) {
  if (keyDef.symbolKind === "parenBox") {
    return (
      <span className="inline-flex items-center gap-0.5 text-[21px] font-normal leading-none">
        <span>(</span>
        <span className="inline-block h-4 w-3.5 rounded-[2px] border border-dashed border-current opacity-65" />
        <span>)</span>
      </span>
    );
  }

  if (keyDef.symbolKind === "fraction") {
    return (
      <span className="inline-flex flex-col items-center justify-center gap-[3px]" aria-hidden="true">
        <span className="h-3 w-3.5 rounded-[2px] border border-dashed border-current opacity-65" />
        <span className="h-[1.5px] w-5 bg-current" />
        <span className="h-3 w-3.5 rounded-[2px] border border-dashed border-current opacity-65" />
      </span>
    );
  }

  if (keyDef.symbolKind === "sqrt") {
    return (
      <span className="inline-flex items-center" aria-hidden="true">
        <svg viewBox="0 0 34 24" className="h-6 w-8" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path d="M2 14h4l4 8 6-18h16" strokeLinecap="round" strokeLinejoin="round" />
          <rect
            x="17"
            y="8"
            width="12"
            height="12"
            rx="1.5"
            strokeDasharray="2 2"
            strokeWidth={1.3}
            opacity={0.65}
          />
        </svg>
      </span>
    );
  }

  if (keyDef.symbolKind === "square") {
    return (
      <span className="inline-flex items-start leading-none" aria-hidden="true">
        <span className="mt-1 inline-block h-4 w-4 rounded-[2px] border border-dashed border-current opacity-65" />
        <span className="ml-0.5 text-xs font-medium">2</span>
      </span>
    );
  }

  const text = useKhmerDigits && keyDef.khmerLabel ? keyDef.khmerLabel : keyDef.label;
  return (
    <span className={useKhmerDigits && keyDef.khmerLabel ? "font-khmer text-[20px]" : "text-[21px]"}>
      {text}
    </span>
  );
}