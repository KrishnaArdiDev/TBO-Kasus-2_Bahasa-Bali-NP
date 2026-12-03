\
import argparse
import csv
import json
import os
from .cnf import cnf_convert
from .cyk import cyk_parse, format_cyk_table
from .grammar import load_grammar
from .patterns import identify_pattern
from .tokenizer import tokenize
from .tree import reconstruct_trees, render_tree_ascii

def validate_sentence(sentence: str, grammar_cnf, show_cyk: bool = False, show_tree: bool = True) -> bool:
    tokens = tokenize(sentence)
    print("=" * 72)
    print(f"Kalimat Input : {sentence}")
    print(f"Token ({len(tokens)})     : {tokens}")
    result = cyk_parse(tokens, grammar_cnf)
    status = "VALID (Diterima CFG NP)" if result.accepted else "TIDAK VALID (Ditolak CFG NP)"
    print(f"Status        : {status}")
    print(f"Diagnostik    : {result.diagnostic}")

    if result.accepted:
        trees = reconstruct_trees(result, grammar_cnf, max_trees=5, restore_cfg_labels=True)
        if trees:
            pat = identify_pattern(trees[0], total_parses=len(trees))
            print(f"Tipe Predikat : {pat.tipe_predikat}")
            print(f"Pola Kalimat  : {pat.pola}")
            print(f"Rentang Fungsi: {pat.format_spans()}")
            print(f"Ambiguitas    : {pat.note}")
            if show_tree:
                print("\nParse Tree (dipetakan kembali ke label CFG asli):")
                print(render_tree_ascii(trees[0]))
    if show_cyk:
        print("\n" + format_cyk_table(result))
    print("=" * 72)
    return result.accepted

def load_sentences_from_file(file_path: str):
    \
    lower = file_path.lower()
    if lower.endswith(".csv"):
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames or []
            col = "kalimat_bali" if "kalimat_bali" in fields else fields[0]
            return [row[col].strip() for row in reader if row.get(col, "").strip()]
    if lower.endswith(".json"):
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                out = []
                for item in data:
                    if isinstance(item, dict) and "kalimat_bali" in item:
                        out.append(str(item["kalimat_bali"]).strip())
                    elif isinstance(item, str) and item.strip():
                        out.append(item.strip())
                return out
    if lower.endswith(".xlsx"):
        import openpyxl
        wb = openpyxl.load_workbook(file_path, read_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        header = [str(h or "").strip().lower() for h in rows[0]]
        col_idx = header.index("kalimat_bali") if "kalimat_bali" in header else 0
        return [str(r[col_idx]).strip() for r in rows[1:] if r[col_idx] is not None and str(r[col_idx]).strip()]
    with open(file_path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]

def validate_file(file_path: str, grammar_cnf, show_cyk: bool = False, show_tree: bool = True) -> None:
    sentences = load_sentences_from_file(file_path)
    valid_count = 0
    for idx, sent in enumerate(sentences, 1):
        print(f"\n[{idx}/{len(sentences)}]")
        if validate_sentence(sent, grammar_cnf, show_cyk=show_cyk, show_tree=show_tree):
            valid_count += 1
    print(
        f"\nRingkasan File '{file_path}': {valid_count}/{len(sentences)} VALID, "
        f"{len(sentences) - valid_count}/{len(sentences)} TIDAK VALID."
    )

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validator Pola Kalimat Bahasa Bali Berpredikat NP (CFG -> CNF -> CYK) - Kelompok 2"
    )
    default_cfg = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "config",
        "cfg_np.json",
    )
    parser.add_argument("--grammar", default=default_cfg, help="Path file konfigurasi CFG JSON")
    parser.add_argument("--sentence", "-s", type=str, help="Validasi satu kalimat lalu keluar")
    parser.add_argument("--file", "-f", type=str, help="Validasi seluruh kalimat dari file .csv, .xlsx, .json, atau .txt")
    parser.add_argument("--show-cyk", action="store_true", help="Tampilkan tabel segitiga CYK X[i,j]")
    parser.add_argument("--no-tree", action="store_true", help="Sembunyikan tampilan parse tree")
    args = parser.parse_args()

    cfg = load_grammar(args.grammar)
    cnf = cnf_convert(cfg)

    if args.file:
        validate_file(args.file, cnf, show_cyk=args.show_cyk, show_tree=not args.no_tree)
        return

    if args.sentence:
        validate_sentence(args.sentence, cnf, show_cyk=args.show_cyk, show_tree=not args.no_tree)
        return

    print("Validator Kalimat Bahasa Bali Berpredikat NP (Kelompok 2 - TBO Kasus 2)")
    print(f"CFG: {len(cfg.rules)} aturan | CNF: {len(cnf.rules)} aturan | Start: {cnf.start_symbol}")
    print("Ketik kalimat Bahasa Bali (atau 'exit' untuk keluar, awali '/cyk ' untuk menampilkan tabel CYK):\n")
    while True:
        try:
            raw = input(">> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSelesai.")
            break
        if not raw or raw.lower() in {"exit", "quit", "keluar"}:
            print("Selesai.")
            break
        show_cyk = args.show_cyk
        if raw.lower().startswith("/cyk "):
            show_cyk = True
            raw = raw[5:].strip()
        validate_sentence(raw, cnf, show_cyk=show_cyk, show_tree=not args.no_tree)

if __name__ == "__main__":
    main()
