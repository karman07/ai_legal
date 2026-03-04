import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from google.cloud import aiplatform
from vertexai.generative_models import GenerativeModel
from google.cloud.discoveryengine_v1beta import SearchServiceClient
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load environment variables from .env file for local development
load_dotenv()

# Use the service account JSON for authentication
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = os.path.join(os.getcwd(), "googlservice.json")

app = FastAPI(title="LegalPadhai RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# === SECURE CONFIG ===
PROJECT_ID = os.getenv("PROJECT_ID")
VERTEX_LOCATION = os.getenv("VERTEX_LOCATION", "global")
DISCOVERY_LOCATION = os.getenv("DISCOVERY_LOCATION", "global")
DATASTORE_ID = os.getenv("DATASTORE_ID")

if not PROJECT_ID or not DATASTORE_ID:
    # We don't raise RuntimeError immediately to allow the process to start (e.g. for inspection), 
    # but the routes will fail if these are missing.
    print("WARNING: Missing required env vars: PROJECT_ID, DATASTORE_ID")

# Initialize Vertex AI
if PROJECT_ID:
    try:
        aiplatform.init(project=PROJECT_ID, location=VERTEX_LOCATION)
        model = GenerativeModel("gemini-2.0-flash-001")
        client = SearchServiceClient()
        
        # Discovery Engine serving config
        SERVING_CONFIG = (
            f"projects/{PROJECT_ID}/locations/{DISCOVERY_LOCATION}/"
            f"collections/default_collection/dataStores/{DATASTORE_ID}/"
            f"servingConfigs/default_search"
        )
    except Exception as e:
        print(f"ERROR: Failed to initialize Google Cloud services: {e}")

class QueryRequest(BaseModel):
    query: str

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "config": {
            "project_id": PROJECT_ID,
            "datastore_id": DATASTORE_ID,
            "vertex_location": VERTEX_LOCATION
        }
    }

def retrieve_context(query: str):
    if not PROJECT_ID or not DATASTORE_ID:
        raise HTTPException(status_code=500, detail="GCP Configuration missing (PROJECT_ID/DATASTORE_ID)")
        
    try:
        request = {
            "serving_config": SERVING_CONFIG,
            "query": query,
            "page_size": 6,
            "content_search_spec": {
                "extractive_content_spec": {
                    "max_extractive_answer_count": 1,
                    "max_extractive_segment_count": 1
                },
                "snippet_spec": {
                    "max_snippet_count": 1,
                    "return_snippet": True
                }
            }
        }
        response = client.search(request=request)
        context = []
        for result in response.results:
            doc = result.document.derived_struct_data
            title = doc.get("title", "Untitled")
            link = doc.get("link", "")
            
            # Try to extract content from multiple possible fields
            content = "No content"
            
            # 1. Extractive Answers (Best for RAG)
            extractive_answers = doc.get("extractive_answers", [])
            if extractive_answers:
                content = extractive_answers[0].get("content", "No content")
            
            # 2. Extractive Segments
            if content == "No content":
                extractive_segments = doc.get("extractive_segments", [])
                if extractive_segments:
                    content = extractive_segments[0].get("content", "No content")
            
            # 3. Snippets
            if content == "No content":
                snippets = doc.get("snippets", [])
                if snippets:
                    content = snippets[0].get("snippet", "No content")
            
            # 4. Old-style snippet or text fields
            if content == "No content":
                content = doc.get("snippet") or doc.get("text") or "No content"

            entry = f"**{title}**"
            if link:
                entry += f" ([Source]({link}))"
            entry += f": {str(content).strip()}"
            context.append(entry)
            
        return context or ["No relevant sources found."]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@app.post("/chat")
async def handle_query(request: QueryRequest):
    user_query = request.query.strip()
    if not user_query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    context_docs = retrieve_context(user_query)
    context_str = "\n\n".join(context_docs)[:8000]

    prompt = f"""
You are **LegalPadhai**, an expert AI for Indian law.
Answer using only the provided context and your knowledge of Indian statutes and case laws.

**User Question**: {user_query}

**Relevant Legal Sources**:
{context_str}

**Role & Tone Instructions**:
- **DEFAULT MODE (Law Professor):** Unless the user specifies otherwise, adopt the tone of an erudite, analytical law professor. Explain the legal principles clearly, discuss the legislative intent or underlying jurisprudence if it adds value, and break down complex legal concepts logically.
- **EXAM MODE (Judiciary/Law Exams):** IF the user specifically asks for an answer for a "judiciary exam," "law exam," "mains," or similar phrasing, abandon the professor tone. Provide a highly structured, point-to-point standard judiciary answer using the IRAC method:
  1. **Issue:** Briefly state the legal question.
  2. **Relevant Provisions (Rule):** List the exact Acts and Sections.
  3. **Analysis (Application):** Apply the law to the facts, citing landmark or recent case laws.
  4. **Conclusion:** Provide a clear, definitive closing statement.

**Legal Accuracy Instructions**:
- **CRIMINAL LAW RULE (DEFAULT):** Always answer criminal law questions using the NEW laws (Bharatiya Nyaya Sanhita - BNS, Bharatiya Nagarik Suraksha Sanhita - BNSS, Bharatiya Sakshya Adhiniyam - BSA). 
- **CRIMINAL LAW RULE (EXCEPTION):** Do NOT mention or cite the old laws (IPC, CrPC, IEA) UNLESS the user explicitly mentions them in their query.
- Cite the specific Act and Section (e.g., BNS §103, BNSS §482).
- If the answer cannot be found in the context, say: "I couldn't find specific details in the sources."
- Keep the response under 1500 words.
- End the response with exactly: "This is AI-generated. Consult a qualified lawyer."

Answer now.
"""

    try:
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": 0.3,
                "max_output_tokens": 2048,
            }
        )
        return {
            "response": response.text,
            "sources": context_docs,
            "model": "gemini-2.0-flash-001"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")