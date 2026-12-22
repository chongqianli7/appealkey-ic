"""Exercise the actual contract with a small deterministic host double."""

import json
from types import SimpleNamespace as NS
import sys
import unittest


class Return:
    def __init__(self, data):
        self.calldata = data


def vote(propose, validate):
    answer = propose()
    if not validate(Return(answer)):
        raise ValueError("disagreement")
    return answer


A, B, C, D = ["0x" + s * 40 for s in "abcd"]
gl = NS(
    Contract=object,
    message=NS(sender_address=A),
    public=NS(view=lambda f: f, write=lambda f: f),
    vm=NS(UserError=ValueError, Return=Return, run_nondet_unsafe=vote),
    nondet=NS(web=NS()),
)
sys.modules["genlayer"] = NS(gl=gl, TreeMap=dict)
import contract as c


def answers(a, b=None):
    it = iter([a, a if b is None else b])
    gl.nondet.exec_prompt = lambda *args, **kwargs: next(it)


class ContractTests(unittest.TestCase):
    def setUp(self):
        gl.message.sender_address = A
        self.app = c.AppealKey()
        self.rows = [[B, 0, 6], [C, 1, 6]]
        self.key = self.new("book", self.rows)

    def new(self, ref, rows):
        return self.app.open_case(
            ref,
            "On Saturday all visitors must wear green.",
            json.dumps(
                [
                    "Green is mandatory on Saturday.",
                    "Everyone must wear green on Saturday.",
                    "Blue is mandatory on Sunday.",
                ]
            ),
            0,
            9,
            70,
            json.dumps(rows),
        )

    def ready(self):
        for who in (B, C):
            gl.message.sender_address = who
            self.app.confirm(self.key, True)

    def result(self):
        return json.loads(self.app.appeal(self.key))

    def decide(self, *labels):
        self.ready()
        answers({"verdicts": list(labels)})
        gl.message.sender_address = D
        self.app.decide(self.key)
        return self.result()

    def test_multiple_answers_and_single_claim(self):
        s = self.decide("SUPPORTED", "SUPPORTED", "UNSTATED")
        self.assertEqual(s["ruling"], "MULTIPLE")
        self.assertFalse(s["members"][C]["before_pass"])
        self.assertTrue(s["members"][C]["passed"])
        with self.assertRaises(ValueError):
            self.app.claim(self.key)
        gl.message.sender_address = C
        self.app.claim(self.key)
        self.assertEqual(json.loads(self.app.credit(self.key, C))["points"], 7)
        with self.assertRaises(ValueError):
            self.app.claim(self.key)
        with self.assertRaises(ValueError):
            self.app.decide(self.key)

    def test_wrong_key_reverses_both_results(self):
        s = self.decide("REFUTED", "SUPPORTED", "UNSTATED")
        self.assertEqual(s["ruling"], "CORRECTED")
        self.assertEqual([s["members"][u]["passed"] for u in (B, C)], [False, True])
        gl.message.sender_address = B
        with self.assertRaises(ValueError):
            self.app.claim(self.key)

    def test_no_credit_and_void_denominator(self):
        s = self.decide("REFUTED", "UNSTATED", "REFUTED")
        self.assertEqual((s["total"], s["ruling"]), (9, "VOID"))
        self.assertFalse(s["members"][B]["passed"])

    def test_normalized_disagreement_allowed_only_off_credit_boundary(self):
        self.ready()
        answers(
            {"verdicts": ["SUPPORTED", "REFUTED", "UNSTATED"]},
            {"verdicts": ["SUPPORTED", "UNSTATED", "REFUTED"]},
        )
        self.app.decide(self.key)
        self.assertEqual(self.result()["ruling"], "UPHELD")

    def test_disagreement_is_atomic(self):
        self.ready()
        answers(
            {"verdicts": ["SUPPORTED", "REFUTED", "REFUTED"]},
            {"verdicts": ["SUPPORTED", "SUPPORTED", "REFUTED"]},
        )
        with self.assertRaises(ValueError):
            self.app.decide(self.key)
        self.assertEqual(self.result()["phase"], "READY")
        self.assertNotIn("mask", self.result())

    def test_ambiguity_blocks_everyone(self):
        s = self.decide("SUPPORTED", "AMBIGUOUS", "UNSTATED")
        self.assertEqual(s["phase"], "REVIEW")
        self.assertNotIn("passed", s["members"][B])
        gl.message.sender_address = B
        with self.assertRaises(ValueError):
            self.app.claim(self.key)

    def test_dispute_terminates_case(self):
        with self.assertRaises(ValueError):
            self.app.confirm(self.key, True)
        gl.message.sender_address = B
        self.app.confirm(self.key, True)
        with self.assertRaises(ValueError):
            self.app.confirm(self.key, True)
        with self.assertRaises(ValueError):
            self.app.decide(self.key)
        gl.message.sender_address = C
        self.assertEqual(self.app.confirm(self.key, False), "DISPUTED")
        with self.assertRaises(ValueError):
            self.app.confirm(self.key, True)
        with self.assertRaises(ValueError):
            self.app.decide(self.key)

    def test_invalid_roster_and_doubled_case(self):
        with self.assertRaises(ValueError):
            self.new("book", self.rows)
        for row in [[B, 0, 7], [A, 1, 4], [C, True, 6], [C, 0, 10], [C, -1, 7]]:
            with self.assertRaises(ValueError):
                self.new("bad", [self.rows[0], row])

    def test_malformed_mask(self):
        for mask in [["SUPPORTED"], ["BAD"] * 3, "YES"]:
            with self.assertRaises(ValueError):
                c.project({"verdicts": mask}, 3)

    def test_pass_threshold_is_exact(self):
        case = {
            "original": 0,
            "threshold": 67,
            "other_items": 2,
            "members": {C: {"base": 1, "choice": 0}},
        }
        c.award(case, ["YES", "NO", "NO"])
        self.assertEqual(case["members"][C]["points"], 2)
        self.assertFalse(case["members"][C]["passed"])
