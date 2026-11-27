"use client";

import React, { useEffect, useRef, useState } from "react";
import type { MathfieldElement } from "mathlive";
import { MathKeyboardSheet } from "@/components/MathKeyboard";

interface MathInputProps {
  value: string;
  onChange: (latex: string) => void;
  onSubmit: () => void;
  onOpenScanner?: () => void;
}

const QUICK_INSERTS = [
  { label: "ប្រព័ន្ធ { }", template: String.raw`\begin{cases} #0 \\ #0 \end{cases}` },
  { label: "y", template: "y" },
  { label: "x²", template: "x^2" },
  { label: "ប្រភាគ", template: String.raw`\frac{#0}{#0}` },
  { label: "lim", template: String.raw`\lim_{x \to #0} #0` },
];

export function MathInput({
  value,
  onChange,
  onSubmit,
  onOpenScanner,
}: MathInputProps) {
  const mfRef = useRef<MathfieldElement | null>(null);
  const [ready, setReady] = useState(false);
  const [keyboardOpen, setKeyboardOpen] = useState(false);

  useEffect(() => {
    let mounted = true;
    import("mathlive").then(() => {
      if (mounted) setReady(true);
    });
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    const el = mfRef.current;
    if (!el || !ready) return;
    if (el.value !== value) {
      el.value = value;
    }
  }, [value, ready]);

  useEffect(() => {
    const el = mfRef.current;
    if (!el || !ready) return;

    const handleInput = () => {
      onChange(el.value);
    };

    const handleKeyDown = (evt: KeyboardEvent) => {
      if (evt.key === "Enter" && !evt.shiftKey) {
        evt.preventDefault();
        onSubmit();
      }
    };

    el.addEventListener("input", handleInput);
    el.addEventListener("keydown", handleKeyDown);
    return () => {
      el.removeEventListener("input", handleInput);
      el.removeEventListener("keydown", handleKeyDown);
    };
  }, [onChange, onSubmit, ready]);

  const handleToggleKeyboard = () => {
    const vk = (
      window as unknown as {
        mathVirtualKeyboard?: {
          visible: boolean;
          hide: () => void;
        };
      }
    ).mathVirtualKeyboard;
    if (vk?.visible) {
      vk.hide();
    }
    setKeyboardOpen((prev) => !prev);
  };

  const handleInsert = (template: string) => {
    const el = mfRef.current;
    if (!el) return;
    el.focus();
    el.insert(template, { insertionMode: "replaceSelection", focus: true });
    onChange(el.value);
  };

  const handleClear = () => {
    const el = mfRef.current;
    if (el) {
      el.value = "";
      el.focus();
    }
    onChange("");
  };

  return (
    <div className="w-full">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <label className="text-sm font-semibold text-ink">
          បញ្ចូលសមីការ ឬកន្សោមពិជគណិត
        </label>
        <div className="flex items-center gap-3">
          {onOpenScanner && (
            <button
              type="button"
              onClick={onOpenScanner}
              className="rounded-lg border border-brand/30 bg-brand/5 px-2.5 py-1 text-xs font-semibold text-brand transition hover:bg-brand/10"
            >
              ស្កេនរូបភាព / កាមេរ៉ា
            </button>
          )}
          <button
            type="button"
            onClick={handleToggleKeyboard}
            className="text-xs font-semibold text-brand hover:underline"
          >
            ក្ដារចុចគណិតវិទ្យា
          </button>
        </div>
      </div>

      {React.createElement("math-field", {
        ref: mfRef,
        "aria-label": "បញ្ចូលសមីការ ឬកន្សោម",
        "virtual-keyboard-policy": "manual",
      })}

      <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
        <span className="text-xs text-slate-500">បញ្ចូលរហ័ស៖</span>
        {QUICK_INSERTS.map((item) => (
          <button
            key={item.label}
            type="button"
            onClick={() => handleInsert(item.template)}
            className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 transition hover:border-brand/40 hover:bg-brand/5 hover:text-brand"
          >
            {item.label}
          </button>
        ))}
        {value && (
          <button
            type="button"
            onClick={handleClear}
            className="ml-auto rounded-md px-2 py-1 text-xs font-medium text-slate-500 hover:bg-rose-50 hover:text-rose-600"
          >
            សម្អាត
          </button>
        )}
      </div>

      <MathKeyboardSheet
        open={keyboardOpen}
        value={value}
        onChange={onChange}
        onSubmit={() => {
          setKeyboardOpen(false);
          onSubmit();
        }}
        onClose={() => setKeyboardOpen(false)}
      />
    </div>
  );
}