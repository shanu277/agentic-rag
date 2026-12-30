# Ask Habilelabs: what each file does

24 December 2026

The project is in the `ask habile labs` folder. Eleven Python files run the bot, two more test it, and the rest is data, setup and notes.

If you read only three files, read these in order:

1. `app.py` is the chat page. Everything starts here.
2. `agent.py` answers a question in Agent mode, and `bot.py` in Simple mode.
3. `ingest.py` puts the documents into the database that the bot searches.

## Code files

Each Python file has one job. `app.py` starts the rest, and `config.py` holds the settings they share.

| File | What it does | Main functions | Open it to change |
| --- | --- | --- | --- |
| `app.py` | Shows the chat page and the sidebar: splitter choice, upload, file list, delete, memory slider and "Forget me" | `show_message()` | How the page looks |
| `bot.py` | Runs all the steps for one question, asks Llama and picks out the sources | `answer_question()`, `call_llm()`, `find_sources()` | The rules given to Llama (`RULES`) |
| `agent.py` | Lets Llama choose the tools for a question, runs them, and writes the answer from what they found | `answer_with_agent()`, `collect_information()`, `run_tool()` | The agent's rules (`AGENT_RULES`) and tools |
| `ingest.py` | Reads PDF, .md and .txt files, cuts them into chunks and saves them in Chroma. Also checks, adds and deletes uploaded files | `build_database()`, `split_into_chunks()`, `add_file()`, `delete_file()` | How documents are read or cut |
| `query.py` | Asks Llama for the type of a message (attack, off-topic, personal, documents and so on) and a clear search query. Also checks uploaded files for orders to the assistant | `understand_message()`, `has_orders_for_ai()` | What counts as an attack or off-topic (`GUARD_RULES`) |
| `retrieve.py` | Finds the 20 closest chunks for a question, then a reranker keeps the best 5 | `query_topk()`, `search_chroma()`, `rerank()` | How the search works |
| `tools.py` | Looks up a project record and gets the live weather | `get_project()`, `get_weather()` | The two tools |
| `memory.py` | Remembers the last few turns, and saves your name, role and team | `keep_last_turns()`, `find_user_facts()`, `save_memory()` | What the bot remembers |
| `guardrails.py` | The checks that need no AI: long questions, unknown project ids, greetings, weak search results, and answers that copy the bot's rules | `check_question()`, `get_greeting_reply()`, `is_off_topic()`, `reveals_rules()` | The greeting words and simple checks |
| `tracing.py` | Turns Langfuse on when the keys are in `.env`, and off when they are missing | No functions of its own | Langfuse settings |
| `config.py` | Holds the settings: chunk size, model names, limits and folder names | No functions | Any number or name used by the bot |

## Data files

The bot answers from these files.

| File or folder | What it is |
| --- | --- |
| `data/docs/habilelabs_company_profile.pdf` | 9 pages about the company, from habilelabs.io (29 December 2026) |
| `data/docs/habilelabs_leave_policy_draft.pdf` | An 11-page draft leave policy. The numbers are suggestions until HR confirms them |
| `data/projects.json` | 3 made-up project records, used by `get_project()` |
| `data/uploads/` | Files you add from the chat page |

## Test files

These are in the `eval` folder. The bot does not need them to run.

| File | What it is |
| --- | --- |
| `run_eval.py` | Asks the 20 test questions, checks the answers and works out the pass rate |
| `eval_set.csv` | The 20 questions with the expected answers and sources |
| `run_guard.py` | Checks the guardrails with `guard_set.csv`, in about 2 minutes |
| `guard_set.csv` | 50 messages: 22 that must be refused and 28 that must be answered |
| `eval_report.md` | The result of the latest run in Simple mode. Each run replaces it |
| `eval_report_agent.md` | The same for Agent mode |
| `history.md` | Notes on the earlier runs, the fixes and the splitter comparison |

## Setup files and notes

| File | What it is |
| --- | --- |
| `README.md` | How to install, run and test the project |
| `FILES.md` | This guide |
| `REFLECTION.md` | Your course reflection. The `[YOUR WORDS: ...]` parts still need your answers |
| `flow_chart.png` | The flow chart shown in the README |
| `requirements.txt` | The Python packages to install, with their versions |
| `.env` | Your Langfuse keys. Keep it private and never share it |
| `.env.example` | An empty copy of `.env` that is safe to share |
| `.gitignore` | Tells git which files to leave out, such as `.env` and uploaded files |

## Files the app makes by itself

You never need to edit these.

| File or folder | What it is | If you delete it |
| --- | --- | --- |
| `chroma_db/` | The database of chunks that the bot searches | The app builds it again at the next start |
| `data/user_memory.json` | Your saved name, role and team | The bot forgets you |
| `__pycache__/` | Python's own temporary files | Python makes it again |

## The other folder

`agentic-ai-course-starter` is your course repository, and its `RAG Project` folder holds the older bot. The new bot does not use the older bot's code.

**Do not delete that folder yet.** The Python packages that run the new bot are inside it, in `RAG Project/.venv`.
