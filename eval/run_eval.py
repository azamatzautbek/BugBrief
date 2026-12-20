"""Evaluation of the BugBrief AI feature.

Usage:
    python -m eval.run_eval --analyzer baseline
    python -m eval.run_eval --analyzer claude        # needs ANTHROPIC_API_KEY
    python -m eval.run_eval --analyzer openrouter    # needs OPENROUTER_API_KEY (free model)
    python -m eval.run_eval --compare                # table from saved results

Test set: eval/dataset.jsonl, 18 rough bug descriptions labelled by hand (missing fields, severity,
duplicate group). Metrics:
  * missing-info detection: precision / recall / F1 over (case, field) pairs, plus exact-set match
  * severity: exact accuracy and "within one level" accuracy
  * validity: share of cases where the analyzer returned a valid report
  * questions: average number of follow-up questions, and share of missing fields covered by a question
  * duplicates: precision / recall of the duplicate warning (does not depend on the analyzer)
"""
import argparse
import json
import time
from pathlib import Path

from app.analyzers.base import AnalyzerError
from app.config import get_settings
from app.duplicates import find_duplicates
from app.schemas import REQUIRED_FIELDS, SEVERITY_ORDER

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"


def load_dataset() -> list[dict]:
    with open(ROOT / "dataset.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def get_analyzer(name: str):
    if name == "claude":
        from app.analyzers.claude import ClaudeAnalyzer
        s = get_settings()
        return ClaudeAnalyzer(api_key=s.anthropic_api_key, model=s.model)
    if name == "openrouter":
        from app.analyzers.openrouter import OpenRouterAnalyzer
        s = get_settings()
        return OpenRouterAnalyzer(api_key=s.openrouter_api_key, model=s.openrouter_model)
    from app.analyzers.baseline import BaselineAnalyzer
    return BaselineAnalyzer()


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)}


def eval_duplicates(cases: list[dict], threshold: float) -> dict:
    store: list[tuple[int, str, str]] = []
    tp = fp = fn = 0
    for i, c in enumerate(cases):
        found = find_duplicates(c["description"], store, threshold)
        found_ids = {fid for fid, _, _ in found}
        true_ids = {j for j, prev in enumerate(cases[:i]) if c["dup_group"] and prev["dup_group"] == c["dup_group"]}
        tp += len(found_ids & true_ids)
        fp += len(found_ids - true_ids)
        fn += len(true_ids - found_ids)
        store.append((i, c["id"], c["description"]))
    return {"threshold": threshold, "tp": tp, "fp": fp, "fn": fn, **prf(tp, fp, fn)}


