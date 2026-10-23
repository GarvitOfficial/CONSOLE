from __future__ import annotations
import re
from collections import Counter
from typing import Any, Dict, List

STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "aren't", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both",
    "but", "by", "can", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does",
    "doesn't", "doing", "don't", "down", "during", "each", "few", "for", "from", "further", "had",
    "hadn't", "has", "hasn't", "have", "haven't", "having", "he", "her", "here", "hers", "herself",
    "him", "himself", "his", "how", "i", "if", "in", "into", "is", "isn't", "it", "its", "itself",
    "let's", "me", "more", "most", "mustn't", "my", "myself", "no", "nor", "not", "of", "off",
    "on", "once", "only", "or", "other", "ought", "our", "ours", "ourselves", "out", "over",
    "own", "same", "she", "should", "shouldn't", "so", "some", "such", "than", "that", "the",
    "their", "theirs", "them", "themselves", "then", "there", "these", "they", "this", "those",
    "through", "to", "too", "under", "until", "up", "very", "was", "wasn't", "we", "were",
    "weren't", "what", "when", "where", "which", "while", "who", "whom", "why", "with", "won't",
    "would", "wouldn't", "you", "your", "yours", "yourself", "yourselves"
}

def clean_sentence(text: str) -> str:
    cleaned = re.sub(r"^[#\-\*\d\.\s]+", "", text).strip()
    return cleaned

def summarize_text(text: str, max_points: int = 5) -> Dict[str, Any]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return {
            "synopsis": "Empty document.",
            "key_points": [],
            "keywords": [],
            "total_sentences": 0,
        }

    # Extract sentences
    sentences = []
    for line in lines:
        if line.startswith("#"):
            continue
        # Split on sentence terminators while preserving content
        parts = re.split(r"(?<=[.!?])\s+", line)
        for p in parts:
            p_clean = clean_sentence(p)
            if len(p_clean.split()) >= 4:
                sentences.append(p_clean)

    if not sentences:
        # Fallback to lines if punctuation split yielded nothing
        sentences = [clean_sentence(l) for l in lines if len(clean_sentence(l).split()) >= 3]

    # Calculate word frequencies
    words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
    filtered_words = [w for w in words if w not in STOP_WORDS]
    word_freq = Counter(filtered_words)
    top_keywords = [w for w, _ in word_freq.most_common(8)]

    # Score each sentence
    sentence_scores: List[tuple[float, int, str]] = []
    for idx, sentence in enumerate(sentences):
        score = 0.0
        words_in_sent = re.findall(r"\b[a-zA-Z]{3,}\b", sentence.lower())
        for w in words_in_sent:
            score += word_freq.get(w, 0)
        
        # Position boost: early sentences in sections are often summaries
        if idx < 3:
            score *= 1.3

        if words_in_sent:
            normalized_score = score / len(words_in_sent)
            sentence_scores.append((normalized_score, idx, sentence))

    sentence_scores.sort(key=lambda x: x[0], reverse=True)
    selected = sorted(sentence_scores[:max_points], key=lambda x: x[1])
    key_points = [s[2] for s in selected]

    synopsis = key_points[0] if key_points else "No salient summary sentences identified."

    return {
        "synopsis": synopsis,
        "key_points": key_points,
        "keywords": top_keywords,
        "total_sentences": len(sentences),
    }
