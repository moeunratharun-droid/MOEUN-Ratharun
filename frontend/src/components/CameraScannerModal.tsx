"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import katex from "katex";
import { scanMathImage } from "@/lib/api";
import { ErrorResponse, ScanResponse } from "@/lib/types";

interface CameraScannerModalProps {
  open: boolean;
  onClose: () => void;
  onConfirmLatex: (latex: string) => void;
}

interface CropRect {
  x: number; // normalized 0..1
  y: number; // normalized 0..1
  w: number; // normalized 0..1
  h: number; // normalized 0..1
}

export function CameraScannerModal({
  open,
  onClose,
  onConfirmLatex,
}: CameraScannerModalProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const cameraInputRef = useRef<HTMLInputElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);

  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [crop, setCrop] = useState<CropRect>({ x: 0.08, y: 0.25, w: 0.84, h: 0.5 });
  const [dragStart, setDragStart] = useState<{ x: number; y: number } | null>(null);

  const [scanning, setScanning] = useState(false);
  const [scanResult, setScanResult] = useState<ScanResponse | null>(null);
  const [editedLatex, setEditedLatex] = useState("");
  const [scanError, setScanError] = useState<string | null>(null);

  useEffect(() => {
    return () => {
      if (imageUrl) URL.revokeObjectURL(imageUrl);
    };
  }, [imageUrl]);

  const renderedPreviewHtml = useMemo(() => {
    const trimmed = editedLatex.trim();
    if (!trimmed) return "";
    try {
      return katex.renderToString(trimmed, {
        displayMode: true,
        throwOnError: false,
      });
    } catch {
      return "";
    }
  }, [editedLatex]);

  if (!open) return null;

  const handleFileSelected = (file: File | undefined) => {
    if (!file) return;
    if (imageUrl) URL.revokeObjectURL(imageUrl);
    const nextUrl = URL.createObjectURL(file);
    setImageUrl(nextUrl);
    setCrop({ x: 0.06, y: 0.2, w: 0.88, h: 0.6 });
    setScanResult(null);
    setEditedLatex("");
    setScanError(null);
  };

  const getRelativePos = (clientX: number, clientY: number) => {
    const el = containerRef.current;
    if (!el) return { x: 0, y: 0 };
    const rect = el.getBoundingClientRect();
    const x = Math.min(1, Math.max(0, (clientX - rect.left) / rect.width));
    const y = Math.min(1, Math.max(0, (clientY - rect.top) / rect.height));
    return { x, y };
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!imageUrl) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    const pos = getRelativePos(e.clientX, e.clientY);
    setDragStart(pos);
    setCrop({ x: pos.x, y: pos.y, w: 0.02, h: 0.02 });
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!dragStart) return;
    const pos = getRelativePos(e.clientX, e.clientY);
    const x = Math.min(dragStart.x, pos.x);
    const y = Math.min(dragStart.y, pos.y);
    const w = Math.max(0.04, Math.abs(pos.x - dragStart.x));
    const h = Math.max(0.04, Math.abs(pos.y - dragStart.y));
    setCrop({ x, y, w, h });
  };

  const handlePointerUp = () => {
    setDragStart(null);
  };

  const exportCroppedBlob = async (): Promise<Blob> => {
    const img = imgRef.current;
    if (!img) throw new Error("No image loaded");

    const sx = Math.round(crop.x * img.naturalWidth);
    const sy = Math.round(crop.y * img.naturalHeight);
    const sw = Math.max(16, Math.round(crop.w * img.naturalWidth));
    const sh = Math.max(16, Math.round(crop.h * img.naturalHeight));

    const canvas = document.createElement("canvas");
    canvas.width = sw;
    canvas.height = sh;
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Canvas unavailable");

    ctx.drawImage(img, sx, sy, sw, sh, 0, 0, sw, sh);

    return new Promise<Blob>((resolve, reject) => {
      canvas.toBlob(
        (blob) => {
          if (blob) resolve(blob);
          else reject(new Error("Failed to encode cropped image"));
        },
        "image/png",
        0.95
      );
    });
  };

  const handleScanCrop = async () => {
    if (!imageUrl) return;
    setScanning(true);
    setScanError(null);

    try {
      const croppedBlob = await exportCroppedBlob();
      const res = await scanMathImage(croppedBlob, "cropped_exercise.png");
      setScanResult(res);
      setEditedLatex(res.latex);
    } catch (err) {
      const typed = err as ErrorResponse;
      setScanError(
        typed?.message_km ?? "មិនអាចស្កេនរូបភាពបានទេ សូមព្យាយាមម្តងទៀត។"
      );
    } finally {
      setScanning(false);
    }
  };

  const handleConfirm = () => {
    const finalLatex = editedLatex.trim();
    if (!finalLatex) return;
    onConfirmLatex(finalLatex);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs">
      <div className="max-h-[92vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-slate-200 bg-white p-5 shadow-xl sm:p-6">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div>
            <h2 className="text-base font-bold text-ink sm:text-lg">
              ស្កេនលំហាត់ពីរូបភាព ឬកាមេរ៉ា
            </h2>
            <p className="text-xs text-slate-500">
              អូសកាត់ (Crop) ឱ្យចំលំហាត់តែមួយ រួចពិនិត្យមើល LaTeX មុននឹងដោះស្រាយ
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg px-2.5 py-1 text-sm font-semibold text-slate-500 hover:bg-slate-100 hover:text-slate-700"
          >
            ✕
          </button>
        </div>

        {/* Hidden Inputs */}
        <input
          ref={cameraInputRef}
          type="file"
          accept="image/*"
          capture="environment"
          className="hidden"
          onChange={(e) => handleFileSelected(e.target.files?.[0])}
        />
        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="hidden"
          onChange={(e) => handleFileSelected(e.target.files?.[0])}
        />

        {/* Upload / Camera Buttons */}
        <div className="mt-4 flex flex-wrap gap-2.5">
          <button
            type="button"
            onClick={() => cameraInputRef.current?.click()}
            className="rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-brand/90 sm:text-sm"
          >
            ថតរូបលំហាត់ (Camera)
          </button>
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50 sm:text-sm"
          >
            ជ្រើសរើសរូបភាព (Upload)
          </button>
        </div>

        {/* Crop Canvas Area */}
        {imageUrl && (
          <div className="mt-4">
            <p className="mb-1.5 text-xs font-medium text-slate-600">
              អូសម្រាមដៃ ឬ Mouse លើរូបភាពដើម្បីកំណត់ប្រអប់កាត់ (Crop Box)៖
            </p>
            <div
              ref={containerRef}
              onPointerDown={handlePointerDown}
              onPointerMove={handlePointerMove}
              onPointerUp={handlePointerUp}
              className="relative mx-auto w-full max-w-lg touch-none select-none overflow-hidden rounded-xl border border-slate-300 bg-slate-950"
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                ref={imgRef}
                src={imageUrl}
                alt="លំហាត់ដែលបានថត"
                className="block max-h-80 w-full object-contain"
              />
              {/* Crop Selection Overlay */}
              <div
                style={{
                  left: `${crop.x * 100}%`,
                  top: `${crop.y * 100}%`,
                  width: `${crop.w * 100}%`,
                  height: `${crop.h * 100}%`,
                }}
                className="pointer-events-none absolute border-2 border-amber-400 bg-amber-300/15 shadow-[0_0_0_9999px_rgba(15,23,42,0.45)]"
              />
            </div>

            <div className="mt-3 flex justify-end">
              <button
                type="button"
                disabled={scanning}
                onClick={() => void handleScanCrop()}
                className="rounded-xl bg-amber-600 px-5 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-amber-700 disabled:opacity-50 sm:text-sm"
              >
                {scanning ? "កំពុងអានរូបភាព..." : "ស្កេនតំបន់ដែលបានកាត់"}
              </button>
            </div>
          </div>
        )}

        {/* Scan Error */}
        {scanError && (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-700 sm:text-sm">
            {scanError}
          </div>
        )}

        {/* Editable Verification Preview Box (Never Auto-Solved) */}
        {scanResult && (
          <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50/50 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-bold text-emerald-900 sm:text-sm">
                ពិនិត្យ និងកែសម្រួលលំហាត់ដែលស្កេនបាន៖
              </span>
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                  scanResult.confidence === "high"
                    ? "bg-emerald-100 text-emerald-800"
                    : scanResult.confidence === "medium"
                    ? "bg-amber-100 text-amber-800"
                    : "bg-rose-100 text-rose-800"
                }`}
              >
                ភាពច្បាស់៖{" "}
                {scanResult.confidence === "high"
                  ? "ខ្ពស់"
                  : scanResult.confidence === "medium"
                  ? "មធ្យម"
                  : "ទាប (សូមពិនិត្យ)"}
              </span>
            </div>

            {scanResult.notes_km && (
              <p className="mt-1.5 text-xs text-amber-800">{scanResult.notes_km}</p>
            )}

            {/* Rendered KaTeX Preview */}
            {renderedPreviewHtml && (
              <div
                className="mt-2.5 overflow-x-auto rounded-lg border border-slate-200 bg-white px-3 py-2 text-ink"
                dangerouslySetInnerHTML={{ __html: renderedPreviewHtml }}
              />
            )}

            {/* Editable LaTeX Box */}
            <label className="mt-3 block text-xs font-medium text-slate-600">
              កែសម្រួលកូដ LaTeX (ប្រសិនបើមានតួអក្សរខុស)៖
            </label>
            <textarea
              rows={2}
              value={editedLatex}
              onChange={(e) => setEditedLatex(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white p-2 font-mono text-xs text-ink focus:border-brand focus:outline-none sm:text-sm"
            />

            <div className="mt-3 flex justify-end gap-2">
              <button
                type="button"
                onClick={onClose}
                className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                បោះបង់
              </button>
              <button
                type="button"
                disabled={!editedLatex.trim()}
                onClick={handleConfirm}
                className="rounded-xl bg-brand px-5 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-brand/90 disabled:opacity-50 sm:text-sm"
              >
                បញ្ចូលទៅប្រអប់ដោះស្រាយ
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}