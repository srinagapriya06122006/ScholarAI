import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger("ScholarVerse.BlindReviewService")
logger.setLevel(logging.INFO)

class BlindReviewService:
    """
    Feature 1: Blind-Review & Bias-Mitigation Service.
    Redacts personally identifiable and protected demographic attributes
    from student scholarship applications during merit review.
    
    Protected Attributes Redacted at the API Level:
    - Candidate Full Name -> "Candidate #APP-{id}"
    - Email Address -> "identity-protected@scholarai.internal"
    - Mobile / Phone Number -> "Protected Attribute"
    - Gender -> "Protected Demographic Attribute"
    - Date of Birth / Age -> "Age / DOB Criteria Satisfied"
    - Religion -> "Protected Religious Attribute"
    - Residential Address / Door No / Street -> "Protected Domicile Information"
    - Supporting Documents / Certificate Files -> file_path set to None (Hidden in Blind Review)
    - Extracted Candidate Names in OCR JSON -> Redacted
    
    Merit Attributes Preserved for Objective Review:
    - Academic scores: 10th %, 12th %, CGPA, semester, arrears
    - Department, Degree, and Institution
    - Family Income & Income Eligibility Ceiling Compliance
    - Reservation / Quota qualification status (e.g., First Graduate: True)
    - Required Document Verification Status & OCR verified marks
    - Application submission date, status, history, and scholarship requirements
    """

    @staticmethod
    def redact_application_summary(app_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Redacts application dictionary for admin application list endpoint."""
        app_id = app_dict.get("id", "0")
        anonymous_id = f"Candidate #APP-{app_id}"

        redacted = dict(app_dict)
        redacted["is_blind_review"] = True
        redacted["anonymous_candidate_id"] = anonymous_id

        # Redact student object
        original_student = app_dict.get("student") or {}
        redacted["student"] = {
            "id": f"APP-{app_id}",
            "fullName": anonymous_id,
            "email": "identity-protected@scholarai.internal",
            "mobileNumber": "Protected Attribute",
            "college": original_student.get("college") or "Institution Verified",
            "degree": original_student.get("degree"),
            "department": original_student.get("department"),
            "cgpa": original_student.get("cgpa"),
            "annualIncome": original_student.get("annualIncome"),
            "category": original_student.get("category"),
            "state": "Zone / State Verified" if original_student.get("state") else None,
            "completionScore": original_student.get("completionScore", 0),
            "is_blind_mode": True
        }

        # Redact student name in snapshot if present
        if redacted.get("snapshot_data") and isinstance(redacted["snapshot_data"], dict):
            snapshot_copy = dict(redacted["snapshot_data"])
            if "student_name_snapshot" in snapshot_copy:
                snapshot_copy["student_name_snapshot"] = anonymous_id
            if "student_email_snapshot" in snapshot_copy:
                snapshot_copy["student_email_snapshot"] = "identity-protected@scholarai.internal"
            redacted["snapshot_data"] = snapshot_copy

        return redacted

    @staticmethod
    def redact_application_detail(app_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Redacts application dictionary for admin application detail endpoint."""
        app_id = app_dict.get("id", "0")
        anonymous_id = f"Candidate #APP-{app_id}"

        redacted = dict(app_dict)
        redacted["is_blind_review"] = True
        redacted["anonymous_candidate_id"] = anonymous_id

        original_student = app_dict.get("student") or {}
        redacted["student"] = {
            "id": f"APP-{app_id}",
            "fullName": anonymous_id,
            "email": "identity-protected@scholarai.internal",
            "dob": "Redacted for Bias Mitigation",
            "gender": "Protected Demographic Attribute",
            "religion": "Protected Religious Attribute",
            "mobileNumber": "Protected Attribute",
            "college": original_student.get("college"),
            "university": original_student.get("university"),
            "degree": original_student.get("degree"),
            "department": original_student.get("department"),
            "year": original_student.get("year"),
            "semester": original_student.get("semester"),
            "tenthPercentage": original_student.get("tenthPercentage"),
            "twelfthPercentage": original_student.get("twelfthPercentage"),
            "cgpa": original_student.get("cgpa"),
            "arrears": original_student.get("arrears"),
            "annualIncome": original_student.get("annualIncome"),
            "parentOccupation": "Economic Background Verified",
            "category": original_student.get("category"),
            "quota": original_student.get("quota") or "General",
            "disability": original_student.get("disability", False),
            "sportsQuota": original_student.get("sportsQuota", False),
            "firstGraduate": original_student.get("firstGraduate", False),
            "minority": original_student.get("minority", False),
            "state": "State / Domicile Criteria Verified",
            "age": "Age Criteria Satisfied",
            "completionScore": original_student.get("completionScore", 0),
            "is_blind_mode": True
        }

        # Redact personal identifiers in documents while preserving verification status & marks.
        # CRITICAL: In Blind-Review mode, file_path is set to None so the raw certificate
        # cannot be viewed or downloaded to prevent identity leaks.
        redacted_docs = []
        for doc in app_dict.get("documents", []):
            doc_copy = dict(doc)
            doc_type = doc_copy.get("document_type", "document")
            doc_copy["original_filename"] = "Protected Certificate"
            doc_copy["raw_file_path"] = None
            doc_copy["filename"] = f"{doc_type}_verified_audit.pdf"
            doc_copy["file_path"] = None  # Hide certificate file in Blind-Review mode
            doc_copy["is_blind_redacted"] = True

            extracted = doc_copy.get("extracted_data")
            if extracted:
                if isinstance(extracted, str):
                    try:
                        extracted = json.loads(extracted)
                    except Exception:
                        extracted = {}
                if isinstance(extracted, dict):
                    extracted_copy = dict(extracted)
                    # Mask personal identifiers
                    if "name" in extracted_copy:
                        extracted_copy["name"] = anonymous_id
                    if "father_name" in extracted_copy:
                        extracted_copy["father_name"] = "Identity Protected"
                    if "door_no" in extracted_copy:
                        extracted_copy["door_no"] = "Protected"
                    if "street" in extracted_copy:
                        extracted_copy["street"] = "Protected"
                    if "village" in extracted_copy:
                        extracted_copy["village"] = "Protected"
                    if "roll_no" in extracted_copy:
                        extracted_copy["roll_no"] = f"REG-****{str(app_id)[-2:]}"
                    doc_copy["extracted_data"] = extracted_copy

            redacted_docs.append(doc_copy)
        redacted["documents"] = redacted_docs

        # Redact student references in history
        history_list = []
        for h in app_dict.get("history", []):
            h_copy = dict(h)
            if h_copy.get("action_by") == "Student":
                h_copy["action_by"] = "Candidate"
            history_list.append(h_copy)
        redacted["history"] = history_list

        logger.info(f"[BlindReview] Successfully redacted protected attributes and hidden certificate files for application #{app_id}.")
        return redacted
