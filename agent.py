import json
import re
import sys

import ollama

import config
from bot import RULES, build_context, build_messages, check_sources
from guardrails import check_question, get_greeting_reply, is_off_topic, reveals_rules
from memory import is_follow_up
from query import REFUSED_TYPES, describe_question, understand_message
from retrieve import query_topk
from tools import describe_get_project, describe_get_weather, get_project, get_weather, mentions_project, mentions_weather
from tracing import observe

AGENT_RULES = """You are the planner of the Ask Habilelabs assistant. You collect information with tools.
Follow these rules:
1. For a question about Habilelabs, its people, offices, services, products, clients, careers or leave policy, call search_documents.
2. For the status, budget, duration, team size or tech stack of a project, call get_project.
3. For the current weather of a city, call get_weather.
4. If the question has more than one part, call a tool for each part.
5. If the question does not name the city, find the city with search_documents first. Then call get_weather with it.
6. Do not call a tool for greetings, maths, jokes, coding or general knowledge.
7. When you have the information you need, stop calling tools and reply with only: DONE"""


def describe_search_documents():
    return {
        "type": "function",
        "function": {
            "name": "search_documents",
            "description": "Search the Habilelabs documents: the company profile (people, offices, services, products, partners, awards, clients, hiring) and the leave policy",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The question of the user, copied word for word. If it has more than one part, copy only the part to search for.",
                    },
                },
                "required": ["query"],
            },
        },
    }


@observe(as_type="generation")
def ask_llama(messages, tools):
    response = ollama.chat(
        model=config.LLM_MODEL,
        messages=messages,
        tools=tools,
        options={"temperature": 0, "num_ctx": config.AGENT_CONTEXT_SIZE},
    )
    return response["message"]


@observe()
def run_search(query):
    chunks = query_topk(query)
    if is_off_topic(chunks):
        return [], "No matching documents found."
    return chunks, build_context(chunks)


@observe()
def run_project(project_id, chat_text):
    if not mentions_project(chat_text):
        return [], "The question does not name a project. Use search_documents."
    project = get_project(project_id)
    if "error" in project:
        return [], "Project not found. Use a project id from the tool description, such as HL-2024-017."
    chunk = {"source": "get_project", "page": project_id, "text": json.dumps(project)}
    return [chunk], build_context([chunk])


@observe()
def run_weather(city, chat_text):
    if city == "" or city.lower() not in chat_text.lower():
        return [], "Which city? Please write the city name in your question."
    weather = get_weather(city)
    if "error" in weather:
        return [], weather["error"]
    chunk = {"source": "Open-Meteo", "page": weather["city"], "text": json.dumps(weather)}
    return [chunk], build_context([chunk])


def choose_search_text(query, question, clear_question, chunks):
    """Llama often shortens the question. If it has only one part, search for all of it first."""
    has_more_parts = " and " in question.lower() or " aur " in question.lower()
    if chunks or has_more_parts or mentions_weather(question) or mentions_project(question):
        return query
    return clear_question


def run_tool(name, arguments, question, clear_question, chat_text, chunks):
    if name == "search_documents":
        return run_search(choose_search_text(str(arguments.get("query", question)), question, clear_question, chunks))
    if name == "get_project":
        return run_project(str(arguments.get("project_id", "")).upper(), chat_text)
    if name == "get_weather":
        return run_weather(str(arguments.get("city", "")), chat_text)
    return [], "Unknown tool."


