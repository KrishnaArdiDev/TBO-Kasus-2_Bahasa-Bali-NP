\
from dataclasses import dataclass, field
import json
from typing import Dict, List, Set, Tuple

@dataclass(frozen=True)
class ProductionRule:
    rule_id: str
    lhs: str
    rhs: Tuple[str, ...]
    is_terminal: bool = False
    desc: str = ""

@dataclass
class CFG:
    start_symbol: str
    rules: List[ProductionRule]
    nonterminals: Set[str]
    terminals: Set[str]
    lexicon: Dict[str, List[str]] = field(default_factory=dict)
    metadata: Dict = field(default_factory=dict)

    def rules_by_lhs(self) -> Dict[str, List[ProductionRule]]:
        mapping: Dict[str, List[ProductionRule]] = {}
        for r in self.rules:
            mapping.setdefault(r.lhs, []).append(r)
        return mapping

    def validate(self) -> List[str]:
        \
        errors: List[str] = []
        if self.start_symbol not in self.nonterminals:
            errors.append(f"Start symbol '{self.start_symbol}' tidak ada pada nonterminals.")
        seen_ids: Set[str] = set()
        for r in self.rules:
            if r.rule_id in seen_ids:
                errors.append(f"Duplikasi rule_id: {r.rule_id}")
            seen_ids.add(r.rule_id)
            if r.lhs not in self.nonterminals:
                errors.append(f"LHS '{r.lhs}' pada {r.rule_id} bukan nonterminal.")
            if not r.is_terminal:
                for sym in r.rhs:
                    if sym not in self.nonterminals and sym not in self.terminals:
                        errors.append(
                            f"Simbol '{sym}' pada {r.rule_id} ({r.lhs} -> {' '.join(r.rhs)}) tidak terdefinisi."
                        )
        return errors

    def get_oov_tokens(self, tokens: List[str]) -> List[str]:
        \
        return [t for t in tokens if t not in self.terminals]

def load_grammar(json_path: str) -> CFG:
    \
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    start_symbol: str = data["start_symbol"]
    lexicon: Dict[str, List[str]] = data.get("lexicon", {})
    metadata: Dict = data.get("metadata", {})

    rules: List[ProductionRule] = []
    nonterminals: Set[str] = {start_symbol}
    terminals: Set[str] = set()

    for item in data["rules"]:
        lhs = item["lhs"]
        rhs = tuple(item["rhs"])
        nonterminals.add(lhs)
        rules.append(
            ProductionRule(
                rule_id=item["id"],
                lhs=lhs,
                rhs=rhs,
                is_terminal=False,
                desc=item.get("desc", ""),
            )
        )

    lex_counter = 1
    for pos, words in lexicon.items():
        nonterminals.add(pos)
        seen_words: Set[str] = set()
        for w in words:
            w_norm = w.strip().lower()
            if not w_norm or w_norm in seen_words:
                continue
            seen_words.add(w_norm)
            terminals.add(w_norm)
            rules.append(
                ProductionRule(
                    rule_id=f"L{lex_counter:03d}",
                    lhs=pos,
                    rhs=(w_norm,),
                    is_terminal=True,
                    desc=f"Leksikon {pos}",
                )
            )
            lex_counter += 1

    for r in rules:
        if not r.is_terminal:
            for sym in r.rhs:
                if sym not in nonterminals and sym.startswith("'") and sym.endswith("'"):
                    terminals.add(sym.strip("'"))

    cfg = CFG(
        start_symbol=start_symbol,
        rules=rules,
        nonterminals=nonterminals,
        terminals=terminals,
        lexicon=lexicon,
        metadata=metadata,
    )
    errs = cfg.validate()
    if errs:
        raise ValueError("Validasi CFG gagal:\n" + "\n".join(errs))
    return cfg

def cfg_accepts_direct(tokens: List[str], cfg: CFG, max_depth: int = 30) -> bool:
    \
\
\
\
\
    n = len(tokens)
    by_lhs = cfg.rules_by_lhs()
    memo: Dict[Tuple[str, int, int], bool] = {}
    visiting: Set[Tuple[str, int, int]] = set()

    def match_seq(symbols: Tuple[str, ...], idx: int, start: int, end: int) -> bool:
        if idx == len(symbols):
            return start == end
        sym = symbols[idx]
        if idx == len(symbols) - 1:
            return match_sym(sym, start, end)
        for mid in range(start + 1, end):
            if match_sym(sym, start, mid) and match_seq(symbols, idx + 1, mid, end):
                return True
        return False

    def match_sym(sym: str, start: int, end: int) -> bool:
        if sym in cfg.terminals and sym not in cfg.nonterminals:
            return (end - start == 1) and (tokens[start] == sym)
        key = (sym, start, end)
        if key in memo:
            return memo[key]
        if key in visiting:
            return False
        visiting.add(key)
        ans = False
        for r in by_lhs.get(sym, []):
            if r.is_terminal:
                if (end - start == 1) and (tokens[start] == r.rhs[0]):
                    ans = True
                    break
            elif len(r.rhs) == 0:
                if start == end:
                    ans = True
                    break
            else:
                if match_seq(r.rhs, 0, start, end):
                    ans = True
                    break
        visiting.remove(key)
        memo[key] = ans
        return ans

    return match_sym(cfg.start_symbol, 0, n)
