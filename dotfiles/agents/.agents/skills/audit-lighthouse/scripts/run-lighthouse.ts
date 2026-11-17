#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { mkdirSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parseArgs } from "node:util";

const LIGHTHOUSE_PACKAGE = "lighthouse@13.6.0";
const CATEGORY_IDS = ["performance", "accessibility", "best-practices", "seo"];
const SCORED_DISPLAY_MODES = ["binary", "numeric", "metricSavings"];
const PASSING_AUDIT_SCORE = 0.9;
const MAX_EXAMPLES = 3;

type AuditRef = { id: string; weight: number; group?: string };
type AuditItem = {
  node?: { selector?: string };
  url?: string;
  items?: AuditItem[];
};
type Audit = {
  title: string;
  score: number | null;
  scoreDisplayMode: string;
  displayValue?: string;
  details?: { items?: AuditItem[] };
};
type Report = {
  categories: Record<string, { score: number | null; auditRefs: AuditRef[] }>;
  audits: Record<string, Audit>;
};

const { values } = parseArgs({
  options: {
    url: { type: "string", multiple: true, default: [] },
    "form-factor": { type: "string", default: "both" },
    runs: { type: "string", default: "3" },
    out: {
      type: "string",
      default: join(tmpdir(), `lighthouse-${Date.now()}`),
    },
  },
});

function runLighthouse(
  url: string,
  formFactor: string,
  reportPath: string,
): Report {
  const presetArgs = formFactor === "desktop" ? ["--preset=desktop"] : [];
  const result = spawnSync(
    "npx",
    [
      "--yes",
      LIGHTHOUSE_PACKAGE,
      url,
      "--quiet",
      "--output=json",
      `--output-path=${reportPath}`,
      "--chrome-flags=--headless=new",
      ...presetArgs,
    ],
    { encoding: "utf8" },
  );
  if (result.status !== 0) {
    throw new Error(
      `lighthouse failed for ${url} (${formFactor}):\n${result.stderr}`,
    );
  }
  return JSON.parse(readFileSync(reportPath, "utf8"));
}

function toPercent(score: number | null): number | null {
  return score === null ? null : Math.round(score * 100);
}

function pickMedianRun(reports: Report[]): Report {
  const sorted = [...reports].sort(
    (a, b) =>
      (a.categories.performance.score ?? 0) -
      (b.categories.performance.score ?? 0),
  );
  return sorted[Math.floor(sorted.length / 2)];
}

function listExamples(audit: Audit): string[] {
  const items = (audit.details?.items ?? []).flatMap(
    (item) => item.items ?? [item],
  );
  const examples = items
    .map((item) => item.node?.selector ?? item.url)
    .filter((example): example is string => Boolean(example));
  return [...new Set(examples)].slice(0, MAX_EXAMPLES);
}

function isFailing(audit: Audit, auditRef: AuditRef): boolean {
  const isScored = SCORED_DISPLAY_MODES.includes(audit.scoreDisplayMode);
  const isBelowPassing =
    audit.score !== null && audit.score < PASSING_AUDIT_SCORE;
  return auditRef.group !== "metrics" && isScored && isBelowPassing;
}

function listFailingAudits(report: Report, categoryId: string) {
  return report.categories[categoryId].auditRefs
    .filter((auditRef) => isFailing(report.audits[auditRef.id], auditRef))
    .sort((a, b) => b.weight - a.weight)
    .map(({ id, weight }) => {
      const audit = report.audits[id];
      return {
        id,
        title: audit.title,
        score: toPercent(audit.score),
        weight,
        displayValue: audit.displayValue,
        examples: listExamples(audit),
      };
    });
}

function auditPage(url: string, formFactor: string) {
  const pageSlug = new URL(url).pathname.replace(/[^a-z0-9]+/gi, "-");
  const reports = Array.from({ length: Number(values.runs) }, (_, index) =>
    runLighthouse(
      url,
      formFactor,
      join(values.out, `page${pageSlug}${formFactor}-${index + 1}.json`),
    ),
  );
  const medianRun = pickMedianRun(reports);
  return {
    url,
    formFactor,
    performanceRuns: reports.map((report) =>
      toPercent(report.categories.performance.score),
    ),
    scores: Object.fromEntries(
      CATEGORY_IDS.map((id) => [id, toPercent(medianRun.categories[id].score)]),
    ),
    failingAudits: Object.fromEntries(
      CATEGORY_IDS.map((id) => [id, listFailingAudits(medianRun, id)]),
    ),
  };
}

if (values.url.length === 0) throw new Error("pass at least one --url");
const formFactors =
  values["form-factor"] === "both"
    ? ["mobile", "desktop"]
    : [values["form-factor"]];
mkdirSync(values.out, { recursive: true });
const results = values.url.flatMap((url) =>
  formFactors.map((formFactor) => auditPage(url, formFactor)),
);
console.log(JSON.stringify({ reports: values.out, results }, null, 2));
