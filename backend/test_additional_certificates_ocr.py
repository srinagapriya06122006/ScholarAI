import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.agent.ocr_agent import TesseractOCREngine, is_placeholder_name
from app.agent.verification_agent import VerificationAgent

class TestAdditionalCertificatesOCR(unittest.TestCase):
    def setUp(self):
        self.engine = TesseractOCREngine()
        self.verifier = VerificationAgent(db=None)
        self.uploads_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")

    def test_placeholder_name_detection(self):
        # Dummy names from user uploaded testing certificates must be recognized
        self.assertTrue(is_placeholder_name("FRGFRG"))
        self.assertTrue(is_placeholder_name("MAAA"))
        self.assertTrue(is_placeholder_name("xxxxx"))
        self.assertTrue(is_placeholder_name("dummy"))
        self.assertTrue(is_placeholder_name("ASDF"))
        # Real names must NOT be flagged as placeholders
        self.assertFalse(is_placeholder_name("Srinath S"))
        self.assertFalse(is_placeholder_name("K. Senthil Kumar"))
        self.assertFalse(is_placeholder_name("Kavya R"))

    def test_sports_quota_certificate_ocr(self):
        fpath = os.path.join(self.uploads_dir, "89_sportsQuota.png")
        if not os.path.exists(fpath):
            self.skipTest("89_sportsQuota.png not found")
        res = self.engine.extract_text(fpath, "sportsQuota")
        self.assertEqual(res.get("status"), "success")
        self.assertIn("SDAT-TN-2023-00491", res.get("certificate_no", ""))
        self.assertIn("Athletics", res.get("sport_name", ""))
        self.assertIn("Gold Medalist", res.get("achievement", ""))
        self.assertIn("State Championship", res.get("competition_level", ""))
        self.assertEqual(res.get("sports_status"), "Eligible Sports Quota")
        # Ensure dummy name "FRGFRG" is not returned as student name
        self.assertIsNone(res.get("name"))

    def test_first_graduate_certificate_ocr(self):
        fpath = os.path.join(self.uploads_dir, "89_firstGraduate.png")
        if not os.path.exists(fpath):
            self.skipTest("89_firstGraduate.png not found")
        res = self.engine.extract_text(fpath, "firstGraduate")
        self.assertEqual(res.get("status"), "success")
        self.assertIn("FG-TN-2023-88319", res.get("certificate_no", ""))
        self.assertIn("Tamil Nadu", res.get("district", ""))
        self.assertEqual(res.get("first_graduate_status"), "Verified First Graduate")
        # Ensure dummy name "FRGFRG" is not returned as student name
        self.assertIsNone(res.get("name"))

    def test_ncc_certificate_ocr(self):
        fpath = os.path.join(self.uploads_dir, "87_ncc.png")
        if not os.path.exists(fpath):
            self.skipTest("87_ncc.png not found")
        res = self.engine.extract_text(fpath, "ncc")
        self.assertEqual(res.get("status"), "success")
        self.assertIn("Ncc/TN/2023/C-0842", res.get("certificate_no", ""))
        self.assertIn("1 (TN) CTC NCC", res.get("unit", ""))
        self.assertIn("Certificate", res.get("cert_type", ""))
        self.assertEqual(res.get("ncc_status"), "Eligible NCC Cadet")
        # Ensure dummy name "MAAA" is not returned as student name
        self.assertIsNone(res.get("name"))

    def test_verification_agent_name_matcher(self):
        # Mismatches between real name and placeholder names should evaluate to True (match allowed)
        self.assertTrue(self.verifier._names_match("Srinath S", "FRGFRG"))
        self.assertTrue(self.verifier._names_match("Srinath S", "MAAA"))
        self.assertTrue(self.verifier._names_match("Srinath S", "Verified Candidate"))
        self.assertTrue(self.verifier._names_match("Srinath S", "Srinath S"))

if __name__ == "__main__":
    unittest.main()

