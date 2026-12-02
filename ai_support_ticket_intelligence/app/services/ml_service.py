from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

TRAINING = [
    ("My payment was charged twice and I need a refund", "Billing"),
    ("I cannot pay using my credit card", "Billing"),
    ("The invoice amount is incorrect", "Billing"),
    ("My order has not arrived yet", "Delivery"),
    ("Where is my parcel? It is delayed", "Delivery"),
    ("Tracking says shipped but package is missing", "Delivery"),
    ("I want to return this damaged product", "Returns"),
    ("Please cancel my order and refund me", "Returns"),
    ("How can I exchange the wrong size", "Returns"),
    ("I cannot sign in to my account", "Account"),
    ("Please reset my password", "Account"),
    ("My profile email address needs changing", "Account"),
    ("The app crashes when I open it", "Technical"),
    ("The website is showing an error", "Technical"),
    ("I cannot upload a file because the page freezes", "Technical"),
    ("I have a question about your subscription plan", "General"),
    ("Can you explain the warranty policy?", "General"),
    ("I need help understanding the product features", "General"),
]

_pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2), stop_words="english")),
    ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced"))
])
_pipeline.fit([x[0] for x in TRAINING], [x[1] for x in TRAINING])

def analyze_ticket(text: str):
    category = _pipeline.predict([text])[0]
    lower = text.lower()
    negative_words = ["angry", "frustrated", "terrible", "disappointed", "unacceptable", "never", "worst", "ridiculous", "nobody"]
    positive_words = ["thanks", "thank you", "great", "excellent", "happy", "appreciate"]
    neg = sum(w in lower for w in negative_words)
    pos = sum(w in lower for w in positive_words)
    sentiment = "Negative" if neg > pos else ("Positive" if pos > neg else "Neutral")
    urgent_words = ["urgent", "immediately", "asap", "fraud", "charged twice", "blocked", "cannot access", "emergency"]
    urgency = sum(w in lower for w in urgent_words)
    priority = "Critical" if urgency >= 2 else ("High" if urgency == 1 or (sentiment == "Negative" and len(text) > 100) else "Medium")
    return {
        "category": category,
        "sentiment": sentiment,
        "priority": priority,
        "confidence_note": "Demo model trained on a small synthetic sample; verify predictions before acting."
    }
