"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import type { QuizData } from "@/lib/types";
import {
  evaluateQuiz,
  QUIZ_CHOICES,
  type QuizAnswersMap,
  type QuizChoice,
  type QuizResultReport,
} from "@/lib/quiz-engine";
import { ESTIMATOR_LABELS, fmtInt, fmtNum, fmtPct, fmtPval, PILLAR_SHORT } from "@/lib/format";
import { ArchetypeEmblem, BeliefsCompassSVG } from "./QuizGraphics";
import { HypothesisInspectorModal } from "./HypothesisInspectorModal";

type Stage = "intro" | "active" | "results";
type AutopsyFilter = "all" | "confirmed" | "wrecked" | "fence";

function downloadDossierPng(report: QuizResultReport, snapshotId: string, totalRuns: number) {
  const w = 1200;
  const h = 1500;
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const a = report.archetype;

  // Obsidian background
  ctx.fillStyle = a.bgSurface;
  ctx.fillRect(0, 0, w, h);

  // Subtle dot grid
  ctx.fillStyle = "rgba(255,255,255,0.04)";
  for (let gx = 40; gx < w; gx += 32) {
    for (let gy = 40; gy < h; gy += 32) {
      ctx.fillRect(gx, gy, 2, 2);
    }
  }

  // Outer editorial frame
  ctx.strokeStyle = a.accent;
  ctx.lineWidth = 3;
  ctx.strokeRect(36, 36, w - 72, h - 72);

  // Top telemetry header
  ctx.fillStyle = "#94a3b8";
  ctx.font = '600 20px "SF Mono", Menlo, monospace';
  ctx.fillText("IESET v3 // EMPIRICAL BELIEFS STRESS-TEST", 78, 96);
  ctx.textAlign = "right";
  ctx.fillText(`SNAPSHOT ${snapshotId}`, w - 78, 96);
  ctx.textAlign = "left";

  ctx.strokeStyle = "rgba(255,255,255,0.12)";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(78, 122);
  ctx.lineTo(w - 78, 122);
  ctx.stroke();

  // Archetype Code & Title
  ctx.fillStyle = a.accent;
  ctx.font = '700 22px "SF Mono", Menlo, monospace';
  ctx.fillText(a.code, 78, 184);

  ctx.fillStyle = "#ffffff";
  ctx.font = '700 62px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
  ctx.fillText(a.title, 78, 256);

  ctx.fillStyle = a.secondary;
  ctx.font = '600 20px "SF Mono", Menlo, monospace';
  ctx.fillText(`AESTHETIC: ${a.aestheticName.toUpperCase()}`, 78, 302);

  // Tagline wrap
  ctx.fillStyle = "#cbd5e1";
  ctx.font = '400 26px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
  wrapText(ctx, a.tagline, 78, 360, w - 156, 36);

  // Big Score & Grade Boxes
  const boxY = 468;
  drawMetricBox(ctx, 78, boxY, 310, 210, "EMPIRICAL SCORE", `${report.empiricalScore}/100`, a.accent);
  drawMetricBox(ctx, 412, boxY, 220, 210, "GRADE", report.grade, a.accent);
  drawMetricBox(
    ctx,
    656,
    boxY,
    466,
    210,
    "CONFIRMED / WRECKED",
    `${report.confirmedCount}W — ${report.wreckedCount}L (${report.fenceCount} HEDGE)`,
    "#ffffff"
  );

  // Closest Schools Section
  ctx.fillStyle = "#94a3b8";
  ctx.font = '600 18px "SF Mono", Menlo, monospace';
  ctx.fillText("CLOSEST ECONOMIC SCHOOLS (LIVE 16-SCHOOL ALIGNMENT)", 78, 748);

  report.topSchools.forEach((sm, i) => {
    const ry = 782 + i * 74;
    ctx.fillStyle = "rgba(255,255,255,0.04)";
    ctx.fillRect(78, ry, w - 156, 60);
    ctx.fillStyle = i === 0 ? a.accent : "#e2e8f0";
    ctx.font = '700 24px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
    ctx.fillText(`#${i + 1}  ${sm.school.name}`, 102, ry + 38);
    ctx.textAlign = "right";
    ctx.fillStyle = "#94a3b8";
    ctx.font = '600 20px "SF Mono", Menlo, monospace';
    ctx.fillText(
      `${sm.matchPct}% match · IESET Rank #${sm.school.rank ?? "—"} (${(
        sm.school.directional_accuracy * 100
      ).toFixed(1)}%)`,
      w - 102,
      ry + 38
    );
    ctx.textAlign = "left";
  });

  // Coordinate Bars
  const coordY = 1045;
  ctx.fillStyle = "#94a3b8";
  ctx.font = '600 18px "SF Mono", Menlo, monospace';
  ctx.fillText("ECONOMIC COORDINATES", 78, coordY);

  drawAxisBar(ctx, 78, coordY + 34, w - 156, "STATE STEERING", "FREE MARKETS", report.marketAxis, a.accent);
  drawAxisBar(
    ctx,
    78,
    coordY + 128,
    w - 156,
    "DEFICIT / SOFT MONEY",
    "SOUND MONEY & FISCAL RULES",
    report.orthodoxyAxis,
    a.accent
  );

  // Diagnosis Footer
  ctx.fillStyle = "#cbd5e1";
  ctx.font = '400 22px -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
  wrapText(ctx, report.archetype.diagnosis, 78, 1295, w - 156, 32);

  // Bottom bar
  ctx.fillStyle = "#64748b";
  ctx.font = '600 18px "SF Mono", Menlo, monospace';
  ctx.fillText(`GRADED AGAINST ${totalRuns.toLocaleString("en-US")} REPRODUCED HYPOTHESES`, 78, h - 72);
  ctx.textAlign = "right";
  ctx.fillStyle = a.accent;
  ctx.fillText("IESET.ORG/QUIZ", w - 78, h - 72);
  ctx.textAlign = "left";

  const link = document.createElement("a");
  link.download = `ieset-v3-${report.archetype.id}.png`;
  link.href = canvas.toDataURL("image/png");
  link.click();
}

