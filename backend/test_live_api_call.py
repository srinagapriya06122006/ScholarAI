import sys
import os
import requests
import json

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "app"))
sys.path.insert(0, os.path.dirname(__file__))

from app.database import SessionLocal
from app import models
from app.auth import create_access_token

def test_api():
    db = SessionLocal()
    try:
        # Find active student
        student = db.query(models.User).filter(models.User.role == "student").first()
        if not student:
            print("No student user found!")
            return
        
        token = create_access_token(subject=student.email, role=student.role, extra_claims={"id": student.id})
        headers = {"Authorization": f"Bearer {token}"}

        url = "http://127.0.0.1:8000/api/v1/scholarships/prioritized-analysis"
        res = requests.get(url, headers=headers)
        print(f"HTTP Status: {res.status_code}")
        if res.status_code != 200:
            print(f"Response: {res.text}")
            return
        
        data = res.json()
        summary = data["summary"]
        print("SUMMARY RESPONSE:")
        print(json.dumps(summary, indent=2))
        
        schs = data["scholarships"]
        print(f"\nTotal Scholarships in payload: {len(schs)}")
        print("\nTop 3 Recommended Scholarships:")
        for i, s in enumerate(schs[:3], 1):
            print(f"\n#{i}: {s['scholarship_name']}")
            print(f"    Provider: {s['provider']}")
            print(f"    Amount: {s['amount']}")
            print(f"    Priority: {s['priority']} ({s['priority_action']})")
            print(f"    Personal Acceptance Probability: {s['acceptance_probability']}%")
            print(f"    Historical Selection Rate: {s['historical_selection_rate']}%")
            print(f"    Profile Strength: {s['profile_strength']}/100")
            print(f"    Competition: {s['competition']['level']} ({s['competition']['total_applicants']} applicants, {s['competition']['selected']} approved, {s['competition']['rejected']} rejected, {s['competition']['pending']} pending)")
            print(f"    Deadline: {s['deadline']} ({s['deadline_label']}) - Expired: {s['is_expired']}, Can Apply: {s['can_apply']}")
            print(f"    Why Recommended:")
            for insight in s['why_recommended'][:3]:
                print(f"      - {insight}")

    finally:
        db.close()

if __name__ == "__main__":
    test_api()
