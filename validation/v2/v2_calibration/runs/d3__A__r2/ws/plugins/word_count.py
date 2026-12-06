from collections import Counter

NAME = "word_count"


def run(text, metrics):
    words = text.split()
    metrics["total_words"] = len(words)
    metrics["unique_words"] = len(set(words))
    metrics["top_words"] = Counter(words).most_common(5)
    return text