function drawMetricBox(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  label: string,
  value: string,
  valColor: string
) {
  ctx.fillStyle = "rgba(255,255,255,0.035)";
  ctx.fillRect(x, y, w, h);
  ctx.strokeStyle = "rgba(255,255,255,0.14)";
  ctx.lineWidth = 1.5;
  ctx.strokeRect(x, y, w, h);

  ctx.fillStyle = "#94a3b8";
  ctx.font = '600 17px "SF Mono", Menlo, monospace';
  ctx.fillText(label, x + 26, y + 48);

  ctx.fillStyle = valColor;
  ctx.font = '700 48px "SF Mono", Menlo, monospace';
  ctx.fillText(value, x + 26, y + 144);
}

function drawAxisBar(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  leftLbl: string,
  rightLbl: string,
  val: number,
  accent: string
) {
  ctx.fillStyle = "#94a3b8";
  ctx.font = '600 15px "SF Mono", Menlo, monospace';
  ctx.fillText(leftLbl, x, y);
  ctx.textAlign = "right";
  ctx.fillText(rightLbl, x + w, y);
  ctx.textAlign = "left";

  const barY = y + 18;
  ctx.fillStyle = "rgba(255,255,255,0.1)";
  ctx.fillRect(x, barY, w, 12);
  ctx.fillStyle = "rgba(255,255,255,0.3)";
  ctx.fillRect(x + w / 2 - 1, barY - 6, 2, 24);

  const px = x + ((val + 100) / 200) * w;
  ctx.fillStyle = accent;
  ctx.beginPath();
  ctx.arc(px, barY + 6, 11, 0, Math.PI * 2);
  ctx.fill();
}

function wrapText(
  ctx: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  maxWidth: number,
  lineHeight: number
) {
  const words = text.split(" ");
  let line = "";
  let cy = y;
  for (const word of words) {
    const test = line ? `${line} ${word}` : word;
    if (ctx.measureText(test).width > maxWidth && line) {
      ctx.fillText(line, x, cy);
      line = word;
      cy += lineHeight;
    } else {
      line = test;
    }
  }
  if (line) ctx.fillText(line, x, cy);
}

