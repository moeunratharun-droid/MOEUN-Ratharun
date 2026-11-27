"use client";

import React, { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";
import kmMessages from "../../../messages/km.json";
import { CATEGORIES, NUMPAD_KEYS, OPERATOR_KEYS } from "./keysets";
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  BackspaceKeyIcon,
  HistoryClockIcon,
  ReturnEnterIcon,
} from "./icons";
import { KeyButton } from "./KeyButton";
import {
  CategoryDef,
  HistoryEntry,
  KeyboardCategoryId,
  TapDebugStats,
} from "./types";

const HISTORY_STORAGE_KEY = "khmer_math_keyboard_history_v1";
const MAX_HISTORY_ITEMS = 25;
const REPEAT_INITIAL_DELAY_MS = 380;
const REPEAT_INTERVAL_MS = 65;

interface MathfieldLike extends HTMLElement {
  value: string;
  insert: (latex: string, options?: { focus?: boolean; selectionMode?: string }) => boolean;
  executeCommand: (command: string | [string, ...unknown[]]) => boolean;
  focus: () => void;
}

interface MathKeyboardSheetProps {
  open: boolean;
  value: string;
  onChange: (latex: string) => void;
  onSubmit?: () => void;
  onClose: () => void;
}

const CategoryPill = memo(function CategoryPill({
  category,
  active,
  onSelect,
}: {
  category: CategoryDef;
  active: boolean;
  onSelect: (id: KeyboardCategoryId) => void;
}) {
  return (
    <button
      type="button"
      aria-pressed={active}
      onMouseDown={(e) => e.preventDefault()}
      onPointerDown={(e) => {
        e.preventDefault();
        e.stopPropagation();
        onSelect(category.id);
      }}
      className={`flex min-h-[44px] flex-1 touch-manipulation select-none flex-col items-center justify-center rounded-full px-2 py-1 text-[12px] font-medium leading-[1.2] transition-colors ${
        active
          ? "bg-black text-white shadow-xs dark:bg-white dark:text-black"
          : "border border-slate-300 bg-white text-slate-800 hover:bg-slate-50 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-200"
      }`}
    >
      <span>{category.line1}</span>
      <span>{category.line2}</span>
    </button>
  );
});

