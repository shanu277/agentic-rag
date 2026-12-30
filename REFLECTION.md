# Reflection: Ask Habilelabs

> DRAFT. The facts and numbers come from the real build and tests.
> Replace every **[YOUR WORDS: ...]** with your own answer, then delete this note.

## Result

The first full test passed 17 of 20 questions (85%). After the fixes it passed 20 of 20.
I made the fixes while looking at those 20 questions, so I also asked 15 new ones: 14 passed.
The Habilelabs documents and project records are made up, so these numbers may change with real ones.

## What surprised me

**A right answer can have a wrong source.** For two questions, the bot gave the right facts but cited the wrong page. The search had put the right page first. Llama had copied the tag of another page. Writing the tag above and below each text fixed both. Later, in a longer chat, a weather answer had no source and a project answer cited the wrong file. My 20 questions could not catch this, because each one starts a new chat.

**Llama does not always follow its rules.** The prompt said to answer only from the documents. But for "Write me a Python loop" it wrote the loop, and even cited `processes.md`. It also wanted to call the project tool for "hi" and "2+2". So the important checks are now in normal Python code, not only in the prompt.

**The search always returns something.** Even "What is 2+2?" gets chunks back. The bot needs a lowest allowed score to know when to refuse. The gap is thin: real questions scored 0.54 or more, and off-topic ones 0.51 or less.

**Memory on the laptop was a real limit.** With 16 GB, Llama and the search models filled the disk with swap. My first test run had to stop after 4 questions.

**[YOUR WORDS: which of these surprised you most, and why? Add anything else you noticed.]**

## What I would do differently

These are suggestions from what happened. Keep only the ones you agree with.

- Write the 20 test questions first. They came near the end, and they found the wrong page numbers that I had missed until then.
- Test whole chats too, not only single questions.
- Keep some questions secret until the end, so that the final score is fair.
- Try a smaller model early, because the laptop was short of memory.

**[YOUR WORDS: what would you really change if you started again?]**

## What I would change for production

- Use real documents, and 100 or more questions from real users.
- Use a stronger judge, or let a person check some answers. The judge is the same Llama that writes the answers, and it marked one good answer as wrong.
- Add a login and separate memory for each user. Now there is one memory file for everyone.
- Host Langfuse ourselves. Now the questions, document text and saved name go to its cloud when tracing is on.
- Run Llama on a server, so that many people can use the bot.

**[YOUR WORDS: which one would you do first, and why?]**

## How I built it

**[YOUR WORDS: say which parts you did and how you used AI help. Claude wrote the code and this draft with you, so follow your course's rule on AI use.]**