export function QuizClient({ data }: { data: QuizData }) {
  const [stage, setStage] = useState<Stage>("intro");
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<QuizAnswersMap>({});
  const [autopsyFilter, setAutopsyFilter] = useState<AutopsyFilter>("all");
  const [copiedText, setCopiedText] = useState(false);
  const [inspectTarget, setInspectTarget] = useState<{ id: string; topic: string } | null>(null);

  const currentQ = data.questions[index];
  const report = useMemo(() => evaluateQuiz(data, answers), [data, answers]);

  const selectChoice = useCallback(
    (val: QuizChoice) => {
      if (!currentQ) return;
      setAnswers((prev) => ({ ...prev, [currentQ.id]: val }));
      // Snappy auto-advance after brief visual feedback
      window.setTimeout(() => {
        if (index < data.questions.length - 1) {
          setIndex((i) => Math.min(data.questions.length - 1, i + 1));
        } else {
          setStage("results");
        }
      }, 170);
    },
    [currentQ, index, data.questions.length]
  );

  // Keyboard shortcuts 1..5 during active quiz
  useEffect(() => {
    if (stage !== "active") return;
    const onKey = (ev: KeyboardEvent) => {
      if (ev.target instanceof HTMLInputElement || ev.target instanceof HTMLTextAreaElement) return;
      const found = QUIZ_CHOICES.find((c) => c.key === ev.key);
      if (found) {
        ev.preventDefault();
        selectChoice(found.value);
      } else if (ev.key === "ArrowLeft" && index > 0) {
        setIndex((i) => i - 1);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [stage, index, selectChoice]);

  function startQuiz() {
    setAnswers({});
    setIndex(0);
    setAutopsyFilter("all");
    setCopiedText(false);
    setStage("active");
  }

  function copyShareSummary() {
    const top = report.topSchools[0];
    const lines = [
      `IESET v3 Empirical Beliefs Stress-Test`,
      `Archetype: ${report.archetype.title} (${report.archetype.aestheticName})`,
      `Empirical Score: ${report.empiricalScore}/100 (Grade ${report.grade})`,
      `Record: ${report.confirmedCount} Confirmed / ${report.wreckedCount} Wrecked / ${report.fenceCount} Fence-Sat`,
      top
        ? `Closest School: ${top.school.name} (${top.matchPct}% match · IESET Rank #${top.school.rank})`
        : "",
      `Snapshot: ${data.snapshot_id} (${fmtInt(data.total_corpus_runs)} reproduced runs)`,
    ]
      .filter(Boolean)
      .join("\n");
    navigator.clipboard?.writeText(lines);
    setCopiedText(true);
    window.setTimeout(() => setCopiedText(false), 2500);
  }

  const filteredAutopsy = useMemo(() => {
    if (autopsyFilter === "all") return report.autopsy;
    return report.autopsy.filter((a) => a.status === autopsyFilter);
  }, [report.autopsy, autopsyFilter]);

  const activeAccent = stage === "results" ? report.archetype.accent : "#38bdf8";

  return (
    <div
      className="relative overflow-hidden rounded-xl border text-[#e2e8f0] shadow-xl transition-colors duration-300"
      style={{
        backgroundColor: stage === "results" ? report.archetype.bgSurface : "#0d1117",
        borderColor: stage === "results" ? `${activeAccent}55` : "#243041",
        backgroundImage:
          "radial-gradient(rgba(255,255,255,0.05) 1px, transparent 1px)",
        backgroundSize: "22px 22px",
      }}
    >
      {/* Top Terminal Telemetry Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 bg-black/35 px-5 py-3 mono text-[11px] text-[#94a3b8]">
        <div className="flex items-center gap-2.5">
          <span
            className="h-2 w-2 rounded-full"
            style={{ backgroundColor: activeAccent }}
          />
          <span className="font-semibold tracking-wider text-white">
            IESET // BELIEFS STRESS-TEST
          </span>
          <span className="hidden text-[#475569] sm:inline">|</span>
          <span className="hidden sm:inline">14 LIVE EMPIRICAL ANCHORS</span>
        </div>
        <div className="flex items-center gap-3">
          <span>SNAPSHOT {data.snapshot_id.slice(0, 10)}</span>
          <span className="hidden rounded border border-white/15 px-1.5 py-0.5 text-[10px] text-[#cbd5e1] sm:inline">
            {fmtInt(data.total_corpus_runs)} RUNS REPRODUCED
          </span>
        </div>
      </div>

      {/* STAGE 1: INTRO */}
      {stage === "intro" && (
        <div className="grid gap-10 px-6 py-10 md:grid-cols-12 md:px-10 md:py-12">
          <div className="flex flex-col justify-center md:col-span-7">
            <div className="mono inline-flex w-fit items-center gap-2 rounded border border-[#38bdf8]/35 bg-[#38bdf8]/10 px-2.5 py-1 text-[11px] font-semibold tracking-wider text-[#38bdf8]">
              NO HR HEDGING · REAL ECONOMETRIC RECEIPTS
            </div>

            <h1 className="mt-5 text-[34px] font-bold leading-[1.08] tracking-tight text-white sm:text-[46px]">
              Think your economics survives the data?{" "}
              <span className="text-[#38bdf8]">Prove it.</span>
            </h1>

            <p className="mt-4 max-w-xl text-[15.5px] leading-relaxed text-[#94a3b8]">
              Forget timid personality compasses that refuse to keep score. Take a stand on{" "}
              <strong className="text-white">14 contested economic claims</strong>—spanning
              market reforms, shock therapy, corporate tax cuts, debt brakes, inflation, tariffs,
              and green mandates—and get graded head-to-head against our bit-exact{" "}
              <strong className="text-white">{fmtInt(data.total_corpus_runs)}-run</strong>{" "}
              empirical engine.
            </p>

            <div className="mt-7 flex flex-wrap items-center gap-4">
              <button
                type="button"
                onClick={startQuiz}
                className="mono rounded border border-[#38bdf8] bg-[#38bdf8] px-6 py-3 text-[13px] font-bold tracking-wider text-[#090d12] transition hover:bg-[#7dd3fc]"
              >
                ENTER THE STRESS-TEST →
              </button>
              <span className="mono text-[11.5px] text-[#64748b]">
                ~90 SECONDS · KEYS 1–5 SUPPORTED
              </span>
            </div>

            <div className="mt-8 grid grid-cols-3 gap-3 border-t border-white/10 pt-6">
              <div>
                <div className="mono text-[11px] text-[#38bdf8]">01 // SCORE</div>
                <div className="mt-1 text-[13px] font-semibold text-white">0–100 &amp; Grade</div>
                <div className="mt-0.5 text-[11.5px] text-[#64748b]">
                  Conviction-weighted vs live causal &amp; panel verdicts.
                </div>
              </div>
              <div>
                <div className="mono text-[11px] text-[#10b981]">02 // AESTHETIC</div>
                <div className="mt-1 text-[13px] font-semibold text-white">Archetype Dossier</div>
                <div className="mt-0.5 text-[11.5px] text-[#64748b]">
                  8 distinct archetypes + downloadable PNG card.
                </div>
              </div>
              <div>
                <div className="mono text-[11px] text-[#f59e0b]">03 // RECEIPTS</div>
                <div className="mt-1 text-[13px] font-semibold text-white">Click Any Study</div>
                <div className="mt-0.5 text-[11.5px] text-[#64748b]">
                  Inspect exact β, p-value, gates &amp; SHA256 hashes.
                </div>
              </div>
            </div>
          </div>

          <div className="flex flex-col items-center justify-center rounded-lg border border-white/10 bg-black/35 p-6 md:col-span-5">
            <div className="mono mb-2 w-full flex justify-between text-[10.5px] text-[#64748b]">
              <span>LIVE 2D BELIEFS COMPASS</span>
              <span className="text-[#38bdf8]">16 SCHOOLS MAPPED</span>
            </div>
            <BeliefsCompassSVG marketAxis={54} orthodoxyAxis={68} accent="#38bdf8" preview />
            <div className="mt-2 w-full border-t border-white/10 pt-3 text-center mono text-[11px] text-[#94a3b8]">
              Balanced 7 Agree / 7 Disagree empirical truths — smashing one side fails.
            </div>
          </div>
        </div>
      )}

      {/* STAGE 2: ACTIVE QUESTIONS */}
      {stage === "active" && currentQ && (
        <div className="mx-auto max-w-3xl px-6 py-10 md:px-10 md:py-12">
          {/* Progress Rail */}
          <div className="flex items-center justify-between mono text-[11.5px] text-[#94a3b8]">
            <span>
              CLAIM {String(index + 1).padStart(2, "0")} / {data.questions.length}
            </span>
            <span className="text-[#38bdf8]">
              {PILLAR_SHORT[currentQ.pillar] || currentQ.pillar} · {currentQ.tag}
            </span>
          </div>
          <div className="mt-2.5 flex gap-1.5">
            {data.questions.map((q, i) => {
              const answered = answers[q.id] !== undefined;
              return (
                <button
                  key={q.id}
                  type="button"
                  onClick={() => setIndex(i)}
                  title={`Jump to Q${i + 1}`}
                  className="h-1.5 flex-1 rounded-full transition-colors"
                  style={{
                    backgroundColor:
                      i === index
                        ? "#38bdf8"
                        : answered
                        ? "#10b981"
                        : "rgba(255,255,255,0.12)",
                  }}
                />
              );
            })}
          </div>

          {/* Question Card */}
          <div className="mt-7 rounded-lg border border-white/12 bg-[#131a24]/90 p-6 sm:p-8">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="mono rounded border border-white/15 bg-black/40 px-2 py-0.5 text-[10.5px] text-[#cbd5e1]">
                ANCHOR TIER: {currentQ.evidence.awarded_tier.replace("_", " ").toUpperCase()}
              </span>
              <span className="mono text-[11px] text-[#64748b]">
                {ESTIMATOR_LABELS[currentQ.evidence.estimator] || currentQ.evidence.estimator} ·{" "}
                {fmtInt(currentQ.evidence.n_obs)} obs
              </span>
            </div>

            <h2 className="mt-5 text-[23px] font-semibold leading-snug tracking-tight text-white sm:text-[28px]">
              “{currentQ.statement}”
            </h2>
            <p className="mt-2.5 text-[14px] text-[#94a3b8]">{currentQ.spicy_sub}</p>

            {/* 5 Conviction Buttons */}
            <div className="mt-7 grid grid-cols-1 gap-2.5 sm:grid-cols-5">
              {QUIZ_CHOICES.map((c) => {
                const selected = answers[currentQ.id] === c.value;
                const tone =
                  c.value > 0
                    ? "hover:border-[#10b981] hover:bg-[#10b981]/15"
                    : c.value < 0
                    ? "hover:border-[#ef4444] hover:bg-[#ef4444]/15"
                    : "hover:border-[#94a3b8] hover:bg-white/10";
                const activeTone =
                  c.value > 0
                    ? "border-[#10b981] bg-[#10b981]/20 text-white"
                    : c.value < 0
                    ? "border-[#ef4444] bg-[#ef4444]/20 text-white"
                    : "border-[#94a3b8] bg-white/15 text-white";

                return (
                  <button
                    key={c.value}
                    type="button"
                    onClick={() => selectChoice(c.value)}
                    className={`flex items-center justify-between rounded-md border px-3.5 py-3 text-left transition sm:flex-col sm:items-center sm:justify-center sm:py-4 sm:text-center ${
                      selected
                        ? activeTone
                        : `border-white/15 bg-black/35 text-[#cbd5e1] ${tone}`
                    }`}
                  >
                    <span className="mono text-[11px] text-[#64748b] sm:mb-1.5">[{c.key}]</span>
                    <span className="text-[12.5px] font-semibold leading-tight">{c.label}</span>
                  </button>
                );
              })}
            </div>

            {/* Nav Footer */}
            <div className="mt-7 flex items-center justify-between border-t border-white/10 pt-4 text-[12.5px]">
              <button
                type="button"
                onClick={() => (index > 0 ? setIndex(index - 1) : setStage("intro"))}
                className="mono text-[#94a3b8] hover:text-white"
              >
                ← BACK
              </button>
              <span className="hidden mono text-[11px] text-[#64748b] sm:inline">
                PRESS KEYS 1–5 FOR INSTANT INPUT
              </span>
              {index === data.questions.length - 1 ? (
                <button
                  type="button"
                  onClick={() => setStage("results")}
                  className="mono rounded border border-[#38bdf8] bg-[#38bdf8] px-4 py-1.5 text-[12px] font-bold text-[#090d12]"
                >
                  GRADE MY BELIEFS →
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => setIndex(index + 1)}
                  className="mono text-[#94a3b8] hover:text-white"
                >
                  SKIP →
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* STAGE 3: RESULTS DOSSIER */}
      {stage === "results" && (
        <div className="space-y-8 px-6 py-8 md:px-10 md:py-10">
          {/* Archetype Hero Dossier */}
          <div
            className="rounded-lg border p-6 sm:p-8"
            style={{
              borderColor: `${report.archetype.accent}66`,
              background: `linear-gradient(135deg, ${report.archetype.accentSoft} 0%, rgba(0,0,0,0.45) 70%)`,
            }}
          >
            <div className="flex flex-wrap items-start justify-between gap-6">
              <div className="flex items-start gap-4">
                <ArchetypeEmblem
                  emblem={report.archetype.emblem}
                  accent={report.archetype.accent}
                  size={64}
                />
                <div>
                  <div
                    className="mono text-[11px] font-bold tracking-widest"
                    style={{ color: report.archetype.accent }}
                  >
                    {report.archetype.code}
                  </div>
                  <h1 className="mt-1 text-[28px] font-bold tracking-tight text-white sm:text-[36px]">
                    {report.archetype.title}
                  </h1>
                  <div className="mono mt-1 text-[11.5px] text-[#cbd5e1]">
                    ACCOMPANYING AESTHETIC:{" "}
                    <span style={{ color: report.archetype.secondary }}>
                      {report.archetype.aestheticName}
                    </span>
                  </div>
                </div>
              </div>

              {/* Big Grade & Score Stamp */}
              <div className="flex items-center gap-4 rounded-lg border border-white/15 bg-black/50 px-5 py-3.5">
                <div className="text-right">
                  <div className="mono text-[10.5px] text-[#94a3b8]">EMPIRICAL SCORE</div>
                  <div className="mono text-[30px] font-bold leading-none text-white">
                    {report.empiricalScore}
                    <span className="text-[16px] text-[#64748b]">/100</span>
                  </div>
                  <div
                    className="mono mt-1 text-[10.5px] font-semibold"
                    style={{ color: report.archetype.accent }}
                  >
                    {report.gradeLabel.toUpperCase()}
                  </div>
                </div>
                <div
                  className="mono flex h-16 w-16 items-center justify-center rounded-md border-2 text-[34px] font-extrabold"
                  style={{
                    borderColor: report.archetype.accent,
                    color: report.archetype.accent,
                    backgroundColor: report.archetype.accentSoft,
                  }}
                >
                  {report.grade}
                </div>
              </div>
            </div>

            <p className="mt-5 text-[16px] font-medium text-white">{report.archetype.tagline}</p>
            <p className="mt-2 max-w-3xl text-[14px] leading-relaxed text-[#cbd5e1]">
              {report.archetype.diagnosis}
            </p>

            {/* Telemetry Strip */}
            <div className="mt-6 grid grid-cols-2 gap-3 border-t border-white/12 pt-5 sm:grid-cols-4">
              <div>
                <div className="mono text-[10.5px] text-[#94a3b8]">CONFIRMED BY DATA</div>
                <div className="mono mt-0.5 text-[22px] font-bold text-[#22c55e]">
                  {report.confirmedCount}
                </div>
              </div>
              <div>
                <div className="mono text-[10.5px] text-[#94a3b8]">WRECKED BY DATA</div>
                <div className="mono mt-0.5 text-[22px] font-bold text-[#ef4444]">
                  {report.wreckedCount}
                </div>
              </div>
              <div>
                <div className="mono text-[10.5px] text-[#94a3b8]">CONVICTION INDEX</div>
                <div className="mono mt-0.5 text-[22px] font-bold text-white">
                  {report.convictionPct}%
                </div>
              </div>
              <div>
                <div className="mono text-[10.5px] text-[#94a3b8]">ALL-IN (±2) ACCURACY</div>
                <div className="mono mt-0.5 text-[22px] font-bold text-white">
                  {report.allInHitPct !== null ? `${report.allInHitPct}%` : "—"}
                  {report.hubrisAlert && (
                    <span className="ml-2 rounded bg-[#ef4444]/25 px-1.5 py-0.5 text-[10px] text-[#fca5a5]">
                      HUBRIS
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="mt-6 flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() =>
                  downloadDossierPng(report, data.snapshot_id, data.total_corpus_runs)
                }
                className="mono rounded border px-4 py-2 text-[12px] font-bold text-[#090d12] transition hover:opacity-90"
                style={{
                  backgroundColor: report.archetype.accent,
                  borderColor: report.archetype.accent,
                }}
              >
                ↓ DOWNLOAD DOSSIER PNG
              </button>
              <button
                type="button"
                onClick={copyShareSummary}
                className="mono rounded border border-white/20 bg-white/5 px-4 py-2 text-[12px] font-semibold text-white hover:bg-white/10"
              >
                {copiedText ? "✓ SCORECARD COPIED" : "COPY SHAREABLE RECEIPT"}
              </button>
              <button
                type="button"
                onClick={startQuiz}
                className="mono rounded border border-white/15 px-4 py-2 text-[12px] text-[#94a3b8] hover:text-white"
              >
                ↻ RETAKE STRESS-TEST
              </button>
            </div>
          </div>

          {/* 2D Compass + School Match Grid */}
          <div className="grid gap-6 md:grid-cols-12">
            <div className="flex flex-col items-center rounded-lg border border-white/10 bg-black/35 p-5 md:col-span-5">
              <div className="mono mb-1 w-full flex justify-between text-[10.5px] text-[#94a3b8]">
                <span>YOUR COORDINATES</span>
                <span style={{ color: report.archetype.accent }}>
                  MKT {report.marketAxis > 0 ? `+${report.marketAxis}` : report.marketAxis} · MON{" "}
                  {report.orthodoxyAxis > 0 ? `+${report.orthodoxyAxis}` : report.orthodoxyAxis}
                </span>
              </div>
              <BeliefsCompassSVG
                marketAxis={report.marketAxis}
                orthodoxyAxis={report.orthodoxyAxis}
                accent={report.archetype.accent}
              />
            </div>

            <div className="flex flex-col justify-between rounded-lg border border-white/10 bg-black/35 p-5 md:col-span-7">
              <div>
                <div className="mono text-[11px] font-semibold tracking-wider text-[#94a3b8]">
                  CLOSEST ECONOMIC SCHOOLS (16-SCHOOL MATRIX MATCH)
                </div>
                <div className="mt-4 space-y-3">
                  {report.topSchools.map((sm, idx) => (
                    <Link
                      key={sm.school.school_id}
                      href={`/schools/${sm.school.school_id}/`}
                      className="block rounded border border-white/10 bg-white/[0.03] p-3.5 no-underline transition hover:border-white/30 hover:no-underline"
                    >
                      <div className="flex items-center justify-between gap-3">
                        <div>
                          <span
                            className="mono mr-2 text-[11px] font-bold"
                            style={{ color: idx === 0 ? report.archetype.accent : "#94a3b8" }}
                          >
                            #{idx + 1}
                          </span>
                          <span className="text-[15px] font-semibold text-white">
                            {sm.school.name}
                          </span>
                        </div>
                        <span
                          className="mono text-[15px] font-bold"
                          style={{ color: idx === 0 ? report.archetype.accent : "#e2e8f0" }}
                        >
                          {sm.matchPct}% match
                        </span>
                      </div>
                      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
                        <div
                          className="h-full rounded-full"
                          style={{
                            width: `${sm.matchPct}%`,
                            backgroundColor: idx === 0 ? report.archetype.accent : "#64748b",
                          }}
                        />
                      </div>
                      <div className="mono mt-2 flex flex-wrap justify-between text-[11px] text-[#94a3b8]">
                        <span>
                          IESET v3 Scoreboard Rank #{sm.school.rank ?? "—"} (
                          {fmtPct(sm.school.directional_accuracy)} accuracy)
                        </span>
                        <span>
                          {sm.school.wins}W-{sm.school.losses}L → Audit school
                        </span>
                      </div>
                    </Link>
                  ))}
                </div>
              </div>

              {report.nemesisSchool && (
                <div className="mt-4 flex items-center justify-between rounded border border-[#ef4444]/30 bg-[#ef4444]/10 px-4 py-2.5 text-[12.5px]">
                  <span className="mono text-[11px] text-[#fca5a5]">IDEOLOGICAL NEMESIS:</span>
                  <Link
                    href={`/schools/${report.nemesisSchool.school.school_id}/`}
                    className="font-semibold text-white hover:underline"
                  >
                    {report.nemesisSchool.school.name} ({report.nemesisSchool.matchPct}% match)
                  </Link>
                </div>
              )}
            </div>
          </div>

          {/* Brutal Question-by-Question Empirical Autopsy */}
          <div>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="mono text-[11px] font-semibold tracking-wider text-[#94a3b8]">
                  EMPIRICAL AUTOPSY · CLICK ANY ITEM TO INSPECT FULL REPLICATION RECEIPT
                </div>
                <h2 className="mt-1 text-[20px] font-bold text-white">
                  Where the Data Backed You vs. Where It Wrecked You
                </h2>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {(
                  [
                    ["all", `ALL (${report.autopsy.length})`],
                    ["confirmed", `CONFIRMED (${report.confirmedCount})`],
                    ["wrecked", `WRECKED (${report.wreckedCount})`],
                    ["fence", `FENCE (${report.fenceCount})`],
                  ] as const
                ).map(([k, lbl]) => (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setAutopsyFilter(k)}
                    className={`mono rounded border px-2.5 py-1 text-[11px] ${
                      autopsyFilter === k
                        ? "border-white bg-white font-bold text-[#090d12]"
                        : "border-white/15 bg-black/30 text-[#94a3b8] hover:text-white"
                    }`}
                  >
                    {lbl}
                  </button>
                ))}
              </div>
            </div>

            <div className="mt-4 space-y-2.5">
              {filteredAutopsy.map((item) => {
                const choiceLbl =
                  QUIZ_CHOICES.find((c) => c.value === item.choice)?.short ?? "FENCE-SIT";
                const ev = item.question.evidence;
                const badgeStyle =
                  item.status === "confirmed"
                    ? "border-[#22c55e]/40 bg-[#22c55e]/15 text-[#4ade80]"
                    : item.status === "wrecked"
                    ? "border-[#ef4444]/40 bg-[#ef4444]/15 text-[#f87171]"
                    : "border-white/15 bg-white/5 text-[#94a3b8]";

                return (
                  <div
                    key={item.question.id}
                    className="rounded-lg border border-white/10 bg-black/35 p-4 transition hover:border-white/25"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="max-w-2xl">
                        <div className="flex flex-wrap items-center gap-2 mono text-[10.5px]">
                          <span className={`rounded border px-2 py-0.5 font-bold uppercase ${badgeStyle}`}>
                            {item.status === "confirmed"
                              ? "✓ CONFIRMED"
                              : item.status === "wrecked"
                              ? "✕ WRECKED"
                              : "· FENCE-SAT"}
                          </span>
                          <span className="text-[#94a3b8]">YOUR CALL: {choiceLbl}</span>
                          <span className="text-[#475569]">|</span>
                          <span className="text-[#cbd5e1]">
                            DATA: {item.question.empirical_side.toUpperCase()} ({ev.verdict})
                          </span>
                        </div>

                        <p className="mt-2 text-[14.5px] font-medium text-white">
                          Q{String(item.question.number).padStart(2, "0")}. {item.question.statement}
                        </p>
                        <p className="mt-1 text-[13px] text-[#94a3b8]">{item.quip}</p>
                      </div>

                      <div className="flex flex-col items-end gap-2 text-right">
                        <div className="mono text-[11.5px] text-[#cbd5e1]">
                          β={fmtNum(ev.estimate, 3)} · p={fmtPval(ev.p_value)}
                        </div>
                        <div className="mono text-[10.5px] text-[#64748b]">
                          {ESTIMATOR_LABELS[ev.estimator] || ev.estimator} ·{" "}
                          {ev.awarded_tier.replace("_", " ")}
                        </div>
                        <button
                          type="button"
                          onClick={() =>
                            setInspectTarget({ id: ev.hypothesis_id, topic: ev.topic })
                          }
                          className="mono rounded border border-white/20 bg-white/5 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-white/15"
                        >
                          Inspect Receipt →
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Live Replication Record Inspector Modal */}
      <HypothesisInspectorModal target={inspectTarget} onClose={() => setInspectTarget(null)} />
    </div>
  );
}
