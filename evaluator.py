from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re

class AnswerEvaluator:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(stop_words='english')

    def evaluate(self, user_answer, expected_answer, keywords=[], time_taken_sec=0):
        """
        Evaluates the user's answer and calculates the Composite IRQ Score.
        Includes Anti-Cheat logic.
        """
        # Edge case: Empty answer
        if not user_answer.strip():
            return {
                "score": 0, "score_text": "0/10", "feedback": "You did not provide an answer.",
                "missing_keywords": keywords, "is_cheat": False
            }

        # 1. Anti-Cheat Engine (WPM Calculation)
        word_count = len(user_answer.split())
        wpm = (word_count / max(time_taken_sec, 1)) * 60
        is_cheat = False
        
        # If they typed more than 150 WPM and it's a substantive answer, flag as cheat
        if wpm > 150 and word_count > 15:
            return {
                "score": 0, "score_text": "0/10 (FLAGGED)", 
                "feedback": f"🚨 ANTI-CHEAT FLAG: Unrealistic typing speed detected ({int(wpm)} WPM). Answers copy-pasted from external sources are invalidated.",
                "missing_keywords": [], "is_cheat": True
            }

        # 2. Semantic Similarity
        corpus = [expected_answer, user_answer]
        try:
            tfidf_matrix = self.vectorizer.fit_transform(corpus)
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        except ValueError:
            similarity = 0.0

        raw_score = similarity * 10
        base_score = min(max(int(round(raw_score + 1.5)), 1), 10) 

        # 3. Vocabulary Richness
        unique_words = len(set(user_answer.lower().split()))
        if unique_words > 30 and base_score < 10:
            base_score += 1 # Bonus for rich vocabulary

        # 4. Hesitation Penalty
        if time_taken_sec > 180 and base_score > 1:
            base_score -= 1 # Took too long
            
        final_score = min(max(base_score, 1), 10)

        # Keyword matching
        user_lower = user_answer.lower()
        missing_kw = [kw for kw in keywords if kw.lower() not in user_lower]
        found_kw = [kw for kw in keywords if kw.lower() in user_lower]

        if len(found_kw) == len(keywords) and len(keywords) > 0 and final_score < 8:
            final_score += 2
            final_score = min(final_score, 10)

        feedback = []
        if time_taken_sec > 180:
            feedback.append("⏱️ Hesitation penalty applied (-1 pt). Try to answer more concisely within 3 minutes.")
        
        if final_score >= 8:
            feedback.append("Excellent answer! You captured the core concepts well.")
        elif final_score >= 5:
            feedback.append("Good start, but you could add more detail.")
        else:
            feedback.append("Your answer missed key concepts. Try to be more specific.")

        return {
            "score": final_score,
            "score_text": f"{final_score}/10",
            "feedback": " ".join(feedback),
            "missing_keywords": missing_kw,
            "is_cheat": False
        }
