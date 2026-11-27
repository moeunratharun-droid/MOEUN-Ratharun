"use client";

import { useCallback, useState } from "react";
import { CameraScannerModal } from "@/components/CameraScannerModal";
import { ExamPaper } from "@/components/ExamPaper";
import { MathInput } from "@/components/MathInput";
import { RichText } from "@/components/RichText";
import { solveEquation } from "@/lib/api";
import { SAMPLE_EQUATIONS } from "@/lib/mock";
import { ErrorResponse, SolveResponse, SolverMethod } from "@/lib/types";

const METHOD_BADGE_KM: Record<SolverMethod, string> = {
  delta: "ប្រើ Δ",
  delta_prime: "ប្រើ Δ'",
  linear_balance: "សមីការដឺក្រេទី១",
  substitution: "វិធីជំនួស",
  elimination: "វិធីបូកបំបាត់",
  expand: "ពន្លាតពហុធា",
  factor: "ដាក់ជាកត្តា",
  rational_linear: "សមីការប្រភាគ (ដឺក្រេទី១)",
  rational_quadratic_delta: "សមីការប្រភាគ (Δ)",
  rational_quadratic_delta_prime: "សមីការប្រភាគ (Δ')",
  rational_factor: "សមីការប្រភាគ (ដាក់ជាកត្តា)",
  rational_identity: "សមីការប្រភាគ (ពិតជានិច្ច)",
  rational_contradiction: "សមីការប្រភាគ (គ្មានឫស)",
  sign_table_delta: "តារាងសញ្ញា (Δ)",
  sign_table_delta_prime: "តារាងសញ្ញា (Δ')",
  limit_direct: "ជំនួសតម្លៃដោយផ្ទាល់",
  limit_indeterminate_factor: "ទម្រង់ 0/0 (ដាក់ជាកត្តា)",
  limit_indeterminate_conjugate: "ទម្រង់ 0/0 (កន្សោមឆ្លាស់)",
  limit_infinity_rational: "លីមីតត្រង់ ±∞",
  limit_one_sided: "លីមីតម្ខាង (c/0)",
  derivative_power_sum: "ដេរីវេស្វ័យគុណ (xⁿ)'",
  derivative_product: "ដេរីវេផលគុណ (uv)'",
  derivative_quotient: "ដេរីវេផលចែក (u/v)'",
  derivative_chain: "ដេរីវេអនុគមន៍បណ្តាក់",
};

export default function SolverPage() {
  const [latex, setLatex] = useState<string>("x^2 - 5x + 6 = 0");
  const [loading, setLoading] = useState<boolean>(false);
  const [scannerOpen, setScannerOpen] = useState<boolean>(false);
  const [solution, setSolution] = useState<SolveResponse | null>(null);
  const [error, setError] = useState<ErrorResponse | null>(null);

  const handleSolve = useCallback(
    async (overrideLatex?: string) => {
      const target = (overrideLatex ?? latex).trim();
      if (!target) return;

      setLoading(true);
      setError(null);

      try {
        const result = await solveEquation(target);
        setSolution(result);
      } catch (err) {
        setSolution(null);
        const typedErr = err as ErrorResponse;
        setError({
          error_code: typedErr?.error_code ?? "SOLVER_MISMATCH",
          message_km:
            typedErr?.message_km ??
            "មានបញ្ហាក្នុងការដោះស្រាយសមីការ សូមពិនិត្យមើលទម្រង់ម្តងទៀត។",
          message_segments: typedErr?.message_segments,
        });
      } finally {
        setLoading(false);
      }
    },
    [latex]
  );

  const handleSelectSample = (sampleLatex: string) => {
    setLatex(sampleLatex);
    void handleSolve(sampleLatex);
  };

  const handleConfirmScannedLatex = (scannedLatex: string) => {
    setLatex(scannedLatex);
    setError(null);
  };

  return (
    <main className="min-h-screen bg-paper px-4 py-6 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-4xl">
        {/* Header */}
        <header className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand font-bold text-white shadow-sm">
              Δ
            </div>
            <div>
              <h1 className="text-lg font-bold text-ink sm:text-xl">
                ដោះស្រាយគណិតវិទ្យា
              </h1>
              <p className="text-xs text-slate-500">
                ទម្រង់សរសេរប្រឡងផ្លូវការ (MoEYS)
              </p>
            </div>
          </div>

          <span className="rounded-full bg-brand/10 px-3 py-1 text-xs font-semibold text-brand">
            គណិតវិទ្យា ថ្នាក់ទី៧–១២
          </span>
        </header>

        {/* Input Card */}
        <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
          <MathInput
            value={latex}
            onChange={setLatex}
            onSubmit={() => void handleSolve()}
            onOpenScanner={() => setScannerOpen(true)}
          />

          {/* 1-Click Samples */}
          <div className="mt-4 border-t border-slate-100 pt-3">
            <p className="mb-2 text-xs font-medium text-slate-500">
              សាកល្បងលំហាត់គំរូ៖
            </p>
            <div className="flex flex-wrap gap-2">
              {SAMPLE_EQUATIONS.map((sample) => (
                <button
                  key={sample.label_km}
                  type="button"
                  onClick={() => handleSelectSample(sample.latex)}
                  className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700 transition hover:border-brand hover:bg-brand/5 hover:text-brand"
                >
                  {sample.label_km}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-4 flex justify-end">
            <button
              type="button"
              disabled={loading || !latex.trim()}
              onClick={() => void handleSolve()}
              className="w-full rounded-xl bg-brand px-6 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand/90 disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto"
            >
              {loading ? "កំពុងដោះស្រាយ..." : "ដោះស្រាយលំហាត់"}
            </button>
          </div>
        </section>

        {/* Error Card */}
        {error && (
          <section className="mt-6 rounded-2xl border border-rose-200 bg-rose-50/80 p-4 sm:p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-sm font-bold text-rose-700">
                  មិនអាចដោះស្រាយលំហាត់នេះបានទេ
                </h2>
                <div className="mt-1 text-sm text-rose-800">
                  <RichText
                    segments={error.message_segments}
                    fallbackText={error.message_km}
                  />
                </div>
              </div>
              <span className="shrink-0 rounded-md bg-rose-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-rose-700">
                {error.error_code}
              </span>
            </div>
          </section>
        )}

        {/* Two-Layer Solution Output */}
        {solution && (
          <section className="mt-6">
            <div className="mb-3 flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500">
                លទ្ធផលដោះស្រាយតាមអត្រាកំណែ
              </span>
              <span className="rounded-full bg-brand/10 px-2.5 py-0.5 text-xs font-semibold text-brand">
                {METHOD_BADGE_KM[solution.method]}
              </span>
            </div>
            <ExamPaper solution={solution} />
          </section>
        )}
      </div>

      <CameraScannerModal
        open={scannerOpen}
        onClose={() => setScannerOpen(false)}
        onConfirmLatex={handleConfirmScannedLatex}
      />
    </main>
  );
}