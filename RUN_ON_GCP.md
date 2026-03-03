# 🚀 Deploy LegalPadhai RAG to GCP Cloud Run

Use this guide to deploy your LegalPadhai RAG application to Google Cloud Platform. 

### 1️⃣ Project Constants
Ensure these match your actual GCP environment:
- **Project ID:** `pelagic-arch-472908-f8`
- **Region:** `us-central1`
- **DataStore ID:** `bookishguider_1762709388242`

---

### 2️⃣ Step-by-Step Deployment Commands

Run these commands from your project root: `/Users/karmansingh/Desktop/legalpadhai-rag-deploy`

#### A. Set your default project
```bash
gcloud config set project pelagic-arch-472908-f8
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
  --set-env-vars PROJECT_ID=pelagic-arch-472908-f8 \
  --set-env-vars DATASTORE_ID=bookishguider_1762709388242 \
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

1. **Authentication:** Ensure you are logged in correctly:
   ```bash
   gcloud auth login
   gcloud auth application-default login
   ```
2. **Logs:** View real-time logs if something fails:
   ```bash
   gcloud run logs read --service legalpadhai-rag-api --region us-central1
   ```
3. **IAM Permissions:** Ensure your Cloud Run service account has `Search Editor` and `Vertex AI User` roles.
