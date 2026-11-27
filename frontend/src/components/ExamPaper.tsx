"use client";

import React, { useState } from "react";
import katex from "katex";
import {
  ProblemType,
  RichSegment,
  SignTableData,
  SolveResponse,
  SolverMethod,
} from "@/lib/types";
import * as RichTextModule from "./RichText";
import * as SignTableModule from "./SignTable";

type RichTextComponent = React.ComponentType<{
  segments?: RichSegment[] | null;
  fallbackText?: string | null;
  className?: string;
}>;

type SignTableComponent = React.ComponentType<{
  table: SignTableData;
}>;

const RichText = ((RichTextModule as { RichText?: RichTextComponent }).RichText ??
  (RichTextModule as { default?: RichTextComponent }).default) as RichTextComponent;

const SignTable = ((SignTableModule as { SignTable?: SignTableComponent }).SignTable ??
  (SignTableModule as { default?: SignTableComponent }).default) as SignTableComponent;

export interface ParseBlockedError {
  status: "blocked";
  error_code: "PARSE_VERIFICATION_FAILED";
  message_km: string;
  raw_input_latex: string;
  understood_latex: string;
}

type ExamPaperSolution = SolveResponse & {
  raw_input_latex?: string | null;
  understood_latex?: string | null;
};

interface ExamPaperProps {
  solution: ExamPaperSolution;
}

const RECEIVED_LABEL_KM: Record<ProblemType, string> = {
  quadratic_equation: "សមីការដែលបានទទួល",
  linear_equation: "សមីការដែលបានទទួល",
  linear_system: "ប្រព័ន្ធសមីការដែលបានទទួល",
  polynomial: "កន្សោមដែលបានទទួល",
  rational_equation: "សមីការសនិទានដែលបានទទួល",
  quadratic_inequality: "វិសមីការដែលបានទទួល",
  limit: "លីមីតដែលបានទទួល",
  derivative: "អនុគមន៍ដែលបានទទួល",
};

const METHOD_BADGE_KM: Record<SolverMethod, string> = {
  delta: "ប្រើ Δ",
  delta_prime: "ប្រើ Δ'",
  linear_balance: "សមីការដឺក្រេទី១",
  substitution: "វិធីជំនួស",
  elimination: "វិធីបូកបំបាត់",
  expand: "ពន្លាតពហុធា",
  factor: "ដាក់ជាកត្តា",
  rational_linear: "សមីការសនិទាន (ដឺក្រេទី១)",
  rational_quadratic_delta: "សមីការសនិទាន (ប្រើ Δ)",
  rational_quadratic_delta_prime: "សមីការសនិទាន (ប្រើ Δ')",
  rational_factor: "សមីការសនិទាន (ដាក់ជាកត្តា)",
  rational_identity: "សមីការសនិទាន (ពិតគ្រប់តម្លៃ)",
  rational_contradiction: "សមីការសនិទាន (គ្មានឫស)",
  sign_table_delta: "តារាងសញ្ញា (ប្រើ Δ)",
  sign_table_delta_prime: "តារាងសញ្ញា (ប្រើ Δ')",
  limit_direct: "ជំនួសតម្លៃដោយផ្ទាល់",
  limit_indeterminate_factor: "ទម្រង់មិនកំណត់ (ដាក់ជាកត្តា)",
  limit_indeterminate_conjugate: "ទម្រង់មិនកំណត់ (កន្សោមឆ្លាស់)",
  limit_infinity_rational: "លីមីតត្រង់ ±∞",
  limit_one_sided: "លីមីតម្ខាង (c/0)",
  derivative_power_sum: "ដេរីវេស្វ័យគុណ (xⁿ)'",
  derivative_product: "ដេរីវេផលគុណ (uv)'",
  derivative_quotient: "ដេរីវេផលចែក (u/v)'",
  derivative_chain: "ដេរីវេអនុគមន៍បណ្តាក់",
};

