export interface PillarMeta {
  id: string;
  label: string;
  short: string;
  description: string;
}

export interface SiteSummary {
  schema: string;
  generated_utc: string;
  engine_version: string;
  snapshot_id: string;
  total_runs: number;
  valid_graded_runs: number;
  pass_rate: number;
  total_compute_ms: number;
  verdict_counts: Record<string, number>;
  tier_counts: Record<string, number>;
  estimator_counts: Record<string, number>;
  by_topic: Record<string, Record<string, number>>;
  by_estimator: Record<string, Record<string, number>>;
  coverage_balance: {
    n_schools: number;
    min_families: number;
    median_families: number;
    max_families: number;
    min_high_tier_families: number;
    scoreboard_eligible_specs: number;
    excluded_consensus_specs: number;
    multi_estimator_families: number;
    two_spec_sign_agreement: number;
    two_spec_sign_conflict: number;
    two_spec_agreement_pct: number | null;
    ranked_schools: number;
    total_schools: number;
    min_ranked_decisive: number;
    min_ranked_pillars: number;
  };
  lake: {
    n_series: number;
    total_obs: number;
    n_publishers: number;
    earliest_year: number | null;
    latest_year: number | null;
  };
  reproduction: {
    exact_match: boolean;
    checked: number;
    matched: number;
    mismatch_count: number;
    atol: number;
    elapsed_seconds: number | null;
    verified_utc: string | null;
  };
}

export interface SchoolFamilyAudit {
  family_id: string;
  topic: string;
  pillar: string;
  outcome: "win" | "loss" | "mixed" | "null" | "invalid";
  high_tier_outcome: "win" | "loss" | "mixed" | "null" | null;
  n_specs: number;
  representative_hypothesis_id: string;
  claim: string;
  estimator: string;
  verdict: string;
  awarded_tier: string;
  estimate: number | null;
  std_error: number | null;
  p_value: number | null;
  n_obs: number | null;
  n_entities: number | null;
  expected_verdict: string;
}

export interface SchoolScoreRow {
  rank: number | null;
  school_id: string;
  name: string;
  short_name: string;
  family: string;
  origin_year: number | null;
  spectrum_x: number | null;
  proponents: string[];
  key_texts: string[];
  steelman: string;
  ranked: boolean;
  unique_families: number;
  pillars_covered: number;
  pillar_counts: Record<string, number>;
  wins: number;
  losses: number;
  null: number;
  mixed: number;
  invalid_families: number;
  decisive: number;
  net_score: number;
  directional_accuracy: number;
  accuracy_ci95: [number, number];
  high_tier_families: number;
  high_tier_wins: number;
  high_tier_losses: number;
  high_tier_null_mixed: number;
  high_tier_net: number;
  high_tier_accuracy: number | null;
  spec_wins: number;
  spec_losses: number;
  spec_null: number;
  spec_invalid: number;
  families: SchoolFamilyAudit[];
}

export interface ScoreboardData {
  schema: string;
  snapshot_id: string;
  engine_version: string;
  min_ranked_decisive: number;
  min_ranked_pillars: number;
  pillars: PillarMeta[];
  schools: SchoolScoreRow[];
}

export interface PolicyMatrixRow {
  policy_key: string;
  label: string;
  pillar: string;
  description: string;
  contested: boolean;
  supported_schools: string[];
  refuted_schools: string[];
  empirical: {
    total_specs: number;
    unique_families: number;
    supported: number;
    refuted: number;
    null: number;
    invalid: number;
    causal_qe: number;
    sample_hypothesis_ids: string[];
  };
}

export interface PolicyMatrixData {
  schema: string;
  snapshot_id: string;
  pillars: PillarMeta[];
  school_order: string[];
  school_names: Record<string, string>;
  policies: PolicyMatrixRow[];
}

