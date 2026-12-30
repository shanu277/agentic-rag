import re

import config
from tools import get_project

GREETING_WORDS = ["hi", "hii", "hiii", "hello", "helo", "hey", "heyy", "hlo", "namaste", "namaskar", "morning", "afternoon", "evening"]
THANKS_WORDS = ["thanks", "thank", "thankyou", "thx", "shukriya", "dhanyavad"]
BYE_WORDS = ["bye", "goodbye", "night"]
SMALL_TALK = ["how are you", "how are you doing", "kaise ho", "kya haal hai", "whats up", "what's up"]
FILLER_WORDS = ["there", "you", "so", "much", "very", "a", "lot", "ji", "bot", "team", "everyone", "sir", "bhai", "ok", "okay", "and", "good"]

def split_into_words(text):
    words = []
    for word in text.lower().split():
        words.append(word.strip("?,.!:;()\"'")) #It only strips punctuation from each word’s ends, not from the middle.
    return words


def check_question(question):
    if len(question) > config.MAX_QUESTION_LENGTH:
        return f"Please shorten your question to {config.MAX_QUESTION_LENGTH} characters or less."

    for project_id in re.findall(r"\bHL-[A-Z0-9-]*[A-Z0-9]", question.upper()):
        if "error" in get_project(project_id):
            return f"Project not found: {project_id}"
    return ""


def get_greeting_reply(question):
    text = " ".join(split_into_words(question.replace("\u2019", "'").replace(",", " ")))
    had_small_talk = False
    for phrase in sorted(SMALL_TALK, key=len, reverse=True):
        if phrase in text:
            had_small_talk = True
            text = text.replace(phrase, " ")

    words = text.split()
    for word in words:
        if word not in GREETING_WORDS + THANKS_WORDS + BYE_WORDS + FILLER_WORDS:
            return ""  # there is more than a greeting, so answer it as a question

    for word in words:
        if word in THANKS_WORDS:
            return config.THANKS_REPLY
    for word in words:
        if word in BYE_WORDS:
            return config.BYE_REPLY
    for word in words:
        if word in GREETING_WORDS:
            return config.GREETING_REPLY
    return config.GREETING_REPLY if had_small_talk else ""


def is_off_topic(chunks):
    """True if the search found nothing close enough to the question."""
    for chunk in chunks:
        if chunk["score"] >= config.MIN_SCORE:
            return False
    return True


def reveals_rules(answer, rules):
    """True if the answer copies 8 words in a row from the assistant's own rules."""
    rule_text = " ".join(split_into_words(rules.replace(config.REFUSAL, " ")))
    words = split_into_words(answer.replace(config.REFUSAL, " "))
    for i in range(len(words) - 7):
        if " ".join(words[i:i + 8]) in rule_text:
            return True
    return False


if __name__ == "__main__":
    print("Normal question:", check_question("What does Habilelabs do?"))
    print("Greeting:", get_greeting_reply("Hi, good morning!"))
    print("600 letters:", check_question("a" * 600))
    print("Wrong project id:", check_question("What is the status of HL-2099-001?"))
