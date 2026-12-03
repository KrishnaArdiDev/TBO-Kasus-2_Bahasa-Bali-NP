\
import os
import unittest

from src.cnf import cnf_convert, is_valid_cnf
from src.cyk import cyk_parse
from src.grammar import CFG, ProductionRule, cfg_accepts_direct, load_grammar
from src.patterns import identify_pattern
from src.tokenizer import tokenize
from src.tree import reconstruct_trees

class TestCNFAndCYKMiniGrammar(unittest.TestCase):
\

    def setUp(self):

        rules = [
            ProductionRule("M01", "K", ("S", "P")),
            ProductionRule("M02", "K", ("S", "P", "Ket")),
            ProductionRule("M03", "S", ("NP",)),
            ProductionRule("M04", "P", ("NP_Pred",)),
            ProductionRule("M05", "Ket", ("PP",)),
            ProductionRule("M06", "NP", ("Det", "Noun")),
            ProductionRule("M07", "NP_Pred", ("Noun",)),
            ProductionRule("M08", "PP", ("Prep", "Noun")),
            ProductionRule("L01", "Det", ("i",), is_terminal=True),
            ProductionRule("L02", "Noun", ("bapa",), is_terminal=True),
            ProductionRule("L03", "Noun", ("guru",), is_terminal=True),
            ProductionRule("L04", "Noun", ("peken",), is_terminal=True),
            ProductionRule("L05", "Prep", ("di",), is_terminal=True),
        ]
        self.mini_cfg = CFG(
            start_symbol="K",
            rules=rules,
            nonterminals={"K", "S", "P", "Ket", "NP", "NP_Pred", "PP", "Det", "Noun", "Prep"},
            terminals={"i", "bapa", "guru", "peken", "di"},
        )
        self.mini_cnf = cnf_convert(self.mini_cfg)

    def test_cnf_strict_format(self):
        ok, violations = is_valid_cnf(self.mini_cnf)
        self.assertTrue(ok, f"Pelanggaran CNF: {violations}")

    def test_bounded_equivalence_cfg_vs_cnf(self):
        test_strings = [
            ["i", "bapa", "guru"],
            ["i", "bapa", "guru", "di", "peken"],
            ["i", "bapa"],
            ["guru", "i", "bapa"],
            ["di", "peken", "i", "bapa", "guru"],
            ["i", "bapa", "di", "peken"],
            ["bapa", "i", "guru"],
        ]
        for toks in test_strings:
            cfg_res = cfg_accepts_direct(toks, self.mini_cfg)
            cnf_res = cyk_parse(toks, self.mini_cnf).accepted
            self.assertEqual(cfg_res, cnf_res, f"Ketidaksetaraan CFG vs CNF pada {toks}")

    def test_cyk_manual_valid_and_invalid(self):
        res_ok = cyk_parse(["i", "bapa", "guru", "di", "peken"], self.mini_cnf)
        self.assertTrue(res_ok.accepted)
        self.assertIn("K", res_ok.chart[(1, 5)])

        res_bad = cyk_parse(["guru", "i", "bapa"], self.mini_cnf)
        self.assertFalse(res_bad.accepted)
        self.assertNotIn("K", res_bad.chart[(1, 3)])

class TestBalineseNPValidator(unittest.TestCase):
\

    @classmethod
    def setUpClass(cls):
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.cfg = load_grammar(os.path.join(base, "config", "cfg_np.json"))
        cls.cnf = cnf_convert(cls.cfg)

    def test_full_grammar_cnf_valid(self):
        ok, violations = is_valid_cnf(self.cnf)
        self.assertTrue(ok, f"CNF grammar penuh melanggar aturan: {violations}")

    def test_full_grammar_bounded_equivalence(self):
        samples = [
            "I Bapa guru.",
            "I Meme dagang di peken.",
            "Reraman tiange pegawe negeri di kantor camat.",
            "Ipun anak truna sane anteng di desa.",
            "Guru I Bapa.",
            "Bli Wayan meli kopi di warung.",
            "Peken ento rame pisan.",
            "Adin tiange di paon.",
            "Umah tiange ageng umah.",
            "I Made dagang sate di.",
        ]
        for s in samples:
            toks = tokenize(s)
            self.assertEqual(
                cfg_accepts_direct(toks, self.cfg),
                cyk_parse(toks, self.cnf).accepted,
                f"Ketidaksetaraan CFG vs CNF pada '{s}'",
            )

    def test_reject_non_np_predicates_and_invalid_structures(self):
        negatives = [
            "I Bapa.",
            "Guru I Bapa.",
            "Ring sekolah Ni Made guru.",
            "I Wayan Ni Luh petani.",
            "I Ketut ring banjar panglingsir.",
            "Bapa I guru.",
            "Ene canang canang sari.",
            "Umah tiange ageng umah.",
            "Tiange bapa petani di carik.",
            "I Made dagang sate di.",
            "Peken ento rame pisan.",
            "Bli Wayan meli kopi di warung.",
            "Tiang malajah di sekolah.",
            "Adin tiange di paon.",
            "I Made dagang sate di Jimbaran jani.",
        ]
        for s in negatives:
            res = cyk_parse(tokenize(s), self.cnf)
            self.assertFalse(res.accepted, f"Seharusnya ditolak: '{s}'")
            self.assertEqual(reconstruct_trees(res, self.cnf), [])

    def test_pattern_and_tree_consistency(self):
        cases = [
            ("I Bapa guru.", "S-P", "NP"),
            ("I Meme dagang di peken.", "S-P-Ket", "NP"),
            ("Gek Ayu pragina uli cenik.", "S-P-Ket", "NP"),
            ("I Nyoman guru basa Bali ring Singaraja.", "S-P-Ket", "NP"),
            ("Umah punika druen ibu titiange.", "S-P", "NP"),
        ]
        for sent, exp_pola, exp_pred in cases:
            toks = tokenize(sent)
            res = cyk_parse(toks, self.cnf)
            self.assertTrue(res.accepted, f"Seharusnya valid: '{sent}'")
            trees = reconstruct_trees(res, self.cnf)
            self.assertGreaterEqual(len(trees), 1)
            self.assertEqual(trees[0].yield_tokens(), toks)
            pat = identify_pattern(trees[0], total_parses=len(trees))
            self.assertEqual(pat.pola, exp_pola)
            self.assertEqual(pat.tipe_predikat, exp_pred)

if __name__ == "__main__":
    unittest.main(verbosity=2)
