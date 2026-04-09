from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from pydantic import BaseModel
from core.rag_engine import process_pdf_document, retrieve_and_generate_answer
import os
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import shutil

app = FastAPI(title="RAG Local API")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

UPLOAD_DIR = "temp_files"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class QueryRequest(BaseModel):
    prompt: str

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Recibe un PDF, lo guarda temporalmente y lo indexa en ChromaDB."""
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo se admiten archivos PDF.")
    
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        process_pdf_document(file_path)
        return {"message": f"Archivo '{file.filename}' procesado e indexado con éxito."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)

@app.post("/ask")
async def ask_question(request: QueryRequest):
    """Recibe una pregunta y devuelve la respuesta del LLM y los fragmentos."""
    try:
        result = retrieve_and_generate_answer(request.prompt)
        return result 
    except Exception as e:
        print(f"ERROR FATAL EN /ASK: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)