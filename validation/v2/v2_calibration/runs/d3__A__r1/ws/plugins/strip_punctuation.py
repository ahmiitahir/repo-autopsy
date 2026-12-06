import string

NAME = "strip_punctuation"
_TABLE = str.maketrans("", "", string.punctuation)


def run(text, stats):
    return text.translate(_TABLE)
