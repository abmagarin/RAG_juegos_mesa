from langchain_community.document_loaders.pdf import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from dotenv import load_dotenv
import os

# ~/Escritorio/Proyects/RAG/src/backend$ uvicorn main:app --reload

CHROMA_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "chroma_db")
dotenv_path = os.path.join(os.path.dirname(__file__), '..', '..', '.env')
load_dotenv()

def get_vector_store():

    model_name = "sentence-transformers/all-MiniLM-L6-v2"
    model_kwargs = {'device': 'cpu'}
    encode_kwargs = {'normalize_embeddings': False}

    embeddings = HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs=model_kwargs,
        encode_kwargs=encode_kwargs
    )

    vector_store = Chroma(
        persist_directory=CHROMA_DB_PATH,
        embedding_function=embeddings
    )
    return vector_store, embeddings

def process_pdf_document(pdf_path: str):

    loader = PyPDFLoader(pdf_path)
    documents = loader.load()
    print(f"Documento cargado. Número de páginas: {len(documents)}")

    file_name = os.path.basename(pdf_path)
    game_name = file_name.replace("Reglas_", "").replace(".pdf", "").replace("_", " ")

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=600,
        chunk_overlap=50,
        length_function=len
    )
    chunks = text_splitter.split_documents(documents)
    print(f"Documento dividido en {len(chunks)} chunks.")

    for chunk in chunks:
        chunk.page_content = f"Reglas del juego: {game_name}.\nContenido: {chunk.page_content}"
        chunk.metadata["game"] = game_name

    vector_store, embeddings = get_vector_store()

    print("Añadiendo chunks a ChromaDB...")
    vector_store.add_documents(chunks)
    vector_store.persist()
    print("Chunks añadidos y persistidos en ChromaDB.")


def retrieve_and_generate_answer(query: str):
    """
    Recupera los chunks y usa Groq para generar una respuesta redactada.
    """
    vector_store, embeddings = get_vector_store()

    retrieved_docs = vector_store.similarity_search(query, k=3)
    
    contexto = "\n\n".join([doc.page_content for doc in retrieved_docs])

    llm = ChatGroq(
        temperature=0.1,
        model_name="openai/gpt-oss-120b" 
    )

    template = """
    Eres un asistente experto en juegos de mesa. 
    Si te hacen una pregunta pero no se especifica sobre que juego es, responde: "No se de que juego me estás hablando"
    Usa EXCLUSIVAMENTE la siguiente información de contexto para responder a la pregunta del usuario.
    Los fragmentos de contexto indican a qué juego pertenecen ("Reglas del juego: X"). 
    Asegúrate de responder usando las reglas del juego por el que pregunta el usuario.
    Si la respuesta no está en el contexto o el juego por el que se pregunta no está en el contexto, simplemente di: "Lo siento, no encuentro esa información en las reglas que tengo."
    No inventes nada.

    Contexto:
    {context}

    Pregunta: {question}

    Respuesta:
    """
    prompt = PromptTemplate(template=template, input_variables=["context", "question"])

    chain = prompt | llm

    response = chain.invoke({"context": contexto, "question": query})

    return {
        "answer": response.content,
        "sources": [doc.page_content for doc in retrieved_docs]
    }