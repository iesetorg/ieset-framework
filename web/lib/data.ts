import fs from "node:fs";
import path from "node:path";
import type {
  CatalogData,
  HypothesisIndexItem,
  PolicyMatrixData,
  QuizData,
  ScoreboardData,
  SiteSummary,
} from "./types";

const API_ROOT = path.join(process.cwd(), "public", "api", "v3");

function readJson<T>(relPath: string): T {
  const full = path.join(API_ROOT, relPath);
  const raw = fs.readFileSync(full, "utf-8");
  return JSON.parse(raw) as T;
}

export function getSummary(): SiteSummary {
  return readJson<SiteSummary>("summary.json");
}

export function getScoreboard(): ScoreboardData {
  return readJson<ScoreboardData>("scoreboard.json");
}

export function getPolicyMatrix(): PolicyMatrixData {
  return readJson<PolicyMatrixData>("policy_matrix.json");
}

export function getHypothesesIndex(): HypothesisIndexItem[] {
  return readJson<HypothesisIndexItem[]>("hypotheses_index.json");
}

export function getCatalog(): CatalogData {
  return readJson<CatalogData>("catalog.json");
}

export function getQuizData(): QuizData {
  return readJson<QuizData>("quiz.json");
}

export function fmtNum(n: number | null | undefined, digits = 3): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  if (Math.abs(n) >= 1000) return n.toLocaleString("en-US", { maximumFractionDigits: 1 });
  if (Math.abs(n) > 0 && Math.abs(n) < 0.001) return n.toExponential(2);
  return n.toFixed(digits);
}

export function fmtPval(p: number | null | undefined): string {
  if (p === null || p === undefined || Number.isNaN(p)) return "—";
  if (p < 0.0001) return "<0.0001";
  if (p < 0.001) return p.toFixed(4);
  return p.toFixed(3);
}

export function fmtInt(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  return n.toLocaleString("en-US");
}