def run(analyzer_name: str) -> dict:
    cases = load_dataset()
    analyzer = get_analyzer(analyzer_name)
    tp = fp = fn = 0
    per_field = {f: [0, 0, 0] for f in REQUIRED_FIELDS}
    exact = sev_ok = sev_near = valid = 0
    questions = covered = total_missing_pred = 0
    latencies, rows = [], []
    for i, c in enumerate(cases):
        if analyzer_name == "openrouter" and i:
            time.sleep(3.5)  # free models: max 20 requests per minute
        t0 = time.perf_counter()
        try:
            rep = analyzer.analyze(c["description"])
        except AnalyzerError as e:
            print(f"  {c['id']}: ERROR {str(e)[:160]}")
            rows.append({"id": c["id"], "error": str(e)})
            fn += len(c["missing"])
            if valid == 0 and len(rows) >= 3:
                raise SystemExit("\nThe first 3 cases all failed, stopping to save the free daily quota.\n"
                                 "Check the key / OPENROUTER_MODEL and try again. Nothing was saved.")
            continue
        latencies.append(time.perf_counter() - t0)
        valid += 1
        print(f"  {c['id']}: ok ({getattr(analyzer, 'model', analyzer_name)}, {latencies[-1]:.1f}s)")
        RESULTS.mkdir(exist_ok=True)  # keep progress if the run is interrupted
        (RESULTS / f"{analyzer_name}.partial.json").write_text(
            json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
        pred, gold = set(rep.missing_info), set(c["missing"])
        tp += len(pred & gold); fp += len(pred - gold); fn += len(gold - pred)
        for f in REQUIRED_FIELDS:
            per_field[f][0] += f in pred and f in gold
            per_field[f][1] += f in pred and f not in gold
            per_field[f][2] += f in gold and f not in pred
        exact += pred == gold
        sev_ok += rep.severity == c["severity"]
        sev_near += abs(SEVERITY_ORDER.index(rep.severity) - SEVERITY_ORDER.index(c["severity"])) <= 1
        questions += len(rep.follow_up_questions)
        total_missing_pred += len(pred)
        covered += min(len(rep.follow_up_questions), len(pred))
        rows.append({"id": c["id"], "answered_by": getattr(analyzer, "last_model", None) or analyzer_name,
                     "requested_model": getattr(analyzer, "model", None),
                     "pred_missing": sorted(pred), "gold_missing": sorted(gold),
                     "pred_severity": rep.severity, "gold_severity": c["severity"],
                     "title": rep.title, "questions": rep.follow_up_questions})
    n = len(cases)
    result = {
        "analyzer": analyzer_name,
        "model": {"claude": get_settings().model,
                  "openrouter": get_settings().openrouter_model}.get(analyzer_name),
        "cases": n,
        "valid_rate": round(valid / n, 3),
        "missing_info": {**prf(tp, fp, fn), "exact_set_match": round(exact / n, 3)},
        "missing_info_per_field": {f: prf(*v) for f, v in per_field.items()},
        "severity": {"accuracy": round(sev_ok / n, 3), "within_one_level": round(sev_near / n, 3)},
        "questions": {"avg_per_report": round(questions / max(valid, 1), 2),
                      "missing_fields_with_question": round(covered / total_missing_pred, 3) if total_missing_pred else None},
        "avg_latency_s": round(sum(latencies) / len(latencies), 3) if latencies else None,
        "answered_by": sorted({r.get("answered_by") for r in rows if "error" not in r} - {None}),
        "json_as_text_fallbacks": getattr(analyzer, "text_fallbacks", 0),
        "errors": [r for r in rows if "error" in r],
        "duplicates": eval_duplicates(cases, get_settings().duplicate_threshold),
        "rows": rows,
    }
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{analyzer_name}.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def summary_line(r: dict) -> list[str]:
    m, s = r["missing_info"], r["severity"]
    return [r["analyzer"], str(r["valid_rate"]), str(m["precision"]), str(m["recall"]), str(m["f1"]),
            str(m["exact_set_match"]), str(s["accuracy"]), str(s["within_one_level"])]


def compare() -> str:
    header = ["analyzer", "valid", "missing P", "missing R", "missing F1", "exact set", "severity acc", "severity ±1"]
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for name in ["baseline", "openrouter", "claude"]:
        p = RESULTS / f"{name}.json"
        if p.exists():
            lines.append("| " + " | ".join(summary_line(json.loads(p.read_text(encoding="utf-8")))) + " |")
        elif name != "claude":
            lines.append(f"| {name} | not run yet |" + " |" * (len(header) - 2))
    table = "\n".join(lines)
    fair = fair_comparison()
    if fair:
        table += "\n\n" + fair
    (RESULTS / "summary.md").write_text(table + "\n", encoding="utf-8")
    return table


def _row_stats(rows: list[dict], ids: set[str]) -> list[str]:
    tp = fp = fn = exact = sev = n = 0
    for r in rows:
        if r["id"] not in ids or "error" in r:
            continue
        n += 1
        p, g = set(r["pred_missing"]), set(r["gold_missing"])
        tp += len(p & g); fp += len(p - g); fn += len(g - p)
        exact += p == g
        sev += r["pred_severity"] == r["gold_severity"]
    m = prf(tp, fp, fn)
    return [str(n), str(m["precision"]), str(m["recall"]), str(m["f1"]), str(round(exact / n, 3)), str(round(sev / n, 3))]


def fair_comparison() -> str:
    """Compare analyzers only on the cases where every LLM analyzer returned a valid report."""
    loaded = {n: json.loads((RESULTS / f"{n}.json").read_text(encoding="utf-8"))
              for n in ["baseline", "openrouter", "claude"] if (RESULTS / f"{n}.json").exists()}
    llms = [n for n in loaded if n != "baseline"]
    if not llms:
        return ""
    ids = set.intersection(*[{r["id"] for r in loaded[n]["rows"] if "error" not in r} for n in llms])
    header = ["analyzer", "cases", "missing P", "missing R", "missing F1", "exact set", "severity acc"]
    lines = [f"Same {len(ids)} cases where the LLM returned a valid report:", "",
             "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for n, r in loaded.items():
        lines.append("| " + " | ".join([n] + _row_stats(r["rows"], ids)) + " |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analyzer", choices=["baseline", "openrouter", "claude"], default="baseline")
    ap.add_argument("--compare", action="store_true")
    a = ap.parse_args()
    if not a.compare:
        r = run(a.analyzer)
        print(json.dumps({k: v for k, v in r.items() if k != "rows"}, indent=2))
    print("\n" + compare())


if __name__ == "__main__":
    main()