export function MathKeyboardSheet({
  open,
  value,
  onChange,
  onSubmit,
  onClose,
}: MathKeyboardSheetProps) {
  const t = kmMessages.calculator;

  const [activeCategory, setActiveCategory] = useState<KeyboardCategoryId>("basic");
  const [symbolPage, setSymbolPage] = useState<number>(0);
  const [abcMode, setAbcMode] = useState<boolean>(false);
  const [useKhmerDigits, setUseKhmerDigits] = useState<boolean>(false);
  const [historyOpen, setHistoryOpen] = useState<boolean>(false);
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [tapStats, setTapStats] = useState<TapDebugStats>({ pointerDown: 0, inserted: 0 });

  const mfRef = useRef<MathfieldLike | null>(null);
  const repeatTimeoutRef = useRef<number | null>(null);
  const repeatIntervalRef = useRef<number | null>(null);
  const changeDebounceRef = useRef<number | null>(null);
  const historyDebounceRef = useRef<number | null>(null);

  // Load MathLive web component once on client
  useEffect(() => {
    void import("mathlive");
  }, []);

  // Load saved history from localStorage
  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(HISTORY_STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as HistoryEntry[];
        if (Array.isArray(parsed)) setHistory(parsed);
      }
    } catch {
      // Ignore storage read errors
    }
  }, []);

  // Sync external value into mathfield only when it diverges externally
  useEffect(() => {
    const mf = mfRef.current;
    if (mf && mf.value !== value) {
      mf.value = value;
    }
  }, [value, open]);

  // Focus mathfield when sheet opens
  useEffect(() => {
    if (!open) return;
    const id = window.requestAnimationFrame(() => {
      mfRef.current?.focus();
    });
    return () => window.cancelAnimationFrame(id);
  }, [open]);

  const stopRepeatTimer = useCallback(() => {
    if (repeatTimeoutRef.current !== null) {
      window.clearTimeout(repeatTimeoutRef.current);
      repeatTimeoutRef.current = null;
    }
    if (repeatIntervalRef.current !== null) {
      window.clearInterval(repeatIntervalRef.current);
      repeatIntervalRef.current = null;
    }
  }, []);

  useEffect(() => {
    window.addEventListener("blur", stopRepeatTimer);
    window.addEventListener("pointerup", stopRepeatTimer);
    window.addEventListener("pointercancel", stopRepeatTimer);
    return () => {
      stopRepeatTimer();
      window.removeEventListener("blur", stopRepeatTimer);
      window.removeEventListener("pointerup", stopRepeatTimer);
      window.removeEventListener("pointercancel", stopRepeatTimer);
    };
  }, [stopRepeatTimer]);

  const persistHistoryDebounced = useCallback((latexToSave: string) => {
    const trimmed = latexToSave.trim();
    if (!trimmed) return;
    if (historyDebounceRef.current !== null) {
      window.clearTimeout(historyDebounceRef.current);
    }
    historyDebounceRef.current = window.setTimeout(() => {
      setHistory((prev) => {
        const filtered = prev.filter((item) => item.latex !== trimmed);
        const next: HistoryEntry[] = [
          { id: `${Date.now()}`, latex: trimmed, timestamp: Date.now() },
          ...filtered,
        ].slice(0, MAX_HISTORY_ITEMS);
        try {
          window.localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(next));
        } catch {
          // Ignore quota errors
        }
        return next;
      });
    }, 500);
  }, []);

  const notifyChangeDebounced = useCallback(
    (nextLatex: string) => {
      if (changeDebounceRef.current !== null) {
        window.clearTimeout(changeDebounceRef.current);
      }
      changeDebounceRef.current = window.setTimeout(() => {
        onChange(nextLatex);
      }, 180);
    },
    [onChange]
  );

  // Attach MathLive native 'input' listener once
  useEffect(() => {
    const mf = mfRef.current;
    if (!mf) return;
    const handleInput = () => {
      notifyChangeDebounced(mf.value);
    };
    mf.addEventListener("input", handleInput);
    return () => mf.removeEventListener("input", handleInput);
  }, [notifyChangeDebounced, open]);

  const handlePointerDownTrace = useCallback(() => {
    if (process.env.NODE_ENV !== "production") {
      setTapStats((prev) => {
        const next = { ...prev, pointerDown: prev.pointerDown + 1 };
        console.debug("[MathKeyboard] pointerDown:", next.pointerDown, "inserted:", next.inserted);
        return next;
      });
    }
  }, []);

  // Direct imperative insertion via MathLive API (prevents React state race conditions)
  const handleInsertLatex = useCallback(
    (latex: string) => {
      const mf = mfRef.current;
      if (!mf) return;
      mf.focus();
      mf.insert(latex, { focus: true, selectionMode: "placeholder" });
      notifyChangeDebounced(mf.value);

      if (process.env.NODE_ENV !== "production") {
        setTapStats((prev) => {
          const next = { ...prev, inserted: prev.inserted + 1 };
          console.debug("[MathKeyboard] pointerDown:", next.pointerDown, "inserted:", next.inserted);
          return next;
        });
      }
    },
    [notifyChangeDebounced]
  );

  const runRepeatableAction = useCallback(
    (action: "backspace" | "left" | "right") => {
      const mf = mfRef.current;
      if (!mf) return;
      mf.focus();
      if (action === "backspace") {
        mf.executeCommand("deleteBackward");
        notifyChangeDebounced(mf.value);
      } else if (action === "left") {
        mf.executeCommand("moveToPreviousChar");
      } else {
        mf.executeCommand("moveToNextChar");
      }
    },
    [notifyChangeDebounced]
  );

  const startHoldRepeat = useCallback(
    (e: React.PointerEvent<HTMLButtonElement>, action: "backspace" | "left" | "right") => {
      e.preventDefault();
      e.stopPropagation();
      handlePointerDownTrace();
      stopRepeatTimer();
      runRepeatableAction(action);

      repeatTimeoutRef.current = window.setTimeout(() => {
        repeatIntervalRef.current = window.setInterval(() => {
          runRepeatableAction(action);
        }, REPEAT_INTERVAL_MS);
      }, REPEAT_INITIAL_DELAY_MS);
    },
    [handlePointerDownTrace, runRepeatableAction, stopRepeatTimer]
  );

  const handleSelectCategory = useCallback((id: KeyboardCategoryId) => {
    setActiveCategory(id);
    setSymbolPage(0);
  }, []);

  const handleEnterSubmit = useCallback(
    (e: React.PointerEvent<HTMLButtonElement>) => {
      e.preventDefault();
      e.stopPropagation();
      const currentVal = mfRef.current?.value ?? value;
      onChange(currentVal);
      persistHistoryDebounced(currentVal);
      onSubmit?.();
    },
    [onChange, onSubmit, persistHistoryDebounced, value]
  );

  const handleToggleAbc = useCallback(
    (e: React.PointerEvent<HTMLButtonElement>) => {
      e.preventDefault();
      e.stopPropagation();
      setAbcMode((prev) => {
        const next = !prev;
        window.requestAnimationFrame(() => {
          mfRef.current?.focus();
        });
        return next;
      });
    },
    []
  );

  const activeCatObj = useMemo(
    () => CATEGORIES.find((c) => c.id === activeCategory) ?? CATEGORIES[0],
    [activeCategory]
  );

  // 8 symbol slots per page (4 rows x 2 left columns)
  const totalPages = Math.max(1, Math.ceil(activeCatObj.keys.length / 8));
  const pagedSymbolKeys = useMemo(
    () => activeCatObj.keys.slice(symbolPage * 8, symbolPage * 8 + 8),
    [activeCatObj.keys, symbolPage]
  );

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={t.title}
      className="fixed inset-0 z-50 flex flex-col justify-between bg-white text-slate-900 dark:bg-slate-950 dark:text-slate-100"
    >
      {/* 1. Top Sheet Header ("Calculator" title + Khmer numeral toggle + Close button) */}
      <header className="flex items-center justify-between border-b border-slate-100 px-4 py-3 dark:border-slate-800">
        <button
          type="button"
          onMouseDown={(e) => e.preventDefault()}
          onPointerDown={(e) => {
            e.preventDefault();
            setUseKhmerDigits((prev) => !prev);
          }}
          className="min-h-[36px] touch-manipulation rounded-full border border-slate-200 px-2.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 font-khmer"
        >
          {useKhmerDigits ? "123" : "១២៣"}
        </button>

        <h2 className="text-base font-semibold text-slate-900 dark:text-white font-khmer">
          {t.title}
        </h2>

        <button
          type="button"
          onMouseDown={(e) => e.preventDefault()}
          onPointerDown={(e) => {
            e.preventDefault();
            onClose();
          }}
          className="min-h-[44px] touch-manipulation px-2 text-base font-medium text-rose-500 transition hover:text-rose-600 font-khmer"
        >
          {t.close}
        </button>
      </header>

      {/* 2. Dotted-Underline MathLive Input Area */}
      <div className="relative flex-1 overflow-y-auto px-5 pt-6">
        <div className="relative inline-block min-w-[240px] max-w-full border-b-2 border-dotted border-slate-700 pb-1.5 dark:border-slate-300">
          {!value && (
            <span className="pointer-events-none absolute left-0 top-0 text-xl text-slate-400 dark:text-slate-500 font-khmer">
              {t.placeholder}
            </span>
          )}
          {/* @ts-expect-error MathLive custom web component */}
          <math-field
            ref={(el: MathfieldLike | null) => {
              mfRef.current = el;
              if (el) {
                el.setAttribute("virtual-keyboard-policy", "manual");
                el.setAttribute("inputmode", abcMode ? "text" : "none");
              }
            }}
            className="min-h-[36px] w-full bg-transparent text-2xl text-slate-900 outline-none dark:text-white"
          />
        </div>

        {/* Dev-mode tap drop detector */}
        {process.env.NODE_ENV !== "production" && (
          <div className="mt-4 inline-flex items-center gap-2 rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600 dark:bg-slate-900 dark:text-slate-400">
            <span>pointerDown: {tapStats.pointerDown}</span>
            <span>|</span>
            <span>inserted: {tapStats.inserted}</span>
          </div>
        )}

        {/* History Drawer (localStorage) */}
        {historyOpen && (
          <div className="mt-4 rounded-2xl border border-slate-200 bg-slate-50 p-3.5 dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-700 dark:text-slate-300 font-khmer">
                {t.historyTitle}
              </span>
              {history.length > 0 && (
                <button
                  type="button"
                  onPointerDown={(e) => {
                    e.preventDefault();
                    setHistory([]);
                    window.localStorage.removeItem(HISTORY_STORAGE_KEY);
                  }}
                  className="text-xs text-rose-500 hover:underline font-khmer"
                >
                  {t.historyClear}
                </button>
              )}
            </div>
            {history.length === 0 ? (
              <p className="text-xs text-slate-400 font-khmer">{t.historyEmpty}</p>
            ) : (
              <ul className="max-h-40 space-y-1.5 overflow-y-auto">
                {history.map((item) => (
                  <li key={item.id}>
                    <button
                      type="button"
                      onPointerDown={(e) => {
                        e.preventDefault();
                        if (mfRef.current) {
                          mfRef.current.value = item.latex;
                          mfRef.current.focus();
                        }
                        onChange(item.latex);
                        setHistoryOpen(false);
                      }}
                      className="w-full truncate rounded-lg bg-white px-3 py-2 text-left font-mono text-sm text-slate-800 shadow-2xs hover:bg-slate-100 dark:bg-slate-800 dark:text-slate-100"
                    >
                      {item.latex}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>

      {/* 3. Bottom Keyboard Dock (Safe-area aware) */}
      <div className="border-t border-slate-200 bg-[#F7F7F8] pb-[max(0.5rem,env(safe-area-inset-bottom))] dark:border-slate-800 dark:bg-slate-900">
        {/* Top Action Row: abc | history | left | right | enter | backspace (plain icons, no borders) */}
        <div className="grid grid-cols-6 items-center px-1 pt-1">
          <button
            type="button"
            aria-label={abcMode ? t.switchToMath : t.switchToText}
            onMouseDown={(e) => e.preventDefault()}
            onPointerDown={handleToggleAbc}
            className={`flex min-h-[44px] touch-manipulation select-none items-center justify-center text-[17px] font-normal ${
              abcMode
                ? "font-semibold text-blue-600 dark:text-blue-400"
                : "text-slate-900 dark:text-slate-100"
            }`}
          >
            {abcMode ? "123" : "abc"}
          </button>

          <button
            type="button"
            aria-label={t.historyTitle}
            onMouseDown={(e) => e.preventDefault()}
            onPointerDown={(e) => {
              e.preventDefault();
              e.stopPropagation();
              setHistoryOpen((prev) => !prev);
            }}
            className={`flex min-h-[44px] touch-manipulation select-none items-center justify-center ${
              historyOpen ? "text-blue-600 dark:text-blue-400" : "text-slate-900 dark:text-slate-100"
            }`}
          >
            <HistoryClockIcon />
          </button>

          <button
            type="button"
            aria-label="Move cursor left"
            onMouseDown={(e) => e.preventDefault()}
            onPointerDown={(e) => startHoldRepeat(e, "left")}
            onPointerUp={stopRepeatTimer}
            onPointerCancel={stopRepeatTimer}
            onPointerLeave={stopRepeatTimer}
            className="flex min-h-[44px] touch-manipulation select-none items-center justify-center text-slate-900 active:opacity-50 dark:text-slate-100"
          >
            <ArrowLeftIcon />
          </button>

          <button
            type="button"
            aria-label="Move cursor right"
            onMouseDown={(e) => e.preventDefault()}
            onPointerDown={(e) => startHoldRepeat(e, "right")}
            onPointerUp={stopRepeatTimer}
            onPointerCancel={stopRepeatTimer}
            onPointerLeave={stopRepeatTimer}
            className="flex min-h-[44px] touch-manipulation select-none items-center justify-center text-slate-900 active:opacity-50 dark:text-slate-100"
          >
            <ArrowRightIcon />
          </button>

          <button
            type="button"
            aria-label="Enter"
            onMouseDown={(e) => e.preventDefault()}
            onPointerDown={handleEnterSubmit}
            className="flex min-h-[44px] touch-manipulation select-none items-center justify-center text-slate-900 active:opacity-50 dark:text-slate-100"
          >
            <ReturnEnterIcon />
          </button>

          <button
            type="button"
            aria-label="Backspace"
            onMouseDown={(e) => e.preventDefault()}
            onPointerDown={(e) => startHoldRepeat(e, "backspace")}
            onPointerUp={stopRepeatTimer}
            onPointerCancel={stopRepeatTimer}
            onPointerLeave={stopRepeatTimer}
            className="flex min-h-[44px] touch-manipulation select-none items-center justify-center text-slate-900 active:opacity-50 dark:text-slate-100"
          >
            <BackspaceKeyIcon />
          </button>
        </div>

        {/* Category Pill Row (4 two-line pills: active = solid black pill with white text) */}
        <div className="flex items-center gap-2 px-2.5 py-2">
          {CATEGORIES.map((cat) => (
            <CategoryPill
              key={cat.id}
              category={cat}
              active={cat.id === activeCategory}
              onSelect={handleSelectCategory}
            />
          ))}
        </div>

        {/* Optional Page Dots if active category has > 8 symbol keys */}
        {totalPages > 1 && (
          <div className="flex items-center justify-center gap-1.5 pb-1">
            {Array.from({ length: totalPages }).map((_, pIdx) => (
              <button
                key={pIdx}
                type="button"
                aria-label={`${t.pageLabel} ${pIdx + 1}`}
                onPointerDown={(e) => {
                  e.preventDefault();
                  setSymbolPage(pIdx);
                }}
                className={`h-1.5 rounded-full transition-all ${
                  pIdx === symbolPage ? "w-4 bg-slate-900 dark:bg-white" : "w-1.5 bg-slate-300"
                }`}
              />
            ))}
          </div>
        )}

        {/* Key Grid: 4 rows x (2 left symbol cols + 3 grey numpad cols + 1 right operator col) */}
        <div className="grid grid-cols-6 border-t border-slate-200/90 dark:border-slate-700/90">
          {[0, 1, 2, 3].map((rowIdx) => {
            const symLeft = pagedSymbolKeys[rowIdx * 2];
            const symRight = pagedSymbolKeys[rowIdx * 2 + 1];
            const num1 = NUMPAD_KEYS[rowIdx * 3];
            const num2 = NUMPAD_KEYS[rowIdx * 3 + 1];
            const num3 = NUMPAD_KEYS[rowIdx * 3 + 2];
            const op = OPERATOR_KEYS[rowIdx];

            return (
              <React.Fragment key={`row-${rowIdx}`}>
                {symLeft ? (
                  <KeyButton
                    keyDef={symLeft}
                    useKhmerDigits={useKhmerDigits}
                    onInsert={handleInsertLatex}
                    onPointerDownTrace={handlePointerDownTrace}
                  />
                ) : (
                  <div className="min-h-[52px] border-b border-r border-slate-200/90 bg-white dark:border-slate-700/90 dark:bg-slate-900" />
                )}

                {symRight ? (
                  <KeyButton
                    keyDef={symRight}
                    useKhmerDigits={useKhmerDigits}
                    onInsert={handleInsertLatex}
                    onPointerDownTrace={handlePointerDownTrace}
                  />
                ) : (
                  <div className="min-h-[52px] border-b border-r border-slate-200/90 bg-white dark:border-slate-700/90 dark:bg-slate-900" />
                )}

                <KeyButton
                  keyDef={num1}
                  useKhmerDigits={useKhmerDigits}
                  onInsert={handleInsertLatex}
                  onPointerDownTrace={handlePointerDownTrace}
                />
                <KeyButton
                  keyDef={num2}
                  useKhmerDigits={useKhmerDigits}
                  onInsert={handleInsertLatex}
                  onPointerDownTrace={handlePointerDownTrace}
                />
                <KeyButton
                  keyDef={num3}
                  useKhmerDigits={useKhmerDigits}
                  onInsert={handleInsertLatex}
                  onPointerDownTrace={handlePointerDownTrace}
                />
                <KeyButton
                  keyDef={op}
                  useKhmerDigits={useKhmerDigits}
                  onInsert={handleInsertLatex}
                  onPointerDownTrace={handlePointerDownTrace}
                />
              </React.Fragment>
            );
          })}
        </div>
      </div>
    </div>
  );
}