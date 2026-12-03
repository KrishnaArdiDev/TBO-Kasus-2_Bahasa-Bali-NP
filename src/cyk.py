\
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple
from .cnf import CNFGrammar

@dataclass(frozen=True)
class Backpointer:
    \
    lhs: str
    is_terminal: bool
    token: str = ""
    split_k: int = -1
    left_sym: str = ""
    right_sym: str = ""

@dataclass
class CYKResult:
    tokens: List[str]
    accepted: bool
    chart: Dict[Tuple[int, int], Set[str]]
    backpointers: Dict[Tuple[int, int, str], List[Backpointer]]
    diagnostic: str
    oov_tokens: List[str] = field(default_factory=list)

def cyk_parse(tokens: List[str], grammar_cnf: CNFGrammar) -> CYKResult:
    \
\
\
\
\
\
\
    n = len(tokens)
    chart: Dict[Tuple[int, int], Set[str]] = {}
    backpointers: Dict[Tuple[int, int, str], List[Backpointer]] = {}

    if n == 0:
        return CYKResult(
            tokens=[],
            accepted=False,
            chart=chart,
            backpointers=backpointers,
            diagnostic="Input kosong setelah normalisasi dan tokenisasi.",
            oov_tokens=[],
        )

    oov_tokens: List[str] = []

    for i in range(1, n + 1):
        for j in range(i, n + 1):
            chart[(i, j)] = set()

    for i in range(1, n + 1):
        tok = tokens[i - 1]
        lhs_list = grammar_cnf.terminal_rules.get(tok, [])
        if not lhs_list:
            oov_tokens.append(tok)
        for lhs in lhs_list:
            chart[(i, i)].add(lhs)
            bp = Backpointer(lhs=lhs, is_terminal=True, token=tok)
            backpointers.setdefault((i, i, lhs), []).append(bp)

    for length in range(2, n + 1):
        for i in range(1, n - length + 2):
            j = i + length - 1
            for k in range(i, j):
                left_set = chart[(i, k)]
                right_set = chart[(k + 1, j)]
                if not left_set or not right_set:
                    continue
                for b in left_set:
                    for c in right_set:
                        for a in grammar_cnf.binary_rules.get((b, c), []):
                            chart[(i, j)].add(a)
                            bp = Backpointer(
                                lhs=a,
                                is_terminal=False,
                                split_k=k,
                                left_sym=b,
                                right_sym=c,
                            )
                            key = (i, j, a)
                            if bp not in backpointers.setdefault(key, []):
                                backpointers[key].append(bp)

    start = grammar_cnf.start_symbol
    accepted = start in chart[(1, n)]

    if accepted:
        diagnostic = f"VALID: simbol awal '{start}' ditemukan pada sel puncak X[1,{n}]."
    elif oov_tokens:
        unique_oov = list(dict.fromkeys(oov_tokens))
        diagnostic = (
            f"TIDAK VALID menurut grammar: ditemukan token di luar leksikon (OOV): "
            f"{', '.join(unique_oov)}, simbol awal '{start}' tidak terbentuk pada X[1,{n}]."
        )
    else:
        top_syms = sorted(chart[(1, n)])
        top_desc = ", ".join(top_syms) if top_syms else "∅ (himpunan kosong)"
        diagnostic = (
            f"TIDAK VALID menurut grammar: semua token dikenal di leksikon, namun "
            f"simbol awal '{start}' tidak ditemukan pada sel puncak X[1,{n}] (isi sel: {top_desc})."
        )

    return CYKResult(
        tokens=tokens,
        accepted=accepted,
        chart=chart,
        backpointers=backpointers,
        diagnostic=diagnostic,
        oov_tokens=oov_tokens,
    )

def format_cyk_table(result: CYKResult) -> str:
    \
    tokens = result.tokens
    n = len(tokens)
    if n == 0:
        return "(Tabel CYK kosong)"

    lines: List[str] = []
    lines.append(f"Token (1..{n}): " + " | ".join(f"{i}:{t}" for i, t in enumerate(tokens, 1)))
    lines.append("")
    lines.append("Tabel Segitiga CYK (X[i,j]):")
    for length in range(n, 0, -1):
        row_cells = []
        for i in range(1, n - length + 2):
            j = i + length - 1
            syms = sorted(result.chart.get((i, j), set()))
            sym_str = "{" + ", ".join(syms) + "}" if syms else "∅"
            row_cells.append(f"X[{i},{j}]={sym_str}")
        lines.append(f"  Span {length}: " + "  |  ".join(row_cells))
    return "\n".join(lines)

def export_cyk_rows(result: CYKResult) -> List[Dict]:
    \
    n = len(result.tokens)
    rows: List[Dict] = []
    for length in range(1, n + 1):
        for i in range(1, n - length + 2):
            j = i + length - 1
            sub = " ".join(result.tokens[i - 1 : j])
            syms = sorted(result.chart.get((i, j), set()))
            bp_notes = []
            for sym in syms:
                bps = result.backpointers.get((i, j, sym), [])
                for bp in bps[:2]:
                    if bp.is_terminal:
                        bp_notes.append(f"{sym} -> '{bp.token}'")
                    else:
                        bp_notes.append(
                            f"{sym} -> {bp.left_sym}({i},{bp.split_k}) + {bp.right_sym}({bp.split_k+1},{j})"
                        )
            rows.append({
                "span": f"({i},{j})",
                "length": length,
                "substring": sub,
                "nonterminals": ", ".join(syms) if syms else "∅",
                "backpointers": ", ".join(bp_notes) if bp_notes else "-",
            })
    return rows
