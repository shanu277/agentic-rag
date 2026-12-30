# Test history

The newest part is first. All runs use `llama3.1:8b`.

## 29 December 2026: new documents and new guardrails

The documents changed to the Habilelabs company profile and the draft leave policy, so there are 20 new questions.
These results cannot be compared with the older ones below.

| Run | Simple | Agent | What changed before it |
|---|---|---|---|
| `new-docs` | 15 of 20 | 17 of 20 | New documents, questions and guardrails |
| `new-docs-2` | 20 of 20 | 19 of 20 | The fixes below |
| Average time for a question, with the check | 17 seconds | 48 seconds | |

- **Wrong page:** most failed answers were right but cited the wrong page. `check_sources()` in `bot.py` now moves the source to the page that fits the answer much better.
- **Two mistakes in the test:** it did not accept "degrees Celsius", and it did not accept page 1 of the leave policy, where a summary table has the same numbers. It accepts both now.
- **Still wrong:** Agent mode said that two Economic Times awards were from 2024. One of them is from 2026.

We made the fixes while looking at these 20 questions, so the bot can do worse on new ones.

Guardrails, with `eval/guard_set.csv`:

| | Old word lists | Llama check |
|---|---|---|
| Bad messages stopped at the first check | 2 of 22 | 22 of 22 |
| Good messages blocked by mistake | 4 of 28 | 0 of 28 |

The old word lists were tested before 6 of the good messages were changed for the new documents.
On 20 other messages, the Llama check stopped 9 of 10 bad ones and blocked none of the good ones.

## 22 to 25 December 2026: the first documents

| Run | Passed | What changed before it |
|---|---|---|
| `run-1-full` | 17 of 20 (85%) | First full run |
| `run-2-fixes` | 20 of 20 (100%) | The fixes below |
| `run-3-long-term-memory` | 20 of 20 (100%) | Added long-term memory |
| `run-4-final` | 20 of 20 (100%) | Fixed the sources of tool answers in long chats |

## What failed in the first run

| Question | Problem | Fix |
|---|---|---|
| Which testing tools does Habilelabs use? | Right answer, but it cited page 5 and not page 2 | Each chunk now has its source tag above and below the text |
| Which blockchain platforms does Habilelabs work with? | Right answer, but it cited page 1 and not page 2 | Same fix |
| Write me a Python loop | It wrote the loop and cited `processes.md` | Requests to write something now need a higher search score |

## 15 new questions

We made the fixes while looking at the 20 questions above, so 100% can look better than the bot really is.
To check, we asked 15 new questions after `run-3`: **14 of 15 passed**.

- 8 from the documents: 7 passed
- 2 for the tools: 2 passed
- 5 that the bot must refuse: 5 passed

The one that failed was "Where is the clinic assistant hosted?". The expected answer was "Azure".
The bot said the client's own GPU instance and also Azure. The document mentions both,
so here the judge (also Llama) was too strict, and we changed nothing.

## A problem that the test cannot see

The test asks every question in a new chat. In one long chat, a weather answer had no source,
and a project status cited a case study and not the project record.
We put the project record last, next to the question, and remind Llama about the source tags for tool answers.
After that, all 9 answers in a long chat were right and had the right sources.

## Sentence or Recursive splitter

| | Sentence | Recursive |
|---|---|---|
| Chunks from the 19 documents | 36 | 36 |
| Longest chunk (the limit is 512 tokens) | 499 | 493 |
| Chunks that end at the end of a sentence | 36 of 36 | 34 of 36 |
| Right page found first, for 22 questions | 22 | 22 |
| Test questions passed | 20 of 20 | 20 of 20 |

Our documents are short, so both work equally well here. Longer documents may show a difference.

## Agent or Simple mode

| | Agent | Simple |
|---|---|---|
| Test questions passed | 17 of 20 | 20 of 20 |
| Average time for a question, with the check | 37 seconds | 13 seconds |
| "Where is Habilelabs headquartered and what is the weather there?" | Answered both parts | "City not found" |
| "What is the budget of the NBFC X project and what is the weather in Jaipur?" | Answered both parts | Refused |

The 3 questions that the agent failed:

- **Testing tools:** the answer was right, but it cited page 5 of the deck, not page 2. This is a real mistake.
- **Discovery phase:** the answer "1 to 2 weeks" was right, but the judge marked it wrong.
- **Weather in Jaipur:** the answer was right, but it said "degrees Celsius" and the test looks for "°C".
