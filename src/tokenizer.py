\
import re
from typing import List

PUNCT_EDGE_RE = re.compile(r"^[.,!?;:\"'\(\)\[\]]+|[.,!?;:\"'\(\)\[\]]+$")

def normalize_text(sentence: str) -> str:
    \
    cleaned = re.sub(r"\s+", " ", sentence.strip())
    return cleaned.lower()

def tokenize(sentence: str) -> List[str]:
    \
\
\
\
\
\
\
    norm = normalize_text(sentence)
    if not norm:
        return []
    raw_tokens = norm.split(" ")
    tokens: List[str] = []
    for tok in raw_tokens:
        stripped = PUNCT_EDGE_RE.sub("", tok)
        if stripped:
            tokens.append(stripped)
    return tokens
