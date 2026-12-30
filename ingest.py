import io #create an in-memory stream for the PDF file
import os #handle file paths and directories

import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
from llama_index.core.node_parser import SentenceSplitter
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer #Converts text into vector embeddings
from transformers import AutoTokenizer #Provides Hugging Face tokenization information for splitting

import config
from query import has_orders_for_ai


def get_file_type(file_name):
    return os.path.splitext(file_name)[1].lower()   #.pdf



def read_pdf(file, file_name):
    pages = []
    reader = PdfReader(file)
    page_number = 1
    for pdf_page in reader.pages:
        text = pdf_page.extract_text()
        pages.append({"source": file_name, "page": page_number, "text": text})
        page_number = page_number + 1
    return pages


def read_text_file(file_path, file_name):
    with open(file_path, encoding="utf-8") as file: #popular encoding for text files. It supports almost every language and symbol
        text = file.read()
    return [{"source": file_name, "page": 1, "text": text}]


def load_documents(): 
    os.makedirs(config.UPLOADS_FOLDER, exist_ok=True)
    all_pages = []
    for folder in [config.DOCS_FOLDER, config.UPLOADS_FOLDER]:
        for file_name in sorted(os.listdir(folder)):
            file_path = os.path.join(folder, file_name)
            file_type = get_file_type(file_name)

            if file_type not in config.SUPPORTED_TYPES:
                continue
            if file_type == ".pdf":
                pages = read_pdf(file_path, file_name)
            else:
                pages = read_text_file(file_path, file_name)

            print(file_name, "-", len(pages), "page(s)")
            all_pages.extend(pages)
    return all_pages


def get_splitter(splitter_name):
    tokenizer = AutoTokenizer.from_pretrained(config.EMBEDDING_MODEL) #breaks text into smaller pieces called tokens

    if splitter_name == "Recursive":
        return RecursiveCharacterTextSplitter.from_huggingface_tokenizer(
            tokenizer,
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
        )
    return SentenceSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
        tokenizer=tokenizer.tokenize,
    )


def split_into_chunks(pages, splitter_name=config.DEFAULT_SPLITTER):
    splitter = get_splitter(splitter_name)

    all_chunks = []
    for page in pages:
        chunk_number = 1
        for text in splitter.split_text(page["text"]):
            if text.strip() == "": #ignoring chucks that are empty or contain only whitespace
                continue
            chunk_id = f"{page['source']}-p{page['page']}-c{chunk_number}"
            all_chunks.append({
                "chunk_id": chunk_id,
                "source": page["source"],
                "page": page["page"],
                "text": text,
                "splitter": splitter_name,
            })
            chunk_number = chunk_number + 1
    return all_chunks


def add_chunks(collection, chunks): #Adds chunk texts and embeddings to a Chroma collection.
    ids = []
    texts = []
    labels = []
    for chunk in chunks:
        ids.append(chunk["chunk_id"])
        texts.append(chunk["text"])
        labels.append({"source": chunk["source"], "page": chunk["page"], "splitter": chunk["splitter"]})

    model = SentenceTransformer(config.EMBEDDING_MODEL)
    embeddings = model.encode(texts, normalize_embeddings=True).tolist()

    collection.add(ids=ids, documents=texts, metadatas=labels, embeddings=embeddings)


def save_to_chroma(chunks):
    client = chromadb.PersistentClient(path=config.CHROMA_FOLDER)

    client.get_or_create_collection(config.COLLECTION_NAME)
    client.delete_collection(config.COLLECTION_NAME)
    #Creates it again using cosine distance
    collection = client.create_collection(
        config.COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    add_chunks(collection, chunks)
    print("Saved", collection.count(), "chunks to", config.CHROMA_FOLDER)

#performs a complete knowledge base rebuild
def build_database(splitter_name=config.DEFAULT_SPLITTER):
    pages = load_documents()
    print("Total pages:", len(pages))

    chunks = split_into_chunks(pages, splitter_name)
    print("Total chunks:", len(chunks))

    save_to_chroma(chunks)


def is_database_empty():
    client = chromadb.PersistentClient(path=config.CHROMA_FOLDER)
    return client.get_or_create_collection(config.COLLECTION_NAME).count() == 0


def clean_file_name(file_name):
    clean_name = ""
    for letter in os.path.basename(file_name):
        if letter.isalnum() or letter in "._-":
            clean_name = clean_name + letter
        else:
            clean_name = clean_name + "_"
    return clean_name


def check_file(file_name, data):
    if get_file_type(file_name) not in config.SUPPORTED_TYPES:
        return "This file type is not supported. Please use " + ", ".join(config.SUPPORTED_TYPES) + "."
    if len(data) == 0:
        return "This file is empty."
    if len(data) > config.MAX_FILE_MB * 1024 * 1024:
        return f"This file is too big. The limit is {config.MAX_FILE_MB} MB."
    if os.path.exists(os.path.join(config.DOCS_FOLDER, file_name)):
        return "The knowledge base already has a file with this name. Please rename your file."
    return ""


def add_file(file_name, data, splitter_name=config.DEFAULT_SPLITTER):
    file_name = clean_file_name(file_name)
    problem = check_file(file_name, data)
    if problem:
        return problem

    try:
        if get_file_type(file_name) == ".pdf":
            pages = read_pdf(io.BytesIO(data), file_name)
        else:
            pages = [{"source": file_name, "page": 1, "text": data.decode("utf-8")}]
    except Exception:
        return "We could not read this file. It may be damaged, locked with a password, or not really this type."

    chunks = split_into_chunks(pages, splitter_name)
    if len(chunks) == 0:
        return "We found no text in this file. It may be a scan or have only pictures."

    for chunk in chunks:
        if has_orders_for_ai(chunk["text"]):
            return "This file has text that tries to give orders to the assistant, so it was not added."

    client = chromadb.PersistentClient(path=config.CHROMA_FOLDER)
    collection = client.get_collection(config.COLLECTION_NAME)
    collection.delete(where={"source": file_name})
    add_chunks(collection, chunks)

    os.makedirs(config.UPLOADS_FOLDER, exist_ok=True)
    with open(os.path.join(config.UPLOADS_FOLDER, file_name), "wb") as file:
        file.write(data)
    return ""


def list_uploaded_files():
    os.makedirs(config.UPLOADS_FOLDER, exist_ok=True)
    names = []
    for file_name in sorted(os.listdir(config.UPLOADS_FOLDER)):
        if get_file_type(file_name) in config.SUPPORTED_TYPES:
            names.append(file_name)
    return names


def delete_file(file_name):
    if file_name not in list_uploaded_files():
        return False
    client = chromadb.PersistentClient(path=config.CHROMA_FOLDER)
    collection = client.get_collection(config.COLLECTION_NAME)
    collection.delete(where={"source": file_name})
    os.remove(os.path.join(config.UPLOADS_FOLDER, file_name))
    return True


def get_file_details():
    client = chromadb.PersistentClient(path=config.CHROMA_FOLDER)
    collection = client.get_collection(config.COLLECTION_NAME)
    files = {}
    for label in collection.get(include=["metadatas"])["metadatas"]:
        name = label["source"]
        if name not in files:
            files[name] = {"chunks": 0, "splitter": label.get("splitter", "Sentence")}
        files[name]["chunks"] = files[name]["chunks"] + 1
    return files


if __name__ == "__main__":
    build_database()