function KatexBlock({
  latex,
  displayMode = false,
  className = "",
}: {
  latex: string;
  displayMode?: boolean;
  className?: string;
}) {
  const cleanLatex = latex.replace(/\\\\(?=[a-zA-Z])/g, "\\");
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
  return (
    <div
      className={className}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}

export function ParseBlockedBanner({ error }: { error: ParseBlockedError }) {
  return (
    <div className="space-y-3 rounded-2xl border border-red-200 bg-red-50 p-5 shadow-sm">
      <div className="text-sm font-semibold text-red-900 font-khmer">
        {error.message_km}
      </div>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div className="rounded-xl border border-red-100 bg-white p-3">
          <div className="mb-1 text-xs font-medium text-slate-500 font-khmer">
            អ្វីដែលអ្នកបានវាយ
          </div>
          {error.raw_input_latex ? (
            <KatexBlock
              latex={error.raw_input_latex}
              className="overflow-x-auto text-base text-slate-900"
            />
          ) : (
            <span className="text-sm text-slate-400">—</span>
          )}
        </div>
        <div className="rounded-xl border border-red-100 bg-white p-3">
          <div className="mb-1 text-xs font-medium text-slate-500 font-khmer">
            អ្វីដែលប្រព័ន្ធយល់
          </div>
          {error.understood_latex ? (
            <KatexBlock
              latex={error.understood_latex}
              className="overflow-x-auto text-base text-slate-900"
            />
          ) : (
            <span className="text-sm text-slate-400">—</span>
          )}
        </div>
      </div>
    </div>
  );
}

export function ExamPaper({ solution }: ExamPaperProps) {
  const [openStepIds, setOpenStepIds] = useState<Record<number, boolean>>({});

  const toggleStep = (id: number) => {
    setOpenStepIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const understoodLatex = solution.understood_latex || solution.normalized_latex;

  return (
    <div className="space-y-5">
      {/* 1. What We Understood Card (rendered from the PARSED expression) */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold text-slate-700 font-khmer">
            អ្វីដែលប្រព័ន្ធយល់ ({RECEIVED_LABEL_KM[solution.problem_type] ?? "លំហាត់ដែលបានទទួល"})
          </span>
          <span className="text-[11px] text-slate-400 font-khmer">
            បង្ហាញពីកន្សោមដែលបានបកប្រែរួច
          </span>
        </div>

        {solution.raw_input_latex ? (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-3">
              <div className="mb-1 text-xs font-medium text-slate-500 font-khmer">
                អ្វីដែលអ្នកបានវាយ
              </div>
              <KatexBlock
                latex={solution.raw_input_latex}
                displayMode={false}
                className="overflow-x-auto text-base text-slate-800"
              />
            </div>
            <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-3">
              <div className="mb-1 text-xs font-medium text-blue-700 font-khmer">
                អ្វីដែលប្រព័ន្ធយល់
              </div>
              <KatexBlock
                latex={understoodLatex}
                displayMode={false}
                className="overflow-x-auto text-lg text-slate-900"
              />
            </div>
          </div>
        ) : (
          <KatexBlock
            latex={understoodLatex}
            displayMode={false}
            className="overflow-x-auto text-lg text-slate-900"
          />
        )}
      </div>

      {/* 2. Final Answer Card */}
      <div className="rounded-2xl border border-emerald-200 bg-emerald-50/70 p-5 shadow-sm">
        <div className="mb-2 flex items-center justify-between gap-2">
          <span className="text-sm font-semibold text-emerald-900 font-khmer">
            ចម្លើយចុងក្រោយ
          </span>
          <span className="rounded-full bg-emerald-100 px-3 py-0.5 text-xs font-medium text-emerald-800 font-khmer">
            {METHOD_BADGE_KM[solution.method] ?? solution.method}
          </span>
        </div>

        <div className="mb-2 text-sm text-emerald-900">
          <RichText
            segments={solution.conclusion_segments}
            fallbackText={solution.conclusion_km}
          />
        </div>

        {solution.final_answer_latex && (
          <KatexBlock
            latex={solution.final_answer_latex}
            displayMode={false}
            className="overflow-x-auto text-lg font-semibold text-emerald-950"
          />
        )}

        {(solution.warning_km ||
          (solution.warning_segments && solution.warning_segments.length > 0)) && (
          <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900">
            <RichText
              segments={solution.warning_segments}
              fallbackText={solution.warning_km}
            />
          </div>
        )}
      </div>

      {/* 3. MoEYS Exam Paper Solution Card */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <h2 className="text-base font-bold text-slate-900 font-khmer">
            ទម្រង់សរសេរប្រឡង (Exam Paper)
          </h2>
          <span className="text-xs text-slate-500 font-khmer">
            ចុចលើជំហាននីមួយៗ ដើម្បីមើលការពន្យល់លម្អិត
          </span>
        </div>

        {/* Opening line + Problem statement */}
        <div className="mb-4 space-y-2">
          <div className="text-sm font-medium text-slate-800">
            <RichText
              segments={solution.opening_segments}
              fallbackText={solution.opening_km}
            />
          </div>
          <KatexBlock
            latex={understoodLatex}
            displayMode={false}
            className="overflow-x-auto pl-4 text-base text-slate-900"
          />
        </div>

        {/* Step-by-step MoEYS lines */}
        <div className="space-y-4">
          {solution.steps.map((step) => {
            const isOpen = !!openStepIds[step.id];
            return (
              <div
                key={step.id}
                className="rounded-xl border border-slate-100 bg-slate-50/60 p-4 transition-colors hover:border-slate-200"
              >
                {/* Step Exam Prose (Khmer text + inline KaTeX) */}
                {(step.exam_text_km ||
                  (step.exam_text_segments && step.exam_text_segments.length > 0)) && (
                  <div className="mb-2 text-sm font-medium leading-relaxed text-slate-800">
                    <RichText
                      segments={step.exam_text_segments}
                      fallbackText={step.exam_text_km}
                    />
                  </div>
                )}

                {/* Step Main Math Line */}
                {step.math_latex && (
                  <KatexBlock
                    latex={step.math_latex}
                    displayMode={false}
                    className="overflow-x-auto pl-4 text-base text-slate-900"
                  />
                )}

                {/* Optional Sub-steps */}
                {step.sub_steps_latex && step.sub_steps_latex.length > 0 && (
                  <div className="mt-2 space-y-1.5 pl-6">
                    {step.sub_steps_latex.map((sub, subIdx) => (
                      <KatexBlock
                        key={subIdx}
                        latex={sub}
                        displayMode={false}
                        className="overflow-x-auto text-sm text-slate-800"
                      />
                    ))}
                  </div>
                )}

                {/* Optional Sign Table (Wave 2 Quadratic Inequalities) */}
                {step.has_sign_table && solution.sign_table && SignTable && (
                  <div className="mt-3">
                    <SignTable table={solution.sign_table} />
                  </div>
                )}

                {/* Coach Explanation & Rubric Drawer Toggle */}
                <div className="mt-3">
                  <button
                    type="button"
                    onClick={() => toggleStep(step.id)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700 transition hover:bg-blue-100 font-khmer"
                  >
                    {isOpen
                      ? "បិទពន្យល់លម្អិត (Coach)"
                      : "ពន្យល់លម្អិត (Coach)"}
                  </button>

                  {isOpen && (
                    <div className="mt-2.5 space-y-2.5 rounded-xl border border-blue-100 bg-white p-3.5 text-sm leading-relaxed text-slate-700">
                      <div>
                        <RichText
                          segments={step.explanation_segments}
                          fallbackText={step.explanation_km}
                        />
                      </div>

                      {(step.rubric_tip_km ||
                        (step.rubric_tip_segments &&
                          step.rubric_tip_segments.length > 0)) && (
                        <div className="rounded-lg border border-amber-200 bg-amber-50/80 p-2.5 text-xs leading-relaxed text-amber-950">
                          <span className="mr-1.5 font-semibold text-amber-900 font-khmer">
                            ប្រយ័ត្នបាត់ពិន្ទុ
                          </span>
                          <RichText
                            segments={step.rubric_tip_segments}
                            fallbackText={step.rubric_tip_km}
                          />
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Exam Paper Bottom Conclusion */}
        <div className="mt-5 border-t border-slate-100 pt-4">
          <div className="mb-1.5 text-sm font-medium text-slate-800">
            <RichText
              segments={solution.conclusion_segments}
              fallbackText={solution.conclusion_km}
            />
          </div>
          {solution.final_answer_latex && (
            <KatexBlock
              latex={solution.final_answer_latex}
              displayMode={false}
              className="overflow-x-auto pl-4 text-base font-semibold text-slate-950"
            />
          )}
        </div>
      </div>
    </div>
  );
}

export default ExamPaper;