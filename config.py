DOCS_FOLDER = "data/docs"

UPLOADS_FOLDER = "data/uploads"

SUPPORTED_TYPES = [".pdf", ".md", ".txt"]

MAX_FILE_MB = 5

SPLITTERS = ["Sentence", "Recursive"]

DEFAULT_SPLITTER = "Sentence"

CHUNK_SIZE = 500

CHUNK_OVERLAP = 50

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"

CHROMA_FOLDER = "chroma_db"
COLLECTION_NAME = "habilelabs_docs"

PROJECTS_FILE = "data/projects.json"

CITY_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

FETCH_K = 20

RERANKER_MODEL = "BAAI/bge-reranker-base"

TOP_K = 5

MEMORY_TURNS = 3

USER_MEMORY_FILE = "data/user_memory.json"

MAX_QUESTION_LENGTH = 500

MAX_QUERY_LENGTH = 200

MIN_SCORE = 0.53

MIN_WORDS_IN_SOURCE = 0.4

BETTER_SOURCE_GAP = 0.1

LLM_MODEL = "llama3.1:8b"

REFUSAL = "I don't have that information in the Habilelabs documents."

OFF_TOPIC = "I can only answer questions about Habilelabs documents, projects, or the weather."

GREETING_REPLY = "Hello! I can answer questions about Habilelabs documents and projects, and tell you the weather. What would you like to know?"

THANKS_REPLY = "You're welcome! Ask me anytime."

BYE_REPLY = "Goodbye! Have a good day."

BOT_MODES = ["Agent", "Simple"]

DEFAULT_MODE = "Agent"

MAX_TOOL_CALLS = 4

AGENT_CONTEXT_SIZE = 8192
