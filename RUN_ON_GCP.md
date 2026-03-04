# 🚀 Deploy LegalPadhai RAG to GCP Cloud Run

Use this guide to deploy your LegalPadhai RAG application to Google Cloud Platform. 

### 1️⃣ Project Constants
Ensure these match your actual GCP environment (from your `.env`):
- **Project ID:** `avid-atrium-481911-u5`
- **Region:** `us-central1`
- **DataStore ID:** `legpad_1772528457198`

---

### 2️⃣ Step-by-Step Deployment Commands

Run these commands from your project root: `/Users/karmansingh/Desktop/legalpadhai-rag-deploy`

#### A. Set your default project
```bash
gcloud config set project avid-atrium-481911-u5
```

#### B. Enable required APIs (Run once)
```bash
gcloud services enable \
    run.googleapis.com \
    aiplatform.googleapis.com \
    discoveryengine.googleapis.com \
    artifactregistry.googleapis.com \
    cloudbuild.googleapis.com
```

#### C. Deploy to Cloud Run
This single command builds your container, uploads it to the Registry, and starts the service.

```bash
gcloud run deploy legalpadhai-rag-api \
  --source . \
  --region us-central1 \
  --set-env-vars PROJECT_ID=avid-atrium-481911-u5 \
  --set-env-vars DATASTORE_ID=legpad_1772528457198 \
  --set-env-vars VERTEX_LOCATION=us-central1 \
  --set-env-vars DISCOVERY_LOCATION=global \
  --allow-unauthenticated
```

---

### 3️⃣ Test Your Deployment

Once the command above finishes, it will print a **Service URL** (e.g., `https://legalpadhai-rag-api-xxxx.a.run.app`). 

#### Check Health
Replace `YOUR_SERVICE_URL` with your actual URL:
```bash
curl -X GET "YOUR_SERVICE_URL/health"
```

#### Ask a Legal Question
```bash
curl -X POST "YOUR_SERVICE_URL/chat" \
     -H "Content-Type: application/json" \
     -d '{"query": "What is the punishment for theft under BNS?"}'
```

---

### 🛠 Troubleshooting

1. **Authentication:** The application now uses `googlservice.json` for authentication automatically. Ensure this file is present in the project root. For local testing, you don't need `gcloud auth login` once this is set up.
2. **Logs:** View real-time logs if something fails:
   ```bash
   gcloud run logs read --service legalpadhai-rag-api --region us-central1
   ```
3. **IAM Permissions:** Ensure the service account in `googlservice.json` (`fastapi-discovery-sa@avid-atrium-481911-u5.iam.gserviceaccount.com`) has the following roles:
   - `Vertex AI User`
   - `Discovery Engine Viewer` (or `Editor`)
