from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

KB_PATH = Path(__file__).resolve().parents[2] / "data" / "knowledge_base.md"

def retrieve_context(query: str, top_k: int = 2):
    raw = KB_PATH.read_text(encoding="utf-8")
    chunks = [c.strip() for c in raw.split("\n## ") if c.strip()]
    if not chunks:
        return []
    docs = [c.replace("\n", " ") for c in chunks]
    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform(docs + [query])
    scores = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    ranked = scores.argsort()[::-1][:top_k]
    return [{"text": chunks[i][:650], "score": float(scores[i])} for i in ranked if scores[i] > 0]

def suggest_reply(query: str):
    contexts = retrieve_context(query)
    if contexts:
        source = "\n\n".join(c["text"] for c in contexts)
        answer = ("Thanks for contacting our support team. I understand your concern. "
                  "Based on our support guidance, here is the relevant information:\n\n"
                  f"{source}\n\nIf you share your order or account reference, our team can investigate further.")
    else:
        answer = ("Thanks for contacting our support team. We understand your concern and apologize for the inconvenience. "
                  "A support specialist will review the details and follow up with the next steps. "
                  "Please share any relevant order or account reference.")
    return {"suggestion": answer, "sources": contexts,
            "note": "Grounded demo retrieval + response template. Agent review is required before sending."}
