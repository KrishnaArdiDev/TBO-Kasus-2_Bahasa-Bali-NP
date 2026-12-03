\
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple
from .grammar import CFG, ProductionRule

@dataclass
class CNFMetadata:
    \
    epsilon_removed: List[str] = field(default_factory=list)
    unit_removed: List[Tuple[str, str]] = field(default_factory=list)
    non_productive_removed: List[str] = field(default_factory=list)
    unreachable_removed: List[str] = field(default_factory=list)
    terminal_wrappers: Dict[str, str] = field(default_factory=dict)
    binarization_map: Dict[str, Dict] = field(default_factory=dict)
    rule_trace: Dict[Tuple[str, Tuple[str, ...]], Dict] = field(default_factory=dict)
    transform_log: List[Dict] = field(default_factory=list)

@dataclass
class CNFGrammar:
    start_symbol: str
    binary_rules: Dict[Tuple[str, str], List[str]]
    terminal_rules: Dict[str, List[str]]
    rules: List[ProductionRule]
    nonterminals: Set[str]
    terminals: Set[str]
    metadata: CNFMetadata

def is_valid_cnf(cnf: CNFGrammar) -> Tuple[bool, List[str]]:
    \
    violations: List[str] = []
    for r in cnf.rules:
        if r.is_terminal:
            if len(r.rhs) != 1 or r.rhs[0] not in cnf.terminals:
                violations.append(f"Aturan terminal tidak valid: {r.lhs} -> {r.rhs}")
        else:
            if len(r.rhs) != 2:
                violations.append(f"Aturan nonterminal bukan biner: {r.lhs} -> {r.rhs}")
            else:
                b, c = r.rhs
                if b not in cnf.nonterminals or c not in cnf.nonterminals:
                    violations.append(f"RHS mengandung non-nonterminal: {r.lhs} -> {b} {c}")
    return (len(violations) == 0), violations

def cnf_convert(cfg: CFG) -> CNFGrammar:
    \
