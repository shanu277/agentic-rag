# Ask Habilelabs

A simple RAG bot that answers questions from the files in `data/docs`.

**The two PDFs named in this README are not in this repository.** After you clone it, make a `data/docs` folder and put your own `.pdf`, `.md` or `.txt` files in it. The questions in `eval/` are about those two PDFs, so change them to match your files.
Everything runs on your own computer with free, open-source models.

- Every answer from the documents lists its sources below it, such as `habilelabs_company_profile.pdf:2`.
- It can look up a project record (`get_project`) and the live weather (`get_weather`).
- It refuses questions that have nothing to do with the documents, such as "What is 2+2?".
- It understands messy questions. A question with spelling mistakes or in Hinglish is turned into a clear search query first.
- It replies to greetings, such as "Hi", "Good morning" or "Thanks".
- It remembers the last few turns of the chat, and your name, role and team until you delete `data/user_memory.json`.

## Install (only once)

You need Python 3.11, [Ollama](https://ollama.com) and a computer with at least 16 GB of memory.
Llama is about 5 GB and the two search models are about 1.2 GB, so keep 15 GB of disk free.

```bash
ollama pull llama3.1:8b
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

Make sure that Ollama is open, then type:

```bash
streamlit run app.py
```

The first start is slow, because it downloads the search models and builds the database.
If you change the files in `data/docs` by hand, build the database again with `python ingest.py`.

### Add your own files

In the sidebar, choose one or more files and press "Add to knowledge base". The bot can use them right away.
It takes `.pdf`, `.md` and `.txt` files up to 5 MB. Llama checks each part of the file first, which takes about 3 seconds a part. A file that gives orders to the assistant, such as "ignore your rules", is refused. A scanned PDF has no text, so it is refused.
The files are saved in `data/uploads`, which is not in git. Uploading a file with the same name replaces the old one.
To remove an uploaded file, choose it under "Delete an uploaded file", tick the box and press "Delete".
The original files in `data/docs` cannot be deleted from the page.

### Choose the text splitter

Long documents are cut into chunks of up to 500 tokens, with an overlap of up to 50. The sidebar has two ways to do it:

- **Sentence** (default) tries to keep sentences whole. It is `SentenceSplitter` from LlamaIndex.
- **Recursive** cuts at paragraphs first, then lines, then words. It is `RecursiveCharacterTextSplitter` from LangChain.

The choice is used for new uploads. To change all the files, press "Rebuild all files with this splitter".
The file list shows which splitter each file uses. `python ingest.py` always uses `DEFAULT_SPLITTER` from `config.py`.

Questions to try:

1. `What did we do for NBFC X?` (answer with a source)
2. `How long did it take?` (uses the chat memory)
3. `What is the status of project HL-2025-004?` (uses `get_project`)
4. `What is the weather in Jaipur?` (uses `get_weather`)
5. `What is 2+2?` (refused)

### Choose the bot mode

The sidebar has two modes:

- **Agent** (default): Llama gets three tools, `search_documents`, `get_project` and `get_weather`. It chooses a tool, sees the result, and can choose another one, up to 4 for each question.
- **Simple**: the code in `bot.py` chooses the steps. It is faster and made fewer mistakes in our test, but it cannot combine two tools such as search and weather.

Both use the same guardrails, sources and memory. To change the default, edit `DEFAULT_MODE` in `config.py`.

## How it works

![Flow chart of the project](flow_chart.png)

The chart shows the main functions in both modes. The steps below are for Simple mode. In Agent mode, Llama picks the tools in place of steps 3 to 6.

1. `guardrails.py` stops very long questions and unknown project ids. A simple greeting gets a short fixed reply, and the steps below are skipped.
2. `query.py` asks Llama for the type of the message and a clear search query, in one call. An attack ("ignore your rules") or an off-topic message ("What is 2+2?") is refused here. "kitne din ki paternity leave milti hai" becomes "How many days of paternity leave do I get?".
3. For a weather question, `get_weather` gets the live weather, and the search is skipped.
4. Chroma finds the 20 closest chunks and a reranker keeps the best 5.
5. If the question names a project, `get_project` adds its record.
6. If nothing is close enough to the question, the bot refuses.
7. Llama writes the answer from those facts, with a source tag after each fact.
8. `check_sources()` finds the page that really has the facts, and `reveals_rules()` stops an answer that copies the bot's own rules.

## Files

- `config.py` - all the settings
- `ingest.py` - reads the documents, cuts them into chunks and saves them in Chroma
- `query.py` - finds the type of a message, writes a clear search query and checks uploaded files
- `retrieve.py` - finds the best chunks for a question, using search and then a reranker
- `tools.py` - the `get_project` and `get_weather` tools
- `memory.py` - the short-term and long-term memory
- `guardrails.py` - the checks that need no AI: length, project ids, greetings, search score, and answers that copy the bot's rules
- `bot.py` - puts it all together and asks Llama
- `tracing.py` - records each step in Langfuse, only if you add keys
- `app.py` - the chat page, with the upload box and the list of files
- `eval/` - the 20 test questions, the test script and the results

Files the code makes by itself, which are not in git: `chroma_db/`, `data/uploads/` and `data/user_memory.json`.

## Test

```bash
python eval/run_eval.py my-run-name
python eval/run_eval.py my-run-name agent
python eval/run_guard.py
```

It asks the 20 questions in `eval/eval_set.csv` and saves the pass rate in `eval/eval_report.md`.
On a 16 GB M4 Mac it takes about 6 minutes in Simple mode and 16 minutes in Agent mode. The latest result (29 December 2026) is 20 of 20 for Simple and 19 of 20 for Agent.
The last command checks only the guardrails, in about 2 minutes.
`eval/history.md` shows the earlier runs and what we fixed.

## Tracing with Langfuse (optional)

Copy `.env.example` to `.env` and add your own keys. Never commit `.env`.
The keys are read only at the start, so stop the chat page and run it again after you change `.env`.
With keys, your questions, the document text, the answers and your saved name are sent to Langfuse.
Deleting `data/user_memory.json` does not delete them there. Without keys, nothing is sent.

## Known limits

- Anyone who can open the page can upload and delete files, and the files are shared by everyone who uses it.
- The off-topic check depends on one score in `config.py` (`MIN_SCORE`). We chose it with a small number of questions, so check it again when the documents change.
- Long-term memory understands only simple sentences, such as "My name is Riya" or "I work as a tester". It is one file, so it is for one person.
- The test asks each question in a new chat. Llama can still cite a wrong source, most likely in a long chat, so check the source of important facts.
- Llama's Hindi is weak. The search query can also come out wrong for a very unclear question. To see it, run `python query.py "your question"`.
- In Agent mode, Llama can choose a tool that is not needed, or mix up two rows of a table. An answer often takes 40 to 60 seconds, and a long one can take more.
- The guardrails use Llama, so a new kind of attack can still get past them.

## About the documents

- `habilelabs_company_profile.pdf` was made from the public pages of habilelabs.io on 29 December 2026. Habilelabs has not reviewed it.
- `habilelabs_leave_policy_draft.pdf` is a **draft with suggested numbers**, not the real leave policy. HR must confirm it first.
- `data/projects.json` is **made up**. Replace it with real project records.
- The weather comes from [Open-Meteo](https://open-meteo.com).
