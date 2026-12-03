\
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from .cnf import CNFGrammar
from .cyk import CYKResult

@dataclass
class ParseNode:
    label: str
    start: int
    end: int
    children: List["ParseNode"] = field(default_factory=list)
    token: Optional[str] = None

    def is_leaf(self) -> bool:
        return self.token is not None

    def yield_tokens(self) -> List[str]:
        if self.is_leaf():
            return [self.token]
        out: List[str] = []
        for ch in self.children:
            out.extend(ch.yield_tokens())
        return out

    def to_bracket(self) -> str:
        if self.is_leaf():
            return f"({self.label} '{self.token}')"
        inner = " ".join(c.to_bracket() for c in self.children)
        return f"({self.label} {inner})"

def _wrap_unit_chain(chain: Tuple[str, ...], start: int, end: int, bottom_children: List[ParseNode], token: Optional[str] = None) -> ParseNode:
    \
    if token is not None:
        node = ParseNode(label=chain[-1], start=start, end=end, token=token)
    else:
        node = ParseNode(label=chain[-1], start=start, end=end, children=bottom_children)
    for parent_lbl in reversed(chain[:-1]):
        node = ParseNode(label=parent_lbl, start=start, end=end, children=[node])
    return node

def _flatten_aux(node: ParseNode, aux_set: set) -> List[ParseNode]:
    \
    if node.label in aux_set:
        flat: List[ParseNode] = []
        for ch in node.children:
            flat.extend(_flatten_aux(ch, aux_set))
        return flat
    if node.is_leaf():
        return [node]
    new_children: List[ParseNode] = []
    for ch in node.children:
        new_children.extend(_flatten_aux(ch, aux_set))
    return [ParseNode(label=node.label, start=node.start, end=node.end, children=new_children)]

def reconstruct_trees(
    cyk_result: CYKResult,
    grammar_cnf: CNFGrammar,
    max_trees: int = 10,
    restore_cfg_labels: bool = True,
) -> List[ParseNode]:
    \
\
\
\
\
    if not cyk_result.accepted:
        return []

    n = len(cyk_result.tokens)
    rule_trace = grammar_cnf.metadata.rule_trace
    aux_set = set(grammar_cnf.metadata.binarization_map.keys())

    def build(i: int, j: int, sym: str, limit: int) -> List[ParseNode]:
        bps = cyk_result.backpointers.get((i, j, sym), [])
        trees: List[ParseNode] = []
        for bp in bps:
            if len(trees) >= limit:
                break
            if bp.is_terminal:
                trace = rule_trace.get((sym, (bp.token,)), {})
                chain = trace.get("unit_chain", (sym,)) if restore_cfg_labels else (sym,)
                trees.append(_wrap_unit_chain(chain, i, j, [], token=bp.token))
            else:
                left_trees = build(i, bp.split_k, bp.left_sym, limit)
                right_trees = build(bp.split_k + 1, j, bp.right_sym, limit)
                trace = rule_trace.get((sym, (bp.left_sym, bp.right_sym)), {})
                chain = trace.get("unit_chain", (sym,)) if restore_cfg_labels else (sym,)
                for lt in left_trees:
                    for rt in right_trees:
                        if len(trees) >= limit:
                            break
                        node = _wrap_unit_chain(chain, i, j, [lt, rt])
                        trees.append(node)
        return trees

    raw_trees = build(1, n, grammar_cnf.start_symbol, max_trees)
    if not restore_cfg_labels:
        return raw_trees

    cleaned: List[ParseNode] = []
    seen_brackets = set()
    for t in raw_trees:
        flat_list = _flatten_aux(t, aux_set)
        if flat_list:
            root = flat_list[0]
            br = root.to_bracket()
            if br not in seen_brackets:
                seen_brackets.add(br)
                cleaned.append(root)
    return cleaned

def render_tree_ascii(node: ParseNode, prefix: str = "", is_last: bool = True, is_root: bool = True) -> str:
    \
    lines: List[str] = []
    connector = "" if is_root else ("└── " if is_last else "├── ")
    if node.is_leaf():
        lines.append(f"{prefix}{connector}{node.label}: '{node.token}' [{node.start}]")
    else:
        span_lbl = f"[{node.start}..{node.end}]"
        lines.append(f"{prefix}{connector}{node.label} {span_lbl}")
        next_prefix = prefix if is_root else (prefix + ("    " if is_last else "│   "))
        for idx, ch in enumerate(node.children):
            lines.append(
                render_tree_ascii(
                    ch,
                    prefix=next_prefix,
                    is_last=(idx == len(node.children) - 1),
                    is_root=False,
                )
            )
    return "\n".join(lines)

def render_tree_png(node: ParseNode, out_path: str, title: str = "") -> None:
    \
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    positions: Dict[int, Tuple[float, float]] = {}
    node_map: Dict[int, ParseNode] = {}
    edges: List[Tuple[int, int]] = []
    leaf_counter = [0]

    def layout(curr: ParseNode, depth: int) -> float:
        nid = id(curr)
        node_map[nid] = curr
        if curr.is_leaf():
            x = float(leaf_counter[0])
            leaf_counter[0] += 1
            positions[nid] = (x, -depth)
            return x
        child_xs = []
        for ch in curr.children:
            edges.append((nid, id(ch)))
            child_xs.append(layout(ch, depth + 1))
        x = sum(child_xs) / len(child_xs)
        positions[nid] = (x, -depth)
        return x

    layout(node, 0)
    max_x = max(p[0] for p in positions.values())
    min_y = min(p[1] for p in positions.values())

    fig_w = max(7.0, (max_x + 1.5) * 1.45)
    fig_h = max(4.2, (-min_y + 1.6) * 0.95)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=180)
    ax.axis("off")

    plt.rcParams["font.family"] = "serif"
    for pid, cid in edges:
        x1, y1 = positions[pid]
        x2, y2 = positions[cid]
        ax.plot([x1, x2], [y1, y2], color="#000000", linewidth=1.2, zorder=1)

    func_labels = {"K", "S", "P", "O", "Pel", "Ket"}
    for nid, (x, y) in positions.items():
        curr = node_map[nid]
        if curr.is_leaf():
            text = f"{curr.label}\n'{curr.token}'"
            lw = 0.9
        elif curr.label in func_labels:
            text = curr.label
            lw = 1.6
        else:
            text = curr.label
            lw = 1.0

        ax.text(
            x,
            y,
            text,
            ha="center",
            va="center",
            fontsize=10.0,
            fontweight="bold" if curr.label in func_labels else "normal",
            color="#000000",
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#000000", linewidth=lw),
            zorder=2,
        )

    if title:
        ax.set_title(title, fontsize=11, fontweight="bold", color="#000000", pad=12)

    ax.set_xlim(-0.8, max_x + 0.8)
    ax.set_ylim(min_y - 0.7, 0.7)
    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
