import type { QuizData, QuizQuestionData, QuizSchoolRef } from "./types";

export type QuizChoice = -2 | -1 | 0 | 1 | 2;
export type QuizAnswersMap = Record<string, QuizChoice>;

export const QUIZ_CHOICES: ReadonlyArray<{
  value: QuizChoice;
  key: string;
  label: string;
  short: string;
}> = [
  { value: 2, key: "1", label: "Strongly Agree", short: "STRONGLY AGREE" },
  { value: 1, key: "2", label: "Lean Agree", short: "LEAN AGREE" },
  { value: 0, key: "3", label: "Fence-Sit", short: "FENCE-SIT" },
  { value: -1, key: "4", label: "Lean Disagree", short: "LEAN DISAGREE" },
  { value: -2, key: "5", label: "Strongly Disagree", short: "STRONGLY DISAGREE" },
];

export interface ArchetypeSpec {
  id: string;
  code: string;
  title: string;
  aestheticName: string;
  aestheticTag: string;
  accent: string;
  accentSoft: string;
  secondary: string;
  bgSurface: string;
  tagline: string;
  diagnosis: string;
  emblem: "prism" | "vault" | "radar" | "anvil" | "bolt" | "spiral" | "monolith" | "scales";
}

export const ARCHETYPES: Record<string, ArchetypeSpec> = {
  hayekian_tape_reader: {
    id: "hayekian_tape_reader",
    code: "ARCH-01 // PRICE SIGNAL",
    title: "The Tape-Reading Hayekian",
    aestheticName: "Obsidian Terminal & Bullion Gold",
    aestheticTag: "HIGH SIGNAL · SOUND MONEY · OPEN MARKETS",
    accent: "#f59e0b",
    accentSoft: "rgba(245, 158, 11, 0.14)",
    secondary: "#fde68a",
    bgSurface: "#111318",
    tagline: "Price signals over press releases. You bet on markets and hard constraints—and the data paid out.",
    diagnosis:
      "You treat central planners with open skepticism, respect monetary gravity, and understand that incentives move faster than speeches. Across 4,004 reproduced specifications, your priors track the strongest empirical performers.",
    emblem: "prism",
  },
  freiburg_enforcer: {
    id: "freiburg_enforcer",
    code: "ARCH-02 // CONSTITUTIONAL ORDER",
    title: "The Freiburg Enforcer",
    aestheticName: "Swiss Vault & Signal Emerald",
    aestheticTag: "RULES-BASED · INSTITUTIONAL · DISCIPLINED",
    accent: "#10b981",
    accentSoft: "rgba(16, 185, 129, 0.14)",
    secondary: "#a7f3d0",
    bgSurface: "#0d1514",
    tagline: "Markets need a referee, not a central planner. Boring institutional rules—brutal empirical win rate.",
    diagnosis:
      "Debt brakes, independent central banks, open competition, and legal foundations before shock therapy. You avoided both statist wishcasting and laissez-faire caricature—landing right where Ordoliberalism dominates the scoreboard.",
    emblem: "vault",
  },
  quant_mercenary: {
    id: "quant_mercenary",
    code: "ARCH-03 // ZERO TRIBALISM",
    title: "The Empirical Mercenary",
    aestheticName: "Cold Telemetry & Cyber Cobalt",
    aestheticTag: "DATA-FIRST · HETERODOX · UNCAPTURED",
    accent: "#38bdf8",
    accentSoft: "rgba(56, 189, 248, 0.14)",
    secondary: "#bae6fd",
    bgSurface: "#0c141d",
    tagline: "Zero ideological loyalty, maximum empirical hit rate. You follow the t-stat wherever it stings.",
    diagnosis:
      "You refuse to swallow any party platform whole: you backed market growth AND caught supply-side overclaims AND recognized genuine redistributive and shock-therapy trade-offs. Hard to label, hard to beat.",
    emblem: "radar",
  },
  supply_side_cowboy: {
    id: "supply_side_cowboy",
    code: "ARCH-04 // MAXIMALIST",
    title: "The Supply-Side Cowboy",
    aestheticName: "Chrome & Signal Crimson",
    aestheticTag: "HIGH CONVICTION · DEREGULATE EVERYTHING",
    accent: "#fb7185",
    accentSoft: "rgba(251, 113, 133, 0.14)",
    secondary: "#fecdd3",
    bgSurface: "#171014",
    tagline: "Cut the rate, tear up the rulebook, ask questions never. Mostly right on direction—humbled on dogma.",
    diagnosis:
      "Your pro-market core caught major wins on liberalization, growth, and inflation, but going all-in on every supply-side talking point walked you straight into causal traps like the FDI-surge myth and shock-therapy scarring.",
    emblem: "bolt",
  },
  industrial_hawk: {
    id: "industrial_hawk",
    code: "ARCH-05 // STATECRAFT",
    title: "The Industrial Hawk",
    aestheticName: "Forge Copper & Brushed Steel",
    aestheticTag: "STRATEGIC TRADE · DIRECTED CAPITAL",
    accent: "#fb923c",
    accentSoft: "rgba(251, 146, 60, 0.14)",
    secondary: "#fed7aa",
    bgSurface: "#17120e",
    tagline: "You want national champions and strategic shields. Some instincts survive history—others hit trade data.",
    diagnosis:
      "You distrust pure shock-liberalization and want state leverage behind domestic capacity. Where institutional pacing matters, the data nods; where tariff walls collide with high-tech export competitiveness, the regressions push back.",
    emblem: "anvil",
  },
  deficit_alchemist: {
    id: "deficit_alchemist",
    code: "ARCH-06 // SOVEREIGN PRINTER",
    title: "The Deficit Alchemist",
    aestheticName: "Ultraviolet & Warning Neon",
    aestheticTag: "SOFT MONEY · DEFICIT OPTIMIST",
    accent: "#c084fc",
    accentSoft: "rgba(192, 132, 252, 0.14)",
    secondary: "#e9d5ff",
    bgSurface: "#130f1a",
    tagline: "Bond vigilantes aren't real and the printer has no redline—until 150 years of macrohistory shows up.",
    diagnosis:
      "You brushed off sovereign debt drag, fiscal rules, and monetary inflation. It sounds bold in a seminar room, but across 150 years of JST macrohistory and global CPI panels, monetary gravity remains undefeated.",
    emblem: "spiral",
  },
  five_year_planner: {
    id: "five_year_planner",
    code: "ARCH-07 // COMMAND ROMANTIC",
    title: "The Five-Year Planner",
    aestheticName: "Brutalist Vermilion & Raw Concrete",
    aestheticTag: "ANTI-MARKET · STATE STEERING",
    accent: "#ef4444",
    accentSoft: "rgba(239, 68, 68, 0.15)",
    secondary: "#fecaca",
    bgSurface: "#180f10",
    tagline: "Markets fail, tariffs save, and growth is overrated. High conviction—catastrophic collision with the panel.",
    diagnosis:
      "You bet heavily against market liberalization, trade openness, monetary discipline, and growth-driven poverty reduction. That puts your priors squarely in the bottom quartile of the 16-school empirical scoreboard.",
    emblem: "monolith",
  },
  hedged_committee: {
    id: "hedged_committee",
    code: "ARCH-08 // NO SKIN IN THE GAME",
    title: "The Blue-Ribbon Committee",
    aestheticName: "Tungsten Graphite & Archival Ash",
    aestheticTag: "LOW CONVICTION · MAXIMUM HEDGING",
    accent: "#94a3b8",
    accentSoft: "rgba(148, 163, 184, 0.15)",
    secondary: "#e2e8f0",
    bgSurface: "#12151a",
    tagline: "You hedged almost every contested call into a footnote. Safe on a panel—impossible to falsify.",
    diagnosis:
      "You chose the middle lane on most of the sharpest disagreements in modern economics. Without sticking your neck out on falsifiable claims, you can't lose badly—and you can't learn where your real instincts break.",
    emblem: "scales",
  },
};