\
\
\
\
\
\
\
    meta = CNFMetadata()

    work_rules: List[Tuple[str, Tuple[str, ...], bool, str, Tuple[str, ...]]] = [
        (r.lhs, r.rhs, r.is_terminal, r.rule_id, (r.lhs,)) for r in cfg.rules
    ]
    nonterminals = set(cfg.nonterminals)
    terminals = set(cfg.terminals)

    nullable: Set[str] = set()
    changed = True
    while changed:
        changed = False
        for lhs, rhs, is_term, _, _ in work_rules:
            if not is_term and (len(rhs) == 0 or all(s in nullable for s in rhs)):
                if lhs not in nullable:
                    nullable.add(lhs)
                    changed = True

    if nullable:
        meta.epsilon_removed = sorted(nullable)
        new_work = []
        for lhs, rhs, is_term, rid, chain in work_rules:
            if is_term:
                new_work.append((lhs, rhs, is_term, rid, chain))
                continue
            if len(rhs) == 0:
                meta.transform_log.append({
                    "stage": "epsilon",
                    "before": f"{lhs} -> ε",
                    "after": "(dihapus)",
                    "reason": "Menghapus produksi epsilon pada CNF"
                })
                continue

            null_positions = [i for i, s in enumerate(rhs) if s in nullable]
            for mask in range(1 << len(null_positions)):
                omit = {null_positions[b] for b in range(len(null_positions)) if (mask & (1 << b))}
                cand = tuple(s for i, s in enumerate(rhs) if i not in omit)
                if cand:
                    new_work.append((lhs, cand, False, rid, chain))
        work_rules = new_work

    unit_edges: Dict[str, Set[str]] = {}
    non_unit_rules = []
    for lhs, rhs, is_term, rid, chain in work_rules:
        if not is_term and len(rhs) == 1 and rhs[0] in nonterminals:
            unit_edges.setdefault(lhs, set()).add(rhs[0])
            meta.unit_removed.append((lhs, rhs[0]))
        else:
            non_unit_rules.append((lhs, rhs, is_term, rid, chain))

    unit_closures: Dict[str, Dict[str, Tuple[str, ...]]] = {}
    for nt in nonterminals:
        visited: Dict[str, Tuple[str, ...]] = {nt: (nt,)}
        queue = [nt]
        while queue:
            curr = queue.pop(0)
            for nxt in sorted(unit_edges.get(curr, set())):
                if nxt not in visited:
                    visited[nxt] = visited[curr] + (nxt,)
                    queue.append(nxt)
        unit_closures[nt] = visited

    expanded_rules = []
    seen_expanded: Set[Tuple[str, Tuple[str, ...], bool]] = set()
    for a in sorted(nonterminals):
        for b, chain in unit_closures[a].items():
            for lhs, rhs, is_term, rid, _ in non_unit_rules:
                if lhs == b:
                    key = (a, rhs, is_term)
                    if key not in seen_expanded:
                        seen_expanded.add(key)
                        expanded_rules.append((a, rhs, is_term, rid, chain))
                        if a != b and not is_term:
                            meta.transform_log.append({
                                "stage": "unit_elimination",
                                "before": f"{' -> '.join(chain)} -> {' '.join(rhs)}",
                                "after": f"{a} -> {' '.join(rhs)}",
                                "reason": f"Menghilangkan unit production sepanjang rantai {' -> '.join(chain)}"
                            })
    work_rules = expanded_rules

    productive: Set[str] = set()
    changed = True
    while changed:
        changed = False
        for lhs, rhs, is_term, _, _ in work_rules:
            if is_term or all((s in terminals or s in productive) for s in rhs):
                if lhs not in productive:
                    productive.add(lhs)
                    changed = True

    meta.non_productive_removed = sorted(nonterminals - productive)
    work_rules = [
        item for item in work_rules
        if item[0] in productive and (item[2] or all((s in terminals or s in productive) for s in item[1]))
    ]

    reachable: Set[str] = {cfg.start_symbol}
    changed = True
    while changed:
        changed = False
        for lhs, rhs, is_term, _, _ in work_rules:
            if lhs in reachable and not is_term:
                for s in rhs:
                    if s in productive and s not in reachable:
                        reachable.add(s)
                        changed = True

    meta.unreachable_removed = sorted(productive - reachable)
    work_rules = [item for item in work_rules if item[0] in reachable]
    nonterminals = set(reachable)

    term_fixed_rules = []
    for lhs, rhs, is_term, rid, chain in work_rules:
        if is_term or len(rhs) < 2:
            term_fixed_rules.append((lhs, rhs, is_term, rid, chain))
            continue
        new_rhs = []
        changed_rule = False
        for sym in rhs:
            if sym in terminals and sym not in nonterminals:
                if sym not in meta.terminal_wrappers:
                    wrapper = f"T_{sym.upper()}"
                    meta.terminal_wrappers[sym] = wrapper
                    nonterminals.add(wrapper)
                    term_fixed_rules.append((wrapper, (sym,), True, f"TW_{sym}", (wrapper,)))
                new_rhs.append(meta.terminal_wrappers[sym])
                changed_rule = True
            else:
                new_rhs.append(sym)
        if changed_rule:
            meta.transform_log.append({
                "stage": "mixed_terminal",
                "before": f"{lhs} -> {' '.join(rhs)}",
                "after": f"{lhs} -> {' '.join(new_rhs)}",
                "reason": "Mengisolasi terminal pada RHS panjang/campuran"
            })
        term_fixed_rules.append((lhs, tuple(new_rhs), False, rid, chain))

    final_rules: List[ProductionRule] = []
    binary_rules: Dict[Tuple[str, str], List[str]] = {}
    terminal_rules: Dict[str, List[str]] = {}
    aux_counter = 1
    aux_cache: Dict[Tuple[str, ...], str] = {}
    seen_final: Set[Tuple[str, Tuple[str, ...], bool]] = set()

    def add_final_rule(lhs: str, rhs: Tuple[str, ...], is_term: bool, trace_info: Dict):
        key = (lhs, rhs, is_term)
        if key not in seen_final:
            seen_final.add(key)
            rid = f"CNF_{len(final_rules) + 1:03d}"
            final_rules.append(ProductionRule(rid, lhs, rhs, is_term))
            if is_term:
                terminal_rules.setdefault(rhs[0], []).append(lhs)
            else:
                binary_rules.setdefault((rhs[0], rhs[1]), []).append(lhs)
            meta.rule_trace[(lhs, rhs)] = trace_info

    for lhs, rhs, is_term, rid, chain in term_fixed_rules:
        if is_term:
            add_final_rule(lhs, rhs, True, {
                "orig_rule_id": rid,
                "unit_chain": chain,
                "is_aux": False,
                "orig_rhs": rhs,
            })
        elif len(rhs) == 2:
            add_final_rule(lhs, rhs, False, {
                "orig_rule_id": rid,
                "unit_chain": chain,
                "is_aux": False,
                "orig_rhs": rhs,
            })
        else:

            curr_lhs = lhs
            curr_chain = chain
            rest = rhs
            steps_desc = []
            while len(rest) > 2:
                first = rest[0]
                tail = rest[1:]
                if tail in aux_cache:
                    aux_nt = aux_cache[tail]
                    add_final_rule(curr_lhs, (first, aux_nt), False, {
                        "orig_rule_id": rid,
                        "unit_chain": curr_chain,
                        "is_aux": curr_lhs != lhs,
                        "orig_rhs": rhs if curr_lhs == lhs else tail,
                    })
                    steps_desc.append(f"{curr_lhs} -> {first} {aux_nt}")
                    break
                aux_nt = f"X{aux_counter}"
                aux_counter += 1
                aux_cache[tail] = aux_nt
                nonterminals.add(aux_nt)
                meta.binarization_map[aux_nt] = {
                    "from_rule": f"{lhs} -> {' '.join(rhs)}",
                    "represents": tail,
                }
                add_final_rule(curr_lhs, (first, aux_nt), False, {
                    "orig_rule_id": rid,
                    "unit_chain": curr_chain,
                    "is_aux": curr_lhs != lhs,
                    "orig_rhs": rhs if curr_lhs == lhs else tail,
                })
                steps_desc.append(f"{curr_lhs} -> {first} {aux_nt}")
                curr_lhs = aux_nt
                curr_chain = (aux_nt,)
                rest = tail
            else:
                add_final_rule(curr_lhs, rest, False, {
                    "orig_rule_id": rid,
                    "unit_chain": curr_chain,
                    "is_aux": True,
                    "orig_rhs": rest,
                })
                steps_desc.append(f"{curr_lhs} -> {' '.join(rest)}")

            meta.transform_log.append({
                "stage": "binarization",
                "before": f"{lhs} -> {' '.join(rhs)}",
                "after": ", ".join(steps_desc),
                "reason": f"Memecah RHS berpanjang {len(rhs)} menjadi produksi biner CNF"
            })

    cnf = CNFGrammar(
        start_symbol=cfg.start_symbol,
        binary_rules=binary_rules,
        terminal_rules=terminal_rules,
        rules=final_rules,
        nonterminals=nonterminals,
        terminals=terminals,
        metadata=meta,
    )
    ok, violations = is_valid_cnf(cnf)
    if not ok:
        raise RuntimeError("Konversi CNF menghasilkan aturan tidak valid:\n" + "\n".join(violations))
    return cnf