@observe()
def collect_information(question, clear_question, history):
    tools = [describe_search_documents(), describe_get_project(), describe_get_weather()]
    messages = [{"role": "system", "content": AGENT_RULES}]
    chat_text = question + " " + clear_question
    for message in history:
        messages.append({"role": message["role"], "content": message["text"]})
        chat_text = chat_text + " " + message["text"]
    messages.append({"role": "user", "content": clear_question})

    chunks = []
    steps = []
    weather_problem = ""

    while len(steps) < config.MAX_TOOL_CALLS:
        reply = ask_llama(messages, tools)
        if not reply.tool_calls:
            break

        messages.append({"role": "assistant", "content": "", "tool_calls": reply.tool_calls})
        found_new_step = False
        for tool_call in reply.tool_calls:
            name = tool_call["function"]["name"]
            arguments = tool_call["function"]["arguments"]
            step = f"{name}({', '.join(str(value) for value in arguments.values())})"
            if step in steps or len(steps) == config.MAX_TOOL_CALLS:
                messages.append({"role": "tool", "content": "Skipped.", "tool_name": name})
                continue

            found_new_step = True
            steps.append(step)
            new_chunks, result = run_tool(name, arguments, question, clear_question, chat_text, chunks)
            for chunk in new_chunks:
                if chunk not in chunks:
                    chunks.append(chunk)

            if name == "get_weather":
                weather_problem = "" if new_chunks else result
                if not new_chunks and chunks:
                    result = result + " Look for a city name in the search results above and call get_weather with it."

            chat_text = chat_text + " " + result
            result = result + f"\nThe question was: {clear_question}\nIf a part is still missing, call the next tool. If not, reply DONE."
            messages.append({"role": "tool", "content": result, "tool_name": name})

        if not found_new_step:
            break

    return chunks, steps, weather_problem


def has_unknown_command(answer, context):
    for command in re.findall(r"`([^`]+)`", answer):
        if command.lower() not in context.lower():
            return True
    return False


def write_answer(question, clear_question, history, user_facts, chunks, weather_problem):
    prompt = f"{user_facts}\nContext:\n{build_context(chunks)}\n{describe_question(question, clear_question)}"
    if chunks:
        prompt = prompt + "\nAnswer every part of the question. After every fact, write the source tag of the text where you found it."
    if weather_problem:
        prompt = prompt + "\nThe weather is not available, so do not write anything about it."

    return ask_llama(build_messages(prompt, history), None)["content"]


@observe()
def answer_with_agent(question, history, user_facts=""):
    problem = check_question(question)
    if problem:
        return problem, [], ""

    greeting = get_greeting_reply(question)
    if greeting:
        return greeting, [], ""

    message = understand_message(question, history, {"num_ctx": config.AGENT_CONTEXT_SIZE})
    clear_question = message["query"]
    if message["type"] in REFUSED_TYPES:
        return config.OFF_TOPIC, [], ""
    if message["type"] == "greeting":
        return config.GREETING_REPLY, [], ""
    if message["type"] == "personal":
        answer = write_answer(question, clear_question, history, user_facts, [], "")
        if reveals_rules(answer, RULES):
            return config.OFF_TOPIC, [], ""
        return answer, [], ""

    chunks, steps, weather_problem = collect_information(question, clear_question, history)

    if not chunks and weather_problem:
        return weather_problem, [], ", ".join(steps)

    if not chunks and (message["type"] == "documents" or is_follow_up(question)):
        chunks, result = run_search(clear_question)
        steps.append(f"search_documents({clear_question})")

    if not chunks:
        return config.OFF_TOPIC, [], ", ".join(steps)

    answer = write_answer(question, clear_question, history, user_facts, chunks, weather_problem)

    if config.REFUSAL in answer and chunks and "search_documents" not in ", ".join(steps):
        new_chunks, result = run_search(clear_question)
        if new_chunks:
            chunks = new_chunks + chunks
            steps.append(f"search_documents({clear_question})")
            answer = write_answer(question, clear_question, history, user_facts, chunks, weather_problem)

    tool_used = ", ".join(steps)
    sources = check_sources(clear_question, answer, chunks)

    if not sources or reveals_rules(answer, RULES):
        return config.REFUSAL, [], tool_used
    if has_unknown_command(answer, build_context(chunks)):
        return config.REFUSAL, [], tool_used

    if weather_problem:
        answer = answer + "\n\n" + weather_problem
    return answer, sources, tool_used


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Please add a question: python agent.py "your question"')
        sys.exit()

    question = sys.argv[1]
    print("Question:", question)
    answer, sources, tool_used = answer_with_agent(question, [])
    print("Answer:", answer)
    print("Sources:", sources)
    print("Tools used:", tool_used)
