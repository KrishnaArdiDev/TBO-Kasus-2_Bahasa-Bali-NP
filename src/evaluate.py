\
import csv
import json
import os
import platform
import statistics
import sys
import time
from typing import Dict, List, Tuple

from .cnf import cnf_convert, is_valid_cnf
from .cyk import cyk_parse, export_cyk_rows, format_cyk_table
from .grammar import load_grammar
from .patterns import identify_pattern
from .tokenizer import tokenize
from .tree import reconstruct_trees, render_tree_ascii, render_tree_png

def compute_metrics(tp: int, fp: int, tn: int, fn: int) -> Dict:
    total = tp + fp + tn + fn
    acc = (tp + tn) / total if total else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) else 0.0
    return {
        "TP": tp,
        "FP": fp,
        "TN": tn,
        "FN": fn,
        "total": total,
        "accuracy": round(acc, 4),
        "accuracy_frac": f"{tp + tn}/{total}",
        "precision": round(prec, 4),
        "precision_frac": f"{tp}/{tp + fp}",
        "recall": round(rec, 4),
        "recall_frac": f"{tp}/{tp + fn}",
        "f1": round(f1, 4),
    }

def run_evaluation(
    grammar_path: str,
    dataset_csv: str,
    out_dir: str,
    prefix: str = "eval50",
    benchmark_repeats: int = 25,
) -> Dict:
    os.makedirs(out_dir, exist_ok=True)
    trees_dir = os.path.join(out_dir, f"{prefix}_parse_trees")
    os.makedirs(trees_dir, exist_ok=True)

    cfg = load_grammar(grammar_path)
    cnf = cnf_convert(cfg)
    cnf_ok, cnf_violations = is_valid_cnf(cnf)

    with open(dataset_csv, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    predictions: List[Dict] = []
    tp = fp = tn = fn = 0
    tp_pattern_match = 0
    tp_pred_match = 0
    ambiguous_cases: List[Dict] = []
    errors_list: List[Dict] = []
    tree_inspections: List[Dict] = []
    runtime_by_len: Dict[int, List[float]] = {}

    for row in rows:
        sid = row["id"]
        sent = row["kalimat_bali"]
        gold_valid = int(row["gold_valid"])
        gold_pola = row.get("gold_pola", "-").strip()
        tokens = tokenize(sent)

        times_ms: List[float] = []
        res = None
        for _ in range(benchmark_repeats):
            t0 = time.perf_counter()
            res = cyk_parse(tokens, cnf)
            t1 = time.perf_counter()
            times_ms.append((t1 - t0) * 1000.0)
        mean_ms = statistics.mean(times_ms)
        runtime_by_len.setdefault(len(tokens), []).append(mean_ms)

        assert res is not None
        pred_valid = 1 if res.accepted else 0

        pred_pola = "-"
        pred_tipe = "-"
        spans_str = "-"
        num_parses = 0
        bracket = "-"
        ascii_tree = ""

        if res.accepted:
            trees = reconstruct_trees(res, cnf, max_trees=10, restore_cfg_labels=True)
            num_parses = len(trees)
            if trees:
                pat = identify_pattern(trees[0], total_parses=num_parses)
                pred_pola = pat.pola
                pred_tipe = pat.tipe_predikat
                spans_str = pat.format_spans()
                bracket = trees[0].to_bracket()
                ascii_tree = render_tree_ascii(trees[0])
                if pat.is_ambiguous:
                    ambiguous_cases.append({
                        "id": sid,
                        "kalimat_bali": sent,
                        "num_parses": num_parses,
                        "brackets": [t.to_bracket() for t in trees],
                    })

        if gold_valid == 1 and pred_valid == 1:
            cm_label = "TP"
            tp += 1
            if pred_pola == gold_pola:
                tp_pattern_match += 1
            if pred_tipe == "NP":
                tp_pred_match += 1

            if len(tree_inspections) < 12:
                png_path = os.path.join(trees_dir, f"{sid}_tree.png")
                render_tree_png(trees[0], png_path, title=f"{sid}: {sent} ({pred_pola})")
                tree_inspections.append({
                    "id": sid,
                    "kalimat_bali": sent,
                    "gold_pola": gold_pola,
                    "pred_pola": pred_pola,
                    "pred_tipe": pred_tipe,
                    "spans": spans_str,
                    "yield_match": trees[0].yield_tokens() == tokens,
                    "num_parses": num_parses,
                    "ascii_tree": ascii_tree,
                    "png_file": os.path.basename(png_path),
                })
        elif gold_valid == 0 and pred_valid == 1:
            cm_label = "FP"
            fp += 1
            errors_list.append({
                "id": sid,
                "kalimat_bali": sent,
                "gold_valid": gold_valid,
                "pred_valid": pred_valid,
                "kategori_uji": row.get("kategori_uji", ""),
                "pred_pola": pred_pola,
                "spans": spans_str,
                "diagnostic": res.diagnostic,
                "alasan_gold": row.get("alasan_label", ""),
            })
        elif gold_valid == 0 and pred_valid == 0:
            cm_label = "TN"
            tn += 1
        else:
            cm_label = "FN"
            fn += 1
            errors_list.append({
                "id": sid,
                "kalimat_bali": sent,
                "gold_valid": gold_valid,
                "pred_valid": pred_valid,
                "kategori_uji": row.get("kategori_uji", ""),
                "pred_pola": "-",
                "spans": "-",
                "diagnostic": res.diagnostic,
                "alasan_gold": row.get("alasan_label", ""),
            })

        predictions.append({
            "id": sid,
            "kalimat_bali": sent,
            "num_tokens": len(tokens),
            "gold_valid": gold_valid,
            "pred_valid": pred_valid,
            "cm_label": cm_label,
            "gold_pola": gold_pola,
            "pred_pola": pred_pola,
            "pred_tipe": pred_tipe,
            "pola_match": (pred_pola == gold_pola) if cm_label == "TP" else "-",
            "num_parses": num_parses,
            "spans": spans_str,
            "diagnostic": res.diagnostic,
            "mean_ms": round(mean_ms, 4),
            "kategori_uji": row.get("kategori_uji", ""),
            "status_negatif": row.get("status_negatif", "-"),
        })

    metrics = compute_metrics(tp, fp, tn, fn)
    metrics["tp_pattern_accuracy"] = round(tp_pattern_match / tp, 4) if tp else 0.0
    metrics["tp_pattern_frac"] = f"{tp_pattern_match}/{tp}"
    metrics["tp_pred_accuracy"] = round(tp_pred_match / tp, 4) if tp else 0.0
    metrics["tp_pred_frac"] = f"{tp_pred_match}/{tp}"
    metrics["cnf_valid"] = cnf_ok
    metrics["cnf_violations"] = cnf_violations
    metrics["cfg_rules_count"] = len(cfg.rules)
    metrics["cfg_syntax_rules_count"] = sum(1 for r in cfg.rules if not r.is_terminal)
    metrics["cfg_lexicon_rules_count"] = sum(1 for r in cfg.rules if r.is_terminal)
    metrics["cnf_rules_count"] = len(cnf.rules)
    metrics["cnf_binary_rules_count"] = sum(1 for r in cnf.rules if not r.is_terminal)
    metrics["cnf_terminal_rules_count"] = sum(1 for r in cnf.rules if r.is_terminal)

    runtime_summary = []
    for n_tok in sorted(runtime_by_len.keys()):
        vals = runtime_by_len[n_tok]
        runtime_summary.append({
            "token_length": n_tok,
            "num_sentences": len(vals),
            "mean_ms": round(statistics.mean(vals), 4),
            "median_ms": round(statistics.median(vals), 4),
            "min_ms": round(min(vals), 4),
            "max_ms": round(max(vals), 4),
        })

    plot_runtime(runtime_summary, os.path.join(out_dir, f"{prefix}_runtime_chart.png"))

    sample_valid = "I Meme dagang di peken."
    sample_invalid = "Guru I Bapa."
    cyk_valid_res = cyk_parse(tokenize(sample_valid), cnf)
    cyk_invalid_res = cyk_parse(tokenize(sample_invalid), cnf)

    cyk_samples = {
        "valid": {
            "kalimat": sample_valid,
            "tokens": cyk_valid_res.tokens,
            "accepted": cyk_valid_res.accepted,
            "diagnostic": cyk_valid_res.diagnostic,
            "formatted_table": format_cyk_table(cyk_valid_res),
            "rows": export_cyk_rows(cyk_valid_res),
        },
        "invalid": {
            "kalimat": sample_invalid,
            "tokens": cyk_invalid_res.tokens,
            "accepted": cyk_invalid_res.accepted,
            "diagnostic": cyk_invalid_res.diagnostic,
            "formatted_table": format_cyk_table(cyk_invalid_res),
            "rows": export_cyk_rows(cyk_invalid_res),
        },
    }

    pred_csv = os.path.join(out_dir, f"{prefix}_predictions.csv")
    with open(pred_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(predictions[0].keys()))
        w.writeheader()
        w.writerows(predictions)

    summary_payload = {
        "environment": {
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "processor": platform.processor() or platform.machine(),
            "benchmark_repeats": benchmark_repeats,
        },
        "metrics": metrics,
        "runtime_by_token_length": runtime_summary,
        "errors": errors_list,
        "ambiguous_cases": ambiguous_cases,
        "tree_inspections": tree_inspections,
        "cyk_samples": cyk_samples,
        "cnf_transform_summary": {
            "epsilon_removed": cnf.metadata.epsilon_removed,
            "unit_removed_count": len(cnf.metadata.unit_removed),
            "unit_removed": [f"{a} -> {b}" for a, b in cnf.metadata.unit_removed],
            "non_productive_removed": cnf.metadata.non_productive_removed,
            "unreachable_removed": cnf.metadata.unreachable_removed,
            "binarization_aux": {
                k: {"from_rule": v["from_rule"], "represents": list(v["represents"])}
                for k, v in cnf.metadata.binarization_map.items()
            },
            "transform_log": cnf.metadata.transform_log,
        },
    }

    with open(os.path.join(out_dir, f"{prefix}_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary_payload, f, ensure_ascii=False, indent=2)

    return summary_payload

def plot_runtime(runtime_summary: List[Dict], out_path: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    xs = [r["token_length"] for r in runtime_summary]
    means = [r["mean_ms"] for r in runtime_summary]
    medians = [r["median_ms"] for r in runtime_summary]
    counts = [r["num_sentences"] for r in runtime_summary]

    plt.rcParams["font.family"] = "serif"
    fig, ax = plt.subplots(figsize=(7.5, 4.3), dpi=180)
    ax.plot(xs, means, marker="o", linewidth=1.8, color="#000000", label="Mean (ms)")
    ax.plot(xs, medians, marker="s", linewidth=1.5, linestyle="--", color="#000000", markerfacecolor="#FFFFFF", label="Median (ms)")
    for x, m, c in zip(xs, means, counts):
        ax.annotate(f"n={c}", (x, m), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9, color="#000000")

    ax.set_title("Waktu Proses Algoritma CYK terhadap Panjang Input (Token)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Panjang Kalimat (jumlah token)")
    ax.set_ylabel("Waktu Proses (milidetik)")
    ax.set_xticks(xs)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend()
    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)

if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg_path = os.path.join(base, "config", "cfg_np.json")
    eval_csv = os.path.join(base, "data", "dataset_eval_50.csv")
    out_dir = os.path.join(base, "outputs")
    s50 = run_evaluation(cfg_path, eval_csv, out_dir, prefix="eval50")

    print("=== RINGKASAN EVALUASI 50 KALIMAT UNIK ===")
    print(json.dumps(s50["metrics"], indent=2))
    print(f"Kesalahan (FP/FN): {len(s50['errors'])}")
    for e in s50["errors"]:
        print("  -", e["id"], e["kalimat_bali"], "-> gold:", e["gold_valid"], "pred:", e["pred_valid"], "|", e["diagnostic"])
