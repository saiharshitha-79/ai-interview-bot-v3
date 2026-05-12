import json
import random

class QuestionGenerator:
    def __init__(self, questions_path='questions_bank.json'):
        self.questions_path = questions_path
        self.questions_data = self._load_questions()

    def _load_questions(self):
        try:
            with open(self.questions_path, 'r', encoding='utf-8') as f:
                return json.load(f)['questions']
        except FileNotFoundError:
            return []

    def get_questions_by_category(self, category, difficulty=None, limit=3):
        matched = [q for q in self.questions_data if category.lower() in q['category'].lower()]
        
        if difficulty:
            matched = [q for q in matched if q['difficulty'].lower() == difficulty.lower()]
            
        random.shuffle(matched)
        return matched[:limit]
        
    def get_single_dynamic_question(self, category, difficulty, asked_ids):
        """
        V3: Fetches a single question dynamically, ensuring it hasn't been asked yet.
        """
        matched = [q for q in self.questions_data if category.lower() in q['category'].lower() and q['id'] not in asked_ids]
        
        diff_matched = [q for q in matched if q['difficulty'].lower() == difficulty.lower()]
        
        if not diff_matched and matched:
            diff_matched = matched # Fallback if we run out of difficulty specific questions
            
        if diff_matched:
            return random.choice(diff_matched)
        return None

    def get_questions_from_skills(self, skills, limit=5):
        matched = []
        for skill in skills:
            for q in self.questions_data:
                if skill.lower() in q['category'].lower():
                    if q not in matched:
                        matched.append(q)
        
        if len(matched) < limit:
            hr_questions = self.get_questions_by_category("HR", limit=limit - len(matched))
            matched.extend(hr_questions)
            
        random.shuffle(matched)
        return matched[:limit]

    def get_all_categories(self):
        categories = set(q['category'] for q in self.questions_data)
        return list(categories)
