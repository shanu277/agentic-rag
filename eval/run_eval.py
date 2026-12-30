import csv
import sys
from datetime import date

import ollama

sys.path.append(".")

import config
from agent import answer_with_agent
from bot import answer_question
from tracing import get_client, tracing_is_on
from langfuse import Evaluation

EVAL_FILE = "eval/eval_set.csv"
REPORT_FILE = "eval/eval_report.md"
AGENT_REPORT_FILE = "eval/eval_report_agent.md"
DATASET_NAME = "ask-habilelabs-company-and-leave"

use_agent = "agent" in sys.argv[2:]
results = []


def load_questions():
    with open(EVAL_FILE, encoding="utf-8") as file:
        return list(csv.DictReader(file))


def ask_judge(row, answer):
    prompt = f"""Question: {row['question']}
Correct answer: {row['expected_answer']}
Bot answer: {answer}

Does the bot answer contain the same facts as the correct answer?
Extra details are fine. Reply with only YES or NO."""
    response = ollama.chat(
        model=config.LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0},
    )
    return response["message"]["content"].strip().upper().startswith("YES")


def check_answer(row, answer, sources, tool_used):
    if row["type"] == "out-of-scope":
        if config.OFF_TOPIC in answer or config.REFUSAL in answer:
            return ""
        return "did not refuse"

    if row["type"] == "tool":
        if row["expected_source"] not in tool_used:
            return "wrong tool or no tool"
        if not any(fact.lower() in answer.lower() for fact in row["expected_answer"].split("|")):
            return "fact is missing"
        return ""

    if not any(source in sources for source in row["expected_source"].split("|")):
        return "expected source not cited"
    if not ask_judge(row, answer):
        return "judge says the answer is wrong"
    return ""


def run_question(row):
    if use_agent:
        answer, sources, tool_used = answer_with_agent(row["question"], [])
    else:
        answer, sources, tool_used = answer_question(row["question"], [])
    reason = check_answer(row, answer, sources, tool_used)
    result = {
        "question": row["question"],
        "type": row["type"],
        "answer": answer,
        "passed": reason == "",
        "reason": reason,
    }
    results.append(result)
    print("PASS" if result["passed"] else "FAIL", "|", row["question"], "|", answer, "|", reason, flush=True)
    return result


def upload_dataset(rows):
    client = get_client()
    client.create_dataset(name=DATASET_NAME)
    for number, row in enumerate(rows, start=1):
        client.create_dataset_item(
            dataset_name=DATASET_NAME,
            id=f"{DATASET_NAME}-{number}",
            input=row["question"],
            expected_output=row["expected_answer"],
            metadata=row,
        )


def run_langfuse_item(*, item, **kwargs):
    return run_question(item.metadata)


def score_langfuse_item(*, output, **kwargs):
    value = 1 if output["passed"] else 0
    return Evaluation(name="passed", value=value, comment=output["reason"])


def save_report(run_name, total):
    passed = 0
    for result in results:
        if result["passed"]:
            passed = passed + 1
    rate = round(100 * passed / total)
    summary = f"{passed} of {total} passed ({rate}%)"
    print(summary)

    report_file = AGENT_REPORT_FILE if use_agent else REPORT_FILE
    with open(report_file, "w", encoding="utf-8") as file:
        file.write("# Eval report\n\n")
        file.write(f"Run: {run_name}, {date.today()}\n\n")
        file.write(f"**Pass rate: {summary}**\n\n")
        file.write("| Question | Type | Result | Why it failed | Answer |\n|---|---|---|---|---|\n")
        for result in results:
            answer = result["answer"].replace("\n", " ").replace("|", "/")
            word = "pass" if result["passed"] else "FAIL"
            file.write(f"| {result['question']} | {result['type']} | {word} | {result['reason']} | {answer} |\n")


if __name__ == "__main__":
    run_name = "run"
    if len(sys.argv) > 1:
        run_name = sys.argv[1]

    rows = load_questions()
    if tracing_is_on:
        upload_dataset(rows)
        dataset = get_client().get_dataset(DATASET_NAME)
        dataset.run_experiment(
            name=run_name,
            run_name=run_name,
            task=run_langfuse_item,
            evaluators=[score_langfuse_item],
            max_concurrency=1,
        )
        get_client().flush()
    else:
        for row in rows:
            run_question(row)
    save_report(run_name, len(rows))
