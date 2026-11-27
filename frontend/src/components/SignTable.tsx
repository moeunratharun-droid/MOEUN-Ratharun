"use client";

import React from "react";
import katex from "katex";

export interface SignTableData {
  variable: string;
  expression_latex: string;
  x_points: string[];
  intervals: string[];
  root_markers: string[];
  a_sign: "+" | "-";
}

function MathCell({ latex }: { latex: string }) {
  const html = katex.renderToString(latex, {
    throwOnError: false,
    displayMode: false,
  });
  return <span dangerouslySetInnerHTML={{ __html: html }} />;
}

export default function SignTable({ table }: { table: SignTableData }) {
  const totalCols = table.x_points.length + table.intervals.length;

  return (
    <div className="my-3 overflow-x-auto rounded-lg border border-slate-300 bg-white">
      <table className="w-full min-w-[320px] border-collapse text-center text-sm sm:text-base">
        <tbody>
          <tr className="border-b border-slate-300 bg-slate-50">
            <td className="w-24 border-r border-slate-300 px-3 py-2 font-semibold">
              <MathCell latex={table.variable} />
            </td>
            {table.x_points.map((pt, i) => (
              <React.Fragment key={`x-${i}`}>
                <td className="px-2 py-2 font-medium">
                  <MathCell latex={pt} />
                </td>
                {i < table.intervals.length && <td className="px-4 py-2" />}
              </React.Fragment>
            ))}
          </tr>
          <tr>
            <td className="border-r border-slate-300 bg-slate-50 px-3 py-3 font-semibold">
              <MathCell latex={table.expression_latex} />
            </td>
            {Array.from({ length: totalCols }).map((_, colIdx) => {
              if (colIdx === 0 || colIdx === totalCols - 1) {
                return <td key={`f-${colIdx}`} className="px-2 py-3" />;
              }
              if (colIdx % 2 === 1) {
                const sign = table.intervals[(colIdx - 1) / 2];
                return (
                  <td
                    key={`f-${colIdx}`}
                    className={`px-4 py-3 text-lg font-bold ${
                      sign === "+" ? "text-emerald-700" : "text-rose-700"
                    }`}
                  >
                    {sign}
                  </td>
                );
              }
              const marker = table.root_markers[colIdx / 2 - 1] ?? "0";
              return (
                <td
                  key={`f-${colIdx}`}
                  className="relative px-2 py-3 font-semibold text-slate-800"
                >
                  <span className="inline-block border-x border-dashed border-slate-400 px-2">
                    {marker}
                  </span>
                </td>
              );
            })}
          </tr>
        </tbody>
      </table>
    </div>
  );
}