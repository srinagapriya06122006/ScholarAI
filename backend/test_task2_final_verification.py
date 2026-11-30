import sys
import os

# Set UTF-8 encoding for Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "app"))
sys.path.insert(0, os.path.dirname(__file__))

from app.database import SessionLocal
from app import models
from app.services.acceptance_effort_service import AcceptanceEffortService

def run_task2_verification():
    db = SessionLocal()
    try:
        print("=" * 80)
        print("SCHOLARAI TASK 2: FINAL QUALITY REVIEW & RIGOROUS VERIFICATION")
        print("=" * 80)

        # 1. Total Schemes and Users Check
        total_sch = db.query(models.Scholarship).count()
        total_users = db.query(models.User).count()
        total_apps = db.query(models.Application).count()
        print(f"[*] Database Counts: {total_sch} Scholarships, {total_users} Users, {total_apps} Applications")

        # 2. Model Training and Validation Check (Requirement 2 & Point 2)
        print("\n--- Point 2: Logistic Regression Model Training & Validation ---")
        model_metrics = AcceptanceEffortService.train_and_validate_model(db)
        print(f"Status: {model_metrics.get('status')}")
        print(f"Training Accuracy: {model_metrics.get('training_accuracy')}%")
        print(f"Log Loss: {model_metrics.get('log_loss')}")
        print(f"Resolved Decisions Used in Training (Approved + Rejected): {model_metrics.get('resolved_count')}")
        print(f"Pending Applications Strictly Excluded: {model_metrics.get('pending_count')}")
        print(f"Learned Feature Weights [w0(bias), w1(acad), w2(need), w3(docs), w4(comp)]:")
        print(f"  {AcceptanceEffortService._model_cache.get('weights')}")
        assert model_metrics.get('resolved_count') == 23, "Resolved count should be exactly 23"
        assert model_metrics.get('pending_count') == 62, "Pending count should be exactly 62"

        # 3. Test on Actual Student User
        # Find a student who has applications and profile
        student_app = db.query(models.Application).first()
        test_user_id = student_app.user_id if student_app else 1
        test_user = db.query(models.User).filter(models.User.id == test_user_id).first()
        test_prof = db.query(models.UserProfile).filter(models.UserProfile.user_id == test_user_id).first()
        
        print(f"\n--- Testing Evaluation on Active Student (User ID: {test_user_id}, Name: {test_user.fullName if test_user else 'Student'}) ---")
        print(f"Student CGPA: {test_prof.cgpa if test_prof else 'N/A'}")
        print(f"Student Income: {test_prof.annualIncome if test_prof else 'N/A'}")
        print(f"Student Degree: {test_prof.degree if test_prof else 'N/A'}")

        # Run master orchestrator
        data = AcceptanceEffortService.get_student_prioritized_scholarships(db, test_user_id)
        summary = data["summary"]
        scholarships = data["scholarships"]

        # 4. Verify Point 1: Evaluated, Eligible, Ineligible, Already Applied
        print("\n--- Point 1: Evaluated, Eligible, Ineligible & Applied Schemes ---")
        print(f"Total Evaluated: {summary['total_evaluated']}")
        print(f"Total Eligible: {summary['total_eligible']}")
        print(f"Total Ineligible: {summary['total_ineligible']}")
        print(f"Already Applied: {summary['already_applied_count']}")
        print(f"Sum (Eligible + Ineligible): {summary['total_eligible'] + summary['total_ineligible']} == {summary['total_evaluated']}")
        assert summary['total_evaluated'] == total_sch, f"Evaluated should match total scholarships ({total_sch})"
        assert summary['total_eligible'] + summary['total_ineligible'] == summary['total_evaluated']

        # 5. Verify Point 3: Approved, Rejected, Pending counts displayed separately
        print("\n--- Point 3: Approved, Rejected, Pending Breakdown (First 5 Schemes) ---")
        for sch in scholarships[:5]:
            comp = sch["competition"]
            print(f"Scheme #{sch['id']} [{sch['scholarship_name'][:35]}...]:")
            print(f"  Approved: {comp['selected']} | Rejected: {comp['rejected']} | Pending: {comp['pending']} | Total: {comp['total_applicants']} | Quota: {comp['award_quota']}")
            print(f"  Hist Selection Rate: {sch['historical_selection_rate']}% vs Individual Prob: {sch['acceptance_probability']}%")
            assert comp['selected'] + comp['rejected'] + comp['pending'] == comp['total_applicants'], "Breakdown counts must sum to total"

        # 6. Verify Point 4: Deadlines checked against current date
        print("\n--- Point 4: Deadline Status & Application Lockout (Nov 2026 Evaluation) ---")
        expired_count = sum(1 for s in scholarships if s["is_expired"])
        renewal_count = sum(1 for s in scholarships if s["is_renewal"])
        open_count = sum(1 for s in scholarships if not s["is_expired"] and not s["is_renewal"])
        print(f"Expired / Closed Schemes: {expired_count}")
        print(f"Renewal Cycles: {renewal_count}")
        print(f"Open / Upcoming / Rolling Schemes: {open_count}")

        # Verify expired schemes have can_apply=False and status_label="Application Closed"
        for s in scholarships:
            if s["is_expired"]:
                assert s["can_apply"] is False, f"Expired scheme {s['scholarship_name']} must not allow application"
                assert s["deadline_label"] == "Application Closed", f"Expired scheme must have deadline_label='Application Closed'"
            if s["is_already_applied"]:
                assert s["can_apply"] is False, f"Already applied scheme must not allow re-application"

        print("✔ Deadline evaluation verified: Expired schemes locked down with can_apply=False, status_label='Application Closed'.")

        # 7. Verify Point 5: Top Profile Strength
        print("\n--- Point 5: Top Profile Strength Verification ---")
        actual_max_strength = max(s["profile_strength"] for s in scholarships if s["is_eligible"])
        print(f"Calculated Max Eligible Strength: {actual_max_strength}")
        print(f"Summary Top Profile Strength: {summary['top_profile_strength']}")
        assert summary["top_profile_strength"] == actual_max_strength, "Top profile strength must equal highest eligible scheme score"

        # Check financial score clamped in [0, 25]
        for s in scholarships:
            f_score = s["strength_breakdown"]["financial"]
            assert 0.0 <= f_score <= 25.0, f"Financial score {f_score} must be between 0 and 25"

        print("✔ Profile strength verified: Per-scheme calculation confirmed, financial score clamped [0, 25], top strength matches max.")

        # 8. Verify Point 6: Calculation Explainability & Missing Documents
        print("\n--- Point 6: Explainable Reasoning & Missing Documents Verification ---")
        sample = scholarships[0]
        print(f"Sample Top Scheme: {sample['scholarship_name']}")
        print(f"Priority: {sample['priority']} ({sample['priority_action']})")
        print(f"Missing Docs: {sample['effort']['missing_docs']}")
        print(f"Deadline Urgency: {sample['effort']['deadline_urgency']}")
        print("Insights Provided:")
        for ins in sample["why_recommended"]:
            print(f"  • {ins}")
        assert len(sample["why_recommended"]) >= 4, "Must provide comprehensive explainable insights"

        print("\n" + "=" * 80)
        print("ALL VERIFICATION CHECKS PASSED SUCCESSFULLY (8/8 CRITERIA SATISFIED)")
        print("=" * 80)

    finally:
        db.close()

if __name__ == "__main__":
    run_task2_verification()
