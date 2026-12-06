NAME = "word_count"


def run(text, stats):
    words = text.split()
    stats["word_count"] = len(words)
    stats["unique_words"] = len(set(words))
    return text
