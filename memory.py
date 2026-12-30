import json
import os

import config
#words that suggest a question depends on earlier conversation
FOLLOW_UP_WORDS = ["it", "its", "they", "them", "their", "that", "this", "those", "there", "he", "she",
                   "isme", "ismein", "iska", "iski", "iske", "usme", "usmein", "uska", "uski", "uske", "unka", "unki", "unke", "inka", "inki", "inke"]
#end fact extraction or conversation-history search.
STOP_WORDS = ["and", "but", "i", "i'm", "in", "at", "for", "from", "not", "what", "team", "hai", "kya"]


def keep_last_turns(messages, turns):
    if turns == 0:
        return []

    history = []
    for message in messages[-turns * 2:]: #user+assistant
        history.append({"role": message["role"], "text": message["text"][:1000]})
    return history


def is_follow_up(question):
    words = question.lower().replace("?", " ").replace(",", " ").replace(".", " ").split()
    for word in words:
        if word in FOLLOW_UP_WORDS:
            return True
    return False


def build_search_question(question, history):
    search_question = question
    current_question = question
    for message in reversed(history):
        if not is_follow_up(current_question):
            break
        if message["role"] == "user":
            current_question = message["text"]
            search_question = current_question + " " + search_question
    return search_question


def get_words_after(text, phrase):
    position = text.lower().find(phrase)
    if position == -1:
        return ""

    found = []
    for word in text[position + len(phrase):].split():
        clean_word = word.strip("?,.!:;()\"'")
        if clean_word.lower() in STOP_WORDS or len(found) == 4:
            break
        found.append(clean_word)
        if word[-1] in ",.!?;":
            break
    return " ".join(found)[:40]


def find_user_facts(text):
    text = text.replace("\u2019", "'")
    facts = {}

    name = get_words_after(text, "my name is ") or get_words_after(text, "mera naam ")
    if name:
        facts["name"] = name

    role = get_words_after(text, "i work as a ") or get_words_after(text, "i work as an ")
    if role:
        facts["role"] = role

    team = get_words_after(text, "i'm in the ") or get_words_after(text, "i am in the ")
    if team and team.lower() + " team" in text.lower():
        facts["team"] = team
    return facts


def load_memory():
    if not os.path.exists(config.USER_MEMORY_FILE):
        return {}
    with open(config.USER_MEMORY_FILE, encoding="utf-8") as file:
        return json.load(file)


def save_memory(facts):
    with open(config.USER_MEMORY_FILE, "w", encoding="utf-8") as file:
        json.dump(facts, file, ensure_ascii=False, indent=2)


def describe_facts(facts):
    if not facts:
        return ""
    parts = []
    for key, value in facts.items():
        parts.append(f"{key} = {value}")
    return "Known facts about the user: " + ", ".join(parts) + "."


if __name__ == "__main__":
    messages = [
        {"role": "user", "text": "Where should an app store its config?"},
        {"role": "assistant", "text": "In environment variables."},
        {"role": "user", "text": "What did we do for NBFC X?"},
        {"role": "assistant", "text": "A loan platform."},
        {"role": "user", "text": "How long did it take?"},
        {"role": "assistant", "text": "16 weeks."},
    ]
    print("Last 1 turn:", keep_last_turns(messages, 1))
    print("Memory off:", keep_last_turns(messages, 0))
    print("Follow-up:", build_search_question("How big was its team?", messages))
    print("New topic:", build_search_question("What is 2+2?", messages))

    facts = find_user_facts("My name is Riya and I work as a QA engineer. I'm in the testing team.")
    print("Facts:", facts)
    print("Line for the prompt:", describe_facts(facts))
