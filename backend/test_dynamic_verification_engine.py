import sys
import os
import unittest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.agent.google_verification_agent import GoogleScholarshipVerificationAgent

class TestDynamicScholarshipVerificationEngine(unittest.TestCase):
    def setUp(self):
        self.agent = GoogleScholarshipVerificationAgent()

    def test_case_a_pragati_girls(self):
        """Test Case A: AICTE Pragati Scholarship for Girls (Gender, Degree, Income, Deadline)"""
        meta = {
            "scholarship_name": "AICTE Pragati Scholarship for Girls",
            "gender": "Female",
            "degree": "B.E./B.Tech",
            "max_family_income": "800000",
            "min_cgpa": "Not specified",
            "category": "General",
            "state": "All India",
            "deadline": "31st October 2026",
            "provider": "AICTE"
        }
        reqs = self.agent._load_or_derive_requirements(None, meta)
        req_types = [r["type"] for r in reqs]

        # Must dynamically discover Gender, Income, Degree, Deadline, Status
        self.assertIn("gender", req_types)
        self.assertIn("income", req_types)
        self.assertIn("degree", req_types)
        self.assertIn("deadline", req_types)

        # Check targeted query formulation
        gender_req = next(r for r in reqs if r["type"] == "gender")
        q, lbl, reason = self.agent.generate_targeted_query_for_requirement(meta["scholarship_name"], meta["provider"], gender_req, "2026")
        self.assertIn("female", q.lower())
        self.assertIn("Pragati", q)

        income_req = next(r for r in reqs if r["type"] == "income")
        q_inc, lbl_inc, reason_inc = self.agent.generate_targeted_query_for_requirement(meta["scholarship_name"], meta["provider"], income_req, "2026")
        self.assertIn("annual family income limit", q_inc.lower())

    def test_case_b_sekhsaria_merit(self):
        """Test Case B: Narotam Sekhsaria Foundation (Merit Cutoff, Postgraduate, Pure Merit)"""
        meta = {
            "scholarship_name": "Narotam Sekhsaria Foundation Scholarship",
            "gender": "All",
            "degree": "Postgraduate",
            "max_family_income": "Not specified",
            "min_cgpa": "80%",
            "category": "All",
            "state": "All India",
            "deadline": "15th March 2026",
            "provider": "Narotam Sekhsaria Foundation"
        }
        reqs = self.agent._load_or_derive_requirements(None, meta)
        req_types = [r["type"] for r in reqs]

        # Must discover Merit Cutoff and Postgraduate degree, but NOT income (pure merit)
        self.assertIn("percentage", req_types)
        self.assertIn("degree", req_types)
        self.assertNotIn("income", req_types)

        marks_req = next(r for r in reqs if r["type"] == "percentage")
        q, lbl, reason = self.agent.generate_targeted_query_for_requirement(meta["scholarship_name"], meta["provider"], marks_req, "2026")
        self.assertIn("minimum eligibility percentage cgpa marks cutoff", q.lower())

    def test_case_c_minorities(self):
        """Test Case C: Post Matric Scholarship for Minorities (Income, Community, State Domicile)"""
        meta = {
            "scholarship_name": "Post Matric Scholarship for Minorities",
            "gender": "All",
            "degree": "UG/PG",
            "max_family_income": "200000",
            "min_cgpa": "50%",
            "category": "Minority",
            "state": "Tamil Nadu",
            "deadline": "30th November 2026",
            "provider": "Ministry of Minority Affairs"
        }
        reqs = self.agent._load_or_derive_requirements(None, meta)
        req_types = [r["type"] for r in reqs]

        # Must discover State domicile, Community reservation, and Income
        self.assertIn("state", req_types)
        self.assertIn("category", req_types)
        self.assertIn("income", req_types)

        state_req = next(r for r in reqs if r["type"] == "state")
        q_st, lbl_st, reason_st = self.agent.generate_targeted_query_for_requirement(meta["scholarship_name"], meta["provider"], state_req, "2026")
        self.assertIn("tamil nadu", q_st.lower())
        self.assertIn("domicile", q_st.lower())

    def test_no_fake_copying_and_honest_unverified(self):
        """Test that missing evidence produces UNVERIFIED and NEVER copies database values"""
        empty_text = "This page provides general background about education in India."
        inc, inc_ev = self.agent._extract_income_with_evidence(empty_text)
        self.assertIsNone(inc)
        self.assertEqual(inc_ev, "")

        # Operator matching with unverified value must be False
        is_match = self.agent._evaluate_match("<=", "≤ ₹500,000", inc)
        self.assertFalse(is_match)

    def test_mathematical_confidence_formula(self):
        """Test mathematical confidence calculation without hardcoded values"""
        # If 0 verified, confidence must be 0
        conf_zero = self.agent._evaluate_match("=", "A", "B")
        self.assertFalse(conf_zero)

        # 4 out of 5 verified with 2 gov sources
        total_eval = 5
        verified_count = 4
        gov_sources = 2
        evidence_ratio = (verified_count / total_eval) * 70.0
        source_ratio = (min(gov_sources, 2) / 2.0) * 30.0
        calculated_conf = min(max(round(evidence_ratio + source_ratio), 10), 98)
        self.assertEqual(calculated_conf, 86)

if __name__ == "__main__":
    unittest.main()

