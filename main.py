from typing import Literal
from fastapi import FastAPI, HTTPException
from langchain_ollama import ChatOllama
from langsmith import Client
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

class ReseñaAnalizada(BaseModel):
    # Esquema para estructured output del analisis de reseñas.
    sentimiento: Literal["positivo", "negativo", "neutro"]
    aspectos: list[str] # ej ["envio", "calidad",.....]
    puntuacion: int
    resumen: str

class AnalizarRequest(BaseModel):
    # Body del endpoint POST /analizar
    reseña: str

app = FastAPI(
    title="Analizador de reseñas",
    description="API REST que analiza reseñas de productos usando prompts de LangSmith",
    version="0.1.0",
)

langsmith_client = Client()
llm_base = ChatOllama(model="gemma3", temperature=0)

@app.get("/")
@app.get("/health")
def health_check():
    # Health check simple
    return {"status": "ok", "service": "analizador-resenas"}

@app.post("/analizar", response_model=ReseñaAnalizada)
def analizar_reseña(body: AnalizarRequest) -> ReseñaAnalizada:
    """
    Analiza una reseña de un producto y devuelve sentimiento, aspectos, puntuación y resumen.
    Usa el prompt 'analizador-resenas' de LangSmith.
    """
    try:
        prompt = langsmith_client.pull_prompt('analizador-resenas')
    except Exception as e:
        raise HTTPException(
            status_code=503,
            deatail=f"No se pudo obtener el prompt 'analizar resenas' de LangSmith."
            f"Crea el prompt manualmente en LangSmith UI. Error: {e}",
        ) from e
    
    messages = prompt.invoke({"reseña": body.reseña})

    llm = llm_base.with_structured_output(ReseñaAnalizada)

    try:
        resultado = llm.invoke(messages)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al analizar la reseña {e}"
        ) from e
    
    if resultado is None:
        raise HTTPException(
            status_code=500,
            detail="El modelo no devolvió un resultado estrcuturado válido"
        )
    return resultado