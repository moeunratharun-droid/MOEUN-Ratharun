import { getMockSolution } from "./mock";
import {
  ErrorResponse,
  ScanResponse,
  SolveRequest,
  SolveResponse,
} from "./types";

const USE_MOCK = false;

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function solveEquation(latex: string): Promise<SolveResponse> {
  if (USE_MOCK) {
    await new Promise((resolve) => setTimeout(resolve, 450));
    return getMockSolution(latex);
  }

  const payload: SolveRequest = { latex };
  const res = await fetch(`${API_BASE_URL}/api/solve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    let errData: ErrorResponse | null = null;
    try {
      errData = (await res.json()) as ErrorResponse;
    } catch {
      // Fallback if response is not JSON
    }
    throw (
      errData ?? {
        error_code: "SOLVER_MISMATCH",
        message_km: "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនគណនាបានទេ សូមព្យាយាមម្តងទៀត។",
      }
    );
  }

  return (await res.json()) as SolveResponse;
}

export async function scanMathImage(
  file: Blob,
  filename = "exercise.png"
): Promise<ScanResponse> {
  const formData = new FormData();
  formData.append("file", file, filename);

  const res = await fetch(`${API_BASE_URL}/api/scan`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    let errData: ErrorResponse | null = null;
    try {
      errData = (await res.json()) as ErrorResponse;
    } catch {
      // Fallback if response is not JSON
    }
    throw (
      errData ?? {
        error_code: "SCAN_FAILED",
        message_km: "មិនអាចស្កេនរូបភាពបានទេ សូមព្យាយាមម្តងទៀត។",
      }
    );
  }

  return (await res.json()) as ScanResponse;
}