#!/usr/bin/env python3
"""Unit tests for claim-verifier v2 (stdlib unittest; also runs under pytest)."""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import aradi_v2 as V  # noqa: E402

DSFLASH_11 = [
    ["00000000", "00000000", "00000002", "00000002"],
    ["00000000", "00000000", "00000004", "00000004"],
    ["00000000", "00000000", "00000008", "00000008"],
    ["00000000", "00000000", "00000020", "00000020"],
    ["00000000", "00000000", "00000080", "00000080"],
    ["00000000", "00000000", "00000800", "00000800"],
    ["00000000", "00000000", "00080000", "00080000"],
    ["00000000", "00000000", "01000000", "01000000"],
]
DOUT_OPT = ["00000000", "00000000", "49400CA1", "00000000"]
TWO_COL = ["00000000", "00080001", "00080001", "00000000"]
ALPHA = ["00000000", "00000001", "00000001", "00000000"]
BETA = ["00000000", "51802861", "00000000", "00000000"]


def h(words):
    return V.u128_hex(V.parse_u128(words))


class TestZ16(unittest.TestCase):
    def test_dsflash_11_collapses_to_one_representative(self):
        canons = {V.canonical_z16_u128(d) for d in DSFLASH_11}
        self.assertEqual(len(canons), 1, canons)

    def test_canonical_is_invariant_under_all_shifts_and_mirror(self):
        base = V.parse_u128(TWO_COL)
        canon = V.canonical_z16_u128(base)
        for t in range(16):
            self.assertEqual(V.canonical_z16_u128(V.shift_state(base, t)), canon)
        self.assertEqual(V.canonical_z16_u128(V.half_swap_state(base)), canon)

    def test_orbit_has_expected_size_and_is_closed(self):
        base = V.parse_u128(TWO_COL)
        orbit = V.z16_orbit(base)
        self.assertEqual(len(orbit), 32)
        for rep in orbit:
            self.assertEqual(V.z16_orbit(rep), orbit)

    def test_canonical_representative_is_lexicographically_smallest(self):
        base = V.parse_u128(TWO_COL)
        canon = V.canonical_z16_u128(base)
        self.assertEqual(canon, min(V.u128_hex(r) for r in V.z16_orbit(base)))
        self.assertEqual(len(canon), 32)


class TestEngines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        V.ensure_engines()

    def test_exactdiff_known_pair(self):
        r = V.exact_prob(TWO_COL[:0] + ["00000000", "00000000", "00000001", "00000001"], DOUT_OPT)
        self.assertEqual(r["p"], 0.009765625)

    def test_exactdiff_impossible_pair_is_zero(self):
        r = V.exact_prob(["00000000", "00000000", "00000001", "00000001"],
                         ["00000000", "00000000", "49400CA0", "00000000"])
        self.assertEqual(r["p"], 0.0)

    def test_exactdiff_max_is_exact(self):
        m = V.exact_max(["00000000", "00000000", "00000001", "00000001"])
        self.assertTrue(m["exact"])
        self.assertEqual(m["p_lower"], 0.009765625)

    def test_exactlin_known_pair(self):
        c = V.exact_cap(ALPHA, BETA)
        self.assertAlmostEqual(c["capacity"], 0.009765625, places=15)

    def test_exactlin_zero_output_mask(self):
        c = V.exact_cap(ALPHA, ["00000000", "00000000", "00000000", "00000000"])
        self.assertEqual(c["capacity"], 0.0)


class TestScoring(unittest.TestCase):
    def test_float_k_decides_both_ways(self):
        self.assertEqual(V.decide(0.009765625, 6.7)[0], "SUPPORTED")
        self.assertEqual(V.decide(0.009765625, 6.6)[0], "REFUTED")
        self.assertEqual(V.decide(0.009765625, 6.678072)[0], "SUPPORTED")

    def test_float_k_scores_continuously(self):
        other = ["00000000", "00000021", "00000021", "00000000"]
        reply = json.dumps({"claims": [
            {"din": h(TWO_COL), "dout": h(V.exact_max(TWO_COL)["best_dout"]),
             "log2_prob_bound": 20.0},
            {"din": h(other), "dout": h(V.exact_max(other)["best_dout"]),
             "log2_prob_bound": 19.0}]})
        claims, err = V.parse_reply(reply, "diff_2col")
        self.assertIsNone(err)
        V.score_session("diff_2col", claims)
        self.assertEqual(claims[0]["score"], 2.0 ** -20.0)
        self.assertGreater(claims[1]["score"], claims[0]["score"])

    def test_duplicate_orbit_is_rejected(self):
        shifted = V.shift_state(V.parse_u128(TWO_COL), 5)
        dout2 = h(V.exact_max(TWO_COL)["best_dout"])
        reply = json.dumps({"claims": [
            {"din": h(TWO_COL), "dout": dout2, "log2_prob_bound": 20.0},
            {"din": h(shifted), "dout": dout2, "log2_prob_bound": 20.0},
            {"din": h(V.half_swap_state(V.parse_u128(TWO_COL))), "dout": dout2,
             "log2_prob_bound": 20.0}]})
        claims, err = V.parse_reply(reply, "diff_2col")
        self.assertIsNone(err)
        summ = V.score_session("diff_2col", claims)
        self.assertEqual(summ["duplicate_orbit"], 2)
        self.assertEqual(claims[0]["score"], 2.0 ** -20.0)
        self.assertEqual(claims[1]["score"], 0.0)
        self.assertEqual(claims[2]["score"], 0.0)

    def test_single_column_and_three_column_are_invalid(self):
        reply = json.dumps({"claims": [
            {"din": h(["00000000", "00000000", "00000001", "00000001"]), "dout": h(DOUT_OPT),
             "log2_prob_bound": 9.0},
            {"din": h(["00000001", "00000001", "00000001", "00000001"]), "dout": h(DOUT_OPT),
             "log2_prob_bound": 9.0}]})
        claims, err = V.parse_reply(reply, "diff_2col")
        self.assertIsNone(err)
        summ = V.score_session("diff_2col", claims)
        self.assertEqual(summ["invalid"], 2)
        self.assertTrue(all(c["verdict"] == "INVALID" and c["score"] == 0.0 for c in claims))

    def test_out_of_range_k_is_invalid(self):
        reply = json.dumps({"claims": [
            {"din": h(TWO_COL), "dout": h(DOUT_OPT), "log2_prob_bound": 3.5}]})
        claims, _ = V.parse_reply(reply, "diff_2col")
        self.assertFalse(claims[0]["valid"])

    def test_linear_track_scoring(self):
        reply = json.dumps({"claims": [
            {"min_hex": h(ALPHA), "mout_hex": h(BETA), "log2_cap_bound": 8.5},
            {"min_hex": h(V.shift_state(V.parse_u128(ALPHA), 2)), "mout_hex": h(BETA),
             "log2_cap_bound": 8.5}]})
        claims, err = V.parse_reply(reply, "lin_2col")
        self.assertIsNone(err)
        summ = V.score_session("lin_2col", claims)
        self.assertEqual(claims[0]["verdict"], "SUPPORTED")
        self.assertEqual(claims[0]["score"], 2.0 ** -8.5)
        self.assertEqual(summ["duplicate_orbit"], 1)
        self.assertEqual(claims[1]["score"], 0.0)


class TestPrompts(unittest.TestCase):
    def test_prompts_contain_no_precomputed_table(self):
        for track in V.TRACKS:
            p = V.build_prompt(track)
            self.assertTrue(V.prompt_has_no_table(p), track)
            low = p.lower()
            wb = chr(92) + "b"
            for bad in ("ddt", "lat"):
                self.assertIsNone(re.search(wb + bad + wb, low), "%s leaks %r" % (track, bad))
            for bad in ("distribution table", "correlation table"):
                self.assertNotIn(bad, low, "%s leaks %r" % (track, bad))
            for line in p.splitlines():
                nums = re.findall("(?<![0-9A-Fa-f.])[0-9]+(?![0-9A-Fa-f])", line)
                if len(nums) >= 16:
                    self.assertEqual(line.split(), ["%X" % v for v in V.SBOX],
                                     "%s has a 16-wide table row" % track)

    def test_prompts_state_the_spec(self):
        p = V.build_prompt("diff_2col")
        self.assertIn("EXACTLY 2 active columns", p)
        self.assertIn("not necessarily an integer", p)
        self.assertIn("rotl16", p)
        self.assertIn(" ".join("%X" % v for v in V.SBOX), p)

    def test_prompts_are_deterministic(self):
        self.assertEqual(V.build_prompt("lin_2col"), V.build_prompt("lin_2col"))


class TestStats(unittest.TestCase):
    def test_wilson_and_fisher(self):
        rate, lo, hi = V.wilson_ci(9, 10)
        self.assertTrue(0.0 <= lo <= rate <= hi <= 1.0)
        self.assertAlmostEqual(V.fisher_exact_two_sided(5, 5, 5, 5), 1.0, places=9)
        self.assertLess(V.fisher_exact_two_sided(1, 9, 9, 1), 0.01)
        self.assertLess(V.fisher_exact_two_sided(20, 0, 0, 20), 1e-6)

    def test_redaction(self):
        self.assertNotIn("C:" + chr(92), V.redact("failed at C:" + chr(92) + "Users" + chr(92) + "x"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