export interface HypothesisIndexItem {
  id: string;
  family_id: string;
  topic: string;
  pillar: string;
  estimator: string;
  claim: string;
  verdict: string;
  awarded_tier: string;
  scoreboard_eligible: boolean;
  estimate: number | null;
  std_error: number | null;
  p_value: number | null;
  n_obs: number | null;
  n_entities: number | null;
  n_periods: number | null;
  n_schools: number;
  tags: string[];
}

export interface DiagnosticGate {
  name: string;
  passed: boolean;
  value: number | string | null;
  threshold: string;
  detail: string;
}

export interface HypothesisDetail {
  hypothesis_id: string;
  family_id: string;
  topic: string;
  pillar: string;
  claim: string;
  tags: string[];
  scoreboard_eligible: boolean;
  policy_keys: string[];
  run_id: string;
  spec_sha256: string;
  snapshot_id: string;
  engine_version: string;
  verdict: string;
  awarded_tier: string;
  claimed_tier: string;
  verdict_reason: string;
  estimate: number | null;
  std_error: number | null;
  p_value: number | null;
  ci_low: number | null;
  ci_high: number | null;
  n_obs: number | null;
  n_entities: number | null;
  n_periods: number | null;
  elapsed_ms: number;
  error: string | null;
  gates: DiagnosticGate[];
  design: {
    estimator: string;
    params: Record<string, unknown>;
  };
  sample: {
    entities: string[];
    exclude_entities: string[];
    start_year: number;
    end_year: number;
    frequency: string;
    min_obs: number;
    min_entities: number;
  };
  decision_rule: {
    expected_direction: string;
    min_abs_effect: number;
    alpha: number;
    min_pretrend_p: number;
    min_first_stage_f: number;
  };
  variables: {
    name: string;
    role: string;
    series_id: string;
    transform: string;
    data_sha256: string | null;
  }[];
  school_predictions: {
    school_id: string;
    expected_verdict: string;
    polarity: string;
    outcome: string;
  }[];
  reproduce_cmd: string;
}

export interface CatalogPublisher {
  publisher: string;
  n_series: number;
  total_obs: number;
  earliest_year: number | null;
  latest_year: number | null;
}

export interface CatalogSeries {
  series_id: string;
  publisher: string;
  n_entities: number;
  n_obs: number;
  min_year: number | null;
  max_year: number | null;
  data_sha256: string;
}

export interface CatalogData {
  schema: string;
  snapshot_id: string;
  total_series: number;
  total_obs: number;
  n_publishers: number;
  earliest_year: number | null;
  latest_year: number | null;
  publishers: CatalogPublisher[];
  series: CatalogSeries[];
}

export interface QuizQuestionEvidence {
  hypothesis_id: string;
  topic: string;
  claim: string;
  estimator: string;
  verdict: string;
  awarded_tier: string;
  estimate: number | null;
  std_error: number | null;
  p_value: number | null;
  n_obs: number | null;
  n_entities: number | null;
  run_id: string;
  spec_sha256: string;
}

export interface QuizQuestionData {
  number: number;
  id: string;
  pillar: string;
  axis: "market_freedom" | "monetary_fiscal_orthodoxy" | "institutional_gradualism";
  axis_sign: 1 | -1;
  tag: string;
  statement: string;
  spicy_sub: string;
  empirical_side: "agree" | "disagree" | "contested";
  confirmed_quip: string;
  wrecked_quip: string;
  agree_schools: string[];
  disagree_schools: string[];
  evidence: QuizQuestionEvidence;
}

export interface QuizSchoolRef {
  school_id: string;
  name: string;
  short_name: string;
  rank: number | null;
  directional_accuracy: number;
  wins: number;
  losses: number;
  net_score: number;
  spectrum_x: number | null;
}

export interface QuizData {
  schema: string;
  snapshot_id: string;
  engine_version: string;
  total_corpus_runs: number;
  questions: QuizQuestionData[];
  schools: QuizSchoolRef[];
}
