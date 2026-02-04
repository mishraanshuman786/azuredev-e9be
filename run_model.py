import os
import json
from dotenv import load_dotenv

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from openai import AzureOpenAI
from utils import upload_to_blob, run_indexer

load_dotenv()

# -----------------------
# CONSTANTS
# -----------------------
MAX_PDF_SIZE_MB = 14
MAX_PDF_SIZE_BYTES = MAX_PDF_SIZE_MB * 1024 * 1024

# -----------------------
# APP INIT
# -----------------------
app = FastAPI()

# -----------------------
# CORS CONFIG (ALLOW ALL)
# -----------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # allow all origins
    allow_credentials=True,
    allow_methods=["*"],        # allow all HTTP methods
    allow_headers=["*"],        # allow all headers
)

# -----------------------
# REQUEST MODEL
# -----------------------
class QuestionRequest(BaseModel):
    question: str
    company_id: str
    ship_id: str | None = None

# -----------------------
# HEALTH CHECK
# -----------------------
@app.get("/")
async def checkHealth():
    return {"message": "Server is Running Healthy....."}

# -----------------------
# ASK ENDPOINT
# -----------------------
@app.post("/ask")
async def ask_question(req: QuestionRequest):
    try:
        show_citations = True

        azure_oai_endpoint = os.getenv("AZURE_OAI_ENDPOINT")
        azure_oai_key = os.getenv("AZURE_OPENAI_API_KEY")
        azure_oai_deployment = os.getenv("AZURE_OAI_DEPLOYMENT")

        azure_search_endpoint = os.getenv("AZURE_SEARCH_ENDPOINT")
        azure_search_key = os.getenv("AZURE_SEARCH_KEY")
        azure_search_index = os.getenv("AZURE_SEARCH_INDEX")

        if not all([
            azure_oai_endpoint,
            azure_oai_key,
            azure_oai_deployment,
            azure_search_endpoint,
            azure_search_key,
            azure_search_index
        ]):
            raise ValueError("Missing Azure configuration in environment variables")

        client = AzureOpenAI(
            azure_endpoint=azure_oai_endpoint,
            api_key=azure_oai_key,
            api_version="2025-01-01-preview",
        )

        # -----------------------
        # FILTER
        # -----------------------
        filter_expr = f"company_id eq '{req.company_id}'"
        if req.ship_id:
            filter_expr += f" and ship_id eq '{req.ship_id}'"

        # -----------------------
        # AZURE SEARCH EXTENSION
        # -----------------------
        extension_config = {
            "data_sources": [
                {
                    "type": "azure_search",
                    "parameters": {
                        "endpoint": azure_search_endpoint,
                        "index_name": azure_search_index,
                        "authentication": {
                            "type": "api_key",
                            "key": azure_search_key
                        },
                        "filter": filter_expr,
                        "top_n_documents": 2
                    }
                }
            ]
        }

        response = client.chat.completions.create(
            model=azure_oai_deployment,
            messages=[
                {"role": "system", "content": "You are ShipGPT, an expert marine documentation assistant."},
                {"role": "user", "content": req.question}
            ],
            max_tokens=300,
            temperature=0.4,
            top_p=0.95,
            extra_body=extension_config
        )

        result = {
            "answer": response.choices[0].message.content,
            "usage": {
                "prompt_tokens": getattr(response.usage, "prompt_tokens", None),
                "completion_tokens": getattr(response.usage, "completion_tokens", None),
                "total_tokens": getattr(response.usage, "total_tokens", None),
            }
        }

        # -----------------------
        # CITATIONS (OPTIONAL)
        # -----------------------
        if show_citations and hasattr(response.choices[0].message, "context"):
            context = response.choices[0].message.context
            if "messages" in context and context["messages"]:
                citations_raw = context["messages"][0]["content"]
                try:
                    citation_json = json.loads(citations_raw)
                    result["citations"] = citation_json.get("citations", [])
                except Exception:
                    result["citations_raw"] = citations_raw

        return result

    except Exception as ex:
        return {"error": str(ex)}

# -----------------------
# INGEST ENDPOINT
# -----------------------
@app.post("/ingest")
async def ingest_file(
    file: UploadFile = File(...),
    company_id: str = Form(...),
    ship_id: str | None = Form(None)
):
    try:
        if file.content_type != "application/pdf":
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed"
            )

        file_bytes = await file.read()

        if len(file_bytes) > MAX_PDF_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"PDF size must be <= {MAX_PDF_SIZE_MB} MB"
            )

        temp_path = os.path.join(os.getcwd(), file.filename)
        with open(temp_path, "wb") as f:
            f.write(file_bytes)

        metadata = {"company_id": company_id}
        if ship_id:
            metadata["ship_id"] = ship_id

        blob_url = upload_to_blob(temp_path, metadata=metadata)
        status_code, resp_text = run_indexer()

        return {
            "message": "File uploaded successfully and indexer triggered",
            "blob_url": blob_url,
            "company_id": company_id,
            "ship_id": ship_id,
            "indexer_response": {
                "status_code": status_code,
                "details": resp_text
            }
        }

    except HTTPException:
        raise
    except Exception as ex:
        return {"error": str(ex)}
