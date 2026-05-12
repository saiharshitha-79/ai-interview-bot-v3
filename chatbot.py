import json
import random
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import nltk
from nltk.stem.porter import PorterStemmer

# Ensure nltk packages are downloaded by the end user (or we handle it here)
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

class ChatbotManager:
    def __init__(self, intents_path='intents.json'):
        self.intents_path = intents_path
        self.vectorizer = TfidfVectorizer(lowercase=True, stop_words='english')
        self.stemmer = PorterStemmer()
        self.intents_data = self._load_intents()
        self.X = None
        self.tags = []
        self._train()

    def _load_intents(self):
        with open(self.intents_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _train(self):
        corpus = []
        self.tags = []
        for intent in self.intents_data['intents']:
            for pattern in intent['patterns']:
                # Simple tokenization and stemming is handled by TFIDF but we can leave it default
                corpus.append(pattern)
                self.tags.append(intent['tag'])
        
        if corpus:
            self.X = self.vectorizer.fit_transform(corpus)

    def get_response(self, user_input):
        if not self.X is not None:
            return "I am not properly initialized yet."

        user_vec = self.vectorizer.transform([user_input])
        similarities = cosine_similarity(user_vec, self.X)
        
        max_sim = similarities.max()
        if max_sim > 0.2: # Threshold for understanding
            best_idx = similarities.argmax()
            matched_tag = self.tags[best_idx]
            
            for intent in self.intents_data['intents']:
                if intent['tag'] == matched_tag:
                    return random.choice(intent['responses'])
        
        # Fallback
        for intent in self.intents_data['intents']:
            if intent['tag'] == 'fallback':
                return random.choice(intent['responses'])
        return "I didn't understand that."
