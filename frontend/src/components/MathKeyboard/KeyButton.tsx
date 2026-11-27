"use client";

import React, { memo, useCallback, useEffect, useRef, useState } from "react";
import { KeySymbolGlyph } from "./icons";
import { KeyVariant, MathKeyDef } from "./types";

interface KeyButtonProps {
  keyDef: MathKeyDef;
  useKhmerDigits: boolean;
  onInsert: (latex: string) => void;
  onPointerDownTrace?: () => void;
}

const LONG_PRESS_MS = 320;

export const KeyButton = memo(function KeyButton({
  keyDef,
  useKhmerDigits,
  onInsert,
  onPointerDownTrace,
}: KeyButtonProps) {
  const [popoverOpen, setPopoverOpen] = useState(false);
  const [activeVariantIdx, setActiveVariantIdx] = useState(0);
  const holdTimerRef = useRef<number | null>(null);
  const longPressedRef = useRef(false);
  const buttonRef = useRef<HTMLButtonElement | null>(null);

  const hasVariants = Boolean(keyDef.variants && keyDef.variants.length > 0);

  const clearHoldTimer = useCallback(() => {
    if (holdTimerRef.current !== null) {
      window.clearTimeout(holdTimerRef.current);
      holdTimerRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => clearHoldTimer();
  }, [clearHoldTimer]);

  const handlePointerDown = useCallback(
    (e: React.PointerEvent<HTMLButtonElement>) => {
      // Critical for mobile: keep focus inside <math-field> and prevent 300ms click delay
      e.preventDefault();
      e.stopPropagation();
      onPointerDownTrace?.();

      longPressedRef.current = false;

      if (hasVariants && keyDef.variants) {
        clearHoldTimer();
        holdTimerRef.current = window.setTimeout(() => {
          longPressedRef.current = true;
          setActiveVariantIdx(0);
          setPopoverOpen(true);
        }, LONG_PRESS_MS);
      } else {
        onInsert(keyDef.insertLatex);
      }
    },
    [clearHoldTimer, hasVariants, keyDef.insertLatex, keyDef.variants, onInsert, onPointerDownTrace]
  );

  const handlePointerMove = useCallback(
    (e: React.PointerEvent<HTMLButtonElement>) => {
      if (!popoverOpen || !keyDef.variants || !buttonRef.current) return;
      const rect = buttonRef.current.getBoundingClientRect();
      const relX = e.clientX - rect.left;
      const itemWidth = Math.max(40, rect.width);
      const idx = Math.min(
        keyDef.variants.length - 1,
        Math.max(0, Math.floor(relX / itemWidth))
      );
      setActiveVariantIdx(idx);
    },
    [keyDef.variants, popoverOpen]
  );

  const handlePointerUpOrCancel = useCallback(
    (e: React.PointerEvent<HTMLButtonElement>) => {
      e.preventDefault();
      clearHoldTimer();

      if (popoverOpen && keyDef.variants) {
        const chosen = keyDef.variants[activeVariantIdx] ?? keyDef.variants[0];
        setPopoverOpen(false);
        longPressedRef.current = false;
        if (chosen) {
          onInsert(chosen.insertLatex);
        }
        return;
      }

      if (hasVariants && !longPressedRef.current) {
        onInsert(keyDef.insertLatex);
      }
      longPressedRef.current = false;
    },
    [activeVariantIdx, clearHoldTimer, hasVariants, keyDef.insertLatex, keyDef.variants, onInsert, popoverOpen]
  );

  const handleVariantTap = useCallback(
    (e: React.PointerEvent<HTMLButtonElement>, variant: KeyVariant) => {
      e.preventDefault();
      e.stopPropagation();
      setPopoverOpen(false);
      longPressedRef.current = false;
      onInsert(variant.insertLatex);
    },
    [onInsert]
  );

  const toneClass =
    keyDef.tone === "numpad"
      ? "bg-[#EFEFF1] text-slate-900 active:bg-slate-300 dark:bg-slate-800 dark:text-slate-100 dark:active:bg-slate-700"
      : "bg-white text-slate-900 active:bg-slate-200 dark:bg-slate-900 dark:text-slate-100 dark:active:bg-slate-800";

  return (
    <div className="relative select-none">
      {/* Long-press Variant Popover */}
      {popoverOpen && keyDef.variants && (
        <div
          role="listbox"
          aria-label={keyDef.ariaLabel ?? keyDef.label}
          className="absolute bottom-full left-1/2 z-50 mb-1.5 flex -translate-x-1/2 items-center gap-1 rounded-xl border border-slate-200 bg-white p-1 shadow-lg dark:border-slate-700 dark:bg-slate-800"
        >
          {keyDef.variants.map((variant, idx) => (
            <button
              key={`${keyDef.id}-var-${idx}`}
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onPointerDown={(e) => handleVariantTap(e, variant)}
              className={`min-h-[44px] min-w-[44px] touch-manipulation rounded-lg px-2.5 text-base font-medium transition-colors ${
                idx === activeVariantIdx
                  ? "bg-slate-900 text-white dark:bg-white dark:text-slate-900"
                  : "text-slate-800 hover:bg-slate-100 dark:text-slate-100 dark:hover:bg-slate-700"
              }`}
            >
              {variant.label}
            </button>
          ))}
        </div>
      )}

      <button
        ref={buttonRef}
        type="button"
        aria-label={keyDef.ariaLabel ?? keyDef.label}
        onMouseDown={(e) => e.preventDefault()}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUpOrCancel}
        onPointerCancel={() => {
          clearHoldTimer();
          setPopoverOpen(false);
          longPressedRef.current = false;
        }}
        className={`relative flex min-h-[52px] w-full touch-manipulation select-none items-center justify-center border-b border-r border-slate-200/90 font-normal transition-colors duration-75 dark:border-slate-700/90 ${toneClass}`}
      >
        <KeySymbolGlyph keyDef={keyDef} useKhmerDigits={useKhmerDigits} />

        {/* Small red dot indicating long-press variants */}
        {hasVariants && (
          <span
            aria-hidden="true"
            className="pointer-events-none absolute bottom-1.5 right-1.5 h-[4.5px] w-[4.5px] rounded-full bg-red-500"
          />
        )}
      </button>
    </div>
  );
});