import re

class DocumentClassificationAgent:
    """
    Agent: Document Classification Agent
    Purpose: Classifies the uploaded file based on rule-based keyword patterns.
    """
    def __init__(self):
        # Specific keywords and layout patterns for classification mapping
        self.rules = {
            "aadhaar": [
                "government of india", "unique identification", 
                "aadhaar", "enrollment no", "enrolment no"
            ],
            "income": [
                "income certificate", "annual income", "family income",
                "total annual income", "income from all sources", "parents income",
                "annual gross income"
            ],
            "community": [
                "community certificate", "scheduled caste", "backward class", 
                "most backward class", "mbc", "obc", "caste certificate"
            ],
            "tenth": [
                "secondary school leaving", "sslc", "ssl certificate", "class x", "class 10"
            ],
            "twelfth": [
                "higher secondary", "hsc", "h.s.c", "class xii", "class 12"
            ],
            "college": [
                "statement of grades", "grades", "provisional certificate", 
                "consolidated mark", "semester", "cgpa", "sgpa", "transcript", 
                "grade point", "sona college", "student id card", "identity card", "roll number", "roll no", "valid uptol", "student identity card"
            ],
            "disability": [
                "certificate of disability", "disability", "disabilities",
                "medical board", "rights of persons with disabilities",
                "udid", "locomotor disability", "permanent disability assessment",
                "benchmark disability"
            ],
            "sportsQuota": [
                "sports development authority", "sdat", "sports certificate", "certificate of merit",
                "merit certificate", "sports quota", "national championship", "state championship",
                "inter-university", "inter university", "gold medal", "silver medal", "bronze medal",
                "medalist", "athletics", "tournament", "athletic representation", "sports association",
                "sports meet", "sports council", "sports federation", "sgfi", "aiu", "games",
                "badminton", "cricket", "football", "basketball", "volleyball", "kabaddi", "hockey",
                "sports merit", "sports board"
            ],
            "firstGraduate": [
                "first graduate certificate", "first generation graduate", "first graduate",
                "first-graduate", "no graduate in family", "higher education (j2) department",
                "first generation", "degree in family", "family members has graduated",
                "first college graduate", "non-graduate family", "first graduate scheme",
                "g.o. (ms) no. 85"
            ],
            "ncc": [
                "national cadet corps", "ncc", "directorate general ncc",
                "cadet", "c certificate", "b certificate", "battalion", "suo"
            ],
            "nss": [
                "national service scheme", "nss", "special camping programme",
                "nss volunteer", "nss merit certificate", "240 hours"
            ],
            "minority": [
                "minority certificate", "religious minority", "linguistic minority",
                "minority community", "national commission for minorities"
            ]
        }

    def classify(self, text: str, expected_type: str = None) -> str:
        text_lower = text.lower()
        scores = {}

        for doc_type, keywords in self.rules.items():
            matches = 0
            for kw in keywords:
                if kw in text_lower:
                    matches += 1
            scores[doc_type] = matches

        # If expected_type is provided and has matches, favor expected_type
        if expected_type and expected_type in scores and scores[expected_type] > 0:
            best_type, max_score = max(scores.items(), key=lambda x: x[1])
            if best_type != expected_type:
                # Disambiguate common overlapping terms
                if expected_type == "firstGraduate" and any(k in text_lower for k in ("first graduate", "first-graduate", "no graduate", "higher education")):
                    return "firstGraduate"
                if expected_type in ("sportsQuota", "sports") and any(k in text_lower for k in ("sports", "merit", "athletic", "championship", "tournament", "games")):
                    return "sportsQuota"
                if scores[expected_type] >= max_score - 1:
                    return expected_type
            else:
                return expected_type

        # Find the type with highest matches
        best_type, max_score = max(scores.items(), key=lambda x: x[1])

        # Require at least 1 keyword match to classify; otherwise Unknown
        if max_score > 0:
            return best_type
        return "Unknown"