export interface QuestionAutopsy {
  question: QuizQuestionData;
  choice: QuizChoice;
  status: "confirmed" | "wrecked" | "fence";
  convictionWeight: number;
  quip: string;
}

export interface SchoolMatchRow {
  school: QuizSchoolRef;
  matchPct: number;
  agreedCount: number;
  comparedCount: number;
}

export interface QuizResultReport {
  empiricalScore: number;
  grade: "S" | "A+" | "A" | "B" | "C" | "D" | "F";
  gradeLabel: string;
  confirmedCount: number;
  wreckedCount: number;
  fenceCount: number;
  convictionPct: number;
  allInCount: number;
  allInHitPct: number | null;
  hubrisAlert: boolean;
  marketAxis: number; // -100 (state) to +100 (free market)
  orthodoxyAxis: number; // -100 (soft money / deficit) to +100 (sound money / fiscal rules)
  archetype: ArchetypeSpec;
  topSchools: SchoolMatchRow[];
  nemesisSchool: SchoolMatchRow | null;
  autopsy: QuestionAutopsy[];
}

export function evaluateQuiz(data: QuizData, answers: QuizAnswersMap): QuizResultReport {
  let earned = 0;
  let possible = 0;
  let confirmedCount = 0;
  let wreckedCount = 0;
  let fenceCount = 0;
  let absSum = 0;
  let allInCount = 0;
  let allInHits = 0;

  let mktNum = 0;
  let mktDen = 0;
  let orthNum = 0;
  let orthDen = 0;

  const autopsy: QuestionAutopsy[] = [];

  for (const q of data.questions) {
    const choice: QuizChoice = answers[q.id] ?? 0;
    absSum += Math.abs(choice);

    const truth = q.empirical_side === "agree" ? 1 : -1;
    let status: "confirmed" | "wrecked" | "fence" = "fence";

    if (choice === 0) {
      fenceCount += 1;
    } else {
      const w = Math.abs(choice);
      possible += w;
      const right = choice * truth > 0;
      if (right) {
        earned += w;
        confirmedCount += 1;
        status = "confirmed";
      } else {
        wreckedCount += 1;
        status = "wrecked";
      }
      if (w === 2) {
        allInCount += 1;
        if (right) allInHits += 1;
      }
    }

    // Economic coordinate mapping
    // For reverse-framed statements (empirical_side === 'disagree' on pro-market truths like Q11, Q13),
    // align axis direction using policy_key + empirical framing cleanly:
    if (q.axis === "market_freedom") {
      // Q11 (tariffs boost hitech) & Q13 (growth is mirage) are framed anti-market so agreeing moves state-ward
      const proMarketAgree =
        q.id === "q11_tariffs_hitech" ||
        q.id === "q13_growth_crushes_poverty" ||
        q.id === "q06_gov_spend_multiplier" ||
        q.id === "q12_state_gini_compression"
          ? -1
          : 1;
      mktNum += choice * proMarketAgree;
      mktDen += 2;
    } else if (q.axis === "monetary_fiscal_orthodoxy") {
      const orthodoxAgree =
        q.id === "q05_debt_brake_rules" ||
        q.id === "q07_debt_150yr_drag" ||
        q.id === "q09_money_printing_inflation"
          ? -1
          : 1;
      orthNum += choice * orthodoxAgree;
      orthDen += 2;
    }

    autopsy.push({
      question: q,
      choice,
      status,
      convictionWeight: Math.abs(choice),
      quip: status === "wrecked" ? q.wrecked_quip : q.confirmed_quip,
    });
  }

  const directionalAnswered = confirmedCount + wreckedCount;
  const empiricalScore = possible > 0 ? Math.round((earned / possible) * 100) : 50;
  const convictionPct = Math.round((absSum / (data.questions.length * 2)) * 100);
  const allInHitPct = allInCount > 0 ? Math.round((allInHits / allInCount) * 100) : null;
  const hubrisAlert = allInCount >= 3 && allInHitPct !== null && allInHitPct < 55;

  const marketAxis = mktDen > 0 ? Math.round((mktNum / mktDen) * 100) : 0;
  const orthodoxyAxis = orthDen > 0 ? Math.round((orthNum / orthDen) * 100) : 0;

  let grade: QuizResultReport["grade"] = "C";
  let gradeLabel = "Mixed Signal";
  if (directionalAnswered < 5) {
    grade = "C";
    gradeLabel = "Unfalsified Hedge";
  } else if (empiricalScore >= 90 && directionalAnswered >= 10) {
    grade = "S";
    gradeLabel = "Empirical Apex";
  } else if (empiricalScore >= 82) {
    grade = "A+";
    gradeLabel = "Data-Hardened";
  } else if (empiricalScore >= 74) {
    grade = "A";
    gradeLabel = "High Signal";
  } else if (empiricalScore >= 64) {
    grade = "B";
    gradeLabel = "Above Coin-Flip";
  } else if (empiricalScore >= 50) {
    grade = "C";
    gradeLabel = "Noisy Priors";
  } else if (empiricalScore >= 36) {
    grade = "D";
    gradeLabel = "Ideology > Data";
  } else {
    grade = "F";
    gradeLabel = "Reality-Optional";
  }

  // Exact school alignment against all 16 schools
  const schoolMatches: SchoolMatchRow[] = data.schools.map((school) => {
    let dot = 0;
    let maxDot = 0;
    let agreed = 0;
    let compared = 0;
    for (const q of data.questions) {
      const choice = answers[q.id] ?? 0;
      if (choice === 0) continue;
      const isAgree = q.agree_schools.includes(school.school_id);
      const isDisagree = q.disagree_schools.includes(school.school_id);
      if (!isAgree && !isDisagree) continue;
      const sSign = isAgree ? 1 : -1;
      compared += 1;
      const w = Math.abs(choice);
      maxDot += w;
      if (choice * sSign > 0) {
        dot += w;
        agreed += 1;
      } else {
        dot -= w;
      }
    }
    const matchPct = maxDot > 0 ? Math.round(((dot / maxDot) * 0.5 + 0.5) * 100) : 50;
    return { school, matchPct, agreedCount: agreed, comparedCount: compared };
  });

  schoolMatches.sort((a, b) => b.matchPct - a.matchPct || b.comparedCount - a.comparedCount);

  // Select edgy archetype & accompanying aesthetic
  let archetype: ArchetypeSpec;
  if (convictionPct < 32 || directionalAnswered < 5) {
    archetype = ARCHETYPES.hedged_committee;
  } else if (empiricalScore >= 72) {
    if (marketAxis >= 28 && orthodoxyAxis >= 18) {
      archetype = ARCHETYPES.hayekian_tape_reader;
    } else if (marketAxis >= -5 && orthodoxyAxis >= 20) {
      archetype = ARCHETYPES.freiburg_enforcer;
    } else {
      archetype = ARCHETYPES.quant_mercenary;
    }
  } else if (empiricalScore >= 50) {
    if (marketAxis >= 22) {
      archetype = ARCHETYPES.supply_side_cowboy;
    } else if (orthodoxyAxis < -12) {
      archetype = ARCHETYPES.deficit_alchemist;
    } else {
      archetype = ARCHETYPES.industrial_hawk;
    }
  } else {
    if (marketAxis <= -22) {
      archetype = ARCHETYPES.five_year_planner;
    } else if (orthodoxyAxis < -10) {
      archetype = ARCHETYPES.deficit_alchemist;
    } else {
      archetype = ARCHETYPES.industrial_hawk;
    }
  }

  return {
    empiricalScore,
    grade,
    gradeLabel,
    confirmedCount,
    wreckedCount,
    fenceCount,
    convictionPct,
    allInCount,
    allInHitPct,
    hubrisAlert,
    marketAxis,
    orthodoxyAxis,
    archetype,
    topSchools: schoolMatches.slice(0, 3),
    nemesisSchool: schoolMatches.length > 0 ? schoolMatches[schoolMatches.length - 1] : null,
    autopsy,
  };
}

// Reference coordinates for notable schools on the 2D compass
export const SCHOOL_COMPASS_PINS: ReadonlyArray<{
  id: string;
  label: string;
  x: number;
  y: number;
}> = [
  { id: "austrian", label: "Austrian", x: 86, y: 88 },
  { id: "chicago_monetarism", label: "Chicago", x: 82, y: 58 },
  { id: "ordoliberal", label: "Ordoliberal", x: 42, y: 84 },
  { id: "new_keynesian", label: "New Keynesian", x: 32, y: 18 },
  { id: "social_democratic", label: "Social Dem", x: -24, y: 28 },
  { id: "developmentalism", label: "Developmentalist", x: -22, y: -18 },
  { id: "mmt", label: "MMT", x: -38, y: -84 },
  { id: "marxian", label: "Marxian", x: -82, y: -42 },
  { id: "degrowth", label: "Degrowth", x: -86, y: -82 },
];
