\
from dataclasses import dataclass
from typing import Dict, List, Optional
from .tree import ParseNode

@dataclass
class FunctionSpan:
    fungsi: str
    kategori_frasa: str
    start: int
    end: int
    tokens: List[str]

    @property
    def text(self) -> str:
        return " ".join(self.tokens)

@dataclass
class PatternResult:
    tipe_predikat: str
    pola: str
    spans: List[FunctionSpan]
    num_parses: int
    is_ambiguous: bool
    note: str = ""

    def format_spans(self) -> str:
        return ", ".join(
            f"{s.fungsi}={s.text} ({s.kategori_frasa}, token {s.start}..{s.end})"
            for s in self.spans
        )

def identify_pattern(parse_tree: ParseNode, total_parses: int = 1) -> PatternResult:
    \
\
\
\
    if parse_tree.label != "K":
        raise ValueError(f"Akar parse tree harus 'K', ditemukan '{parse_tree.label}'.")

    spans: List[FunctionSpan] = []
    pola_parts: List[str] = []
    tipe_predikat = "UNKNOWN"

    for child in parse_tree.children:
        fungsi = child.label
        pola_parts.append(fungsi)

        if child.children:
            frasa = child.children[0].label
        else:
            frasa = child.label
        if fungsi == "P":

            tipe_predikat = "NP" if frasa in {"NP", "NP_Pred"} else frasa
        spans.append(
            FunctionSpan(
                fungsi=fungsi,
                kategori_frasa=frasa,
                start=child.start,
                end=child.end,
                tokens=child.yield_tokens(),
            )
        )

    pola = "-".join(pola_parts)
    is_ambiguous = total_parses > 1
    note = (
        f"Ditemukan {total_parses} pohon parse berbeda (ambigu), dipilih derivasi kanonik pertama."
        if is_ambiguous
        else "Derivasi tunggal (tidak ambigu)."
    )
    return PatternResult(
        tipe_predikat=tipe_predikat,
        pola=pola,
        spans=spans,
        num_parses=total_parses,
        is_ambiguous=is_ambiguous,
        note=note,
    )
