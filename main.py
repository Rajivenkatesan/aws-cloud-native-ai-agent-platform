import json, os, re, uuid
import boto3
from botocore.exceptions import ClientError, BotoCoreError
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv()
REGION = os.getenv("AWS_REGION", "ap-south-1")
MODEL = os.getenv("BEDROCK_MODEL_ID", "amazon.nova-lite-v1:0")
BUCKET = os.getenv("S3_BUCKET", "")
app = FastAPI(title="AWS Cloud-Native AI Agent Platform")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)

class RagRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    limit: int = Field(default=4, ge=1, le=10)

def aws(service):
    return boto3.client(service, region_name=REGION)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/chat")
def chat(req: ChatRequest):
    try:
        payload = {
            "schemaVersion": "messages-v1",
            "messages": [{"role": "user", "content": [{"text": req.message}]}],
            "inferenceConfig": {"maxTokens": 800, "temperature": 0.4, "topP": 0.9}
        }
        result = aws("bedrock-runtime").invoke_model(
            modelId=MODEL, body=json.dumps(payload),
            contentType="application/json", accept="application/json"
        )
        data = json.loads(result["body"].read())
        chunks = data.get("output", {}).get("message", {}).get("content", [])
        answer = "\n".join(x.get("text", "") for x in chunks if x.get("text"))
        return {"answer": answer or "No text returned.", "model": MODEL}
    except (ClientError, BotoCoreError) as exc:
        raise HTTPException(status_code=502, detail=f"Bedrock request failed: {exc}")

@app.post("/api/documents")
async def upload(file: UploadFile = File(...)):
    if not BUCKET:
        raise HTTPException(status_code=503, detail="Set S3_BUCKET first.")
    filename = re.sub(r"[^A-Za-z0-9._-]", "_", file.filename or "document.txt")
    if not filename.lower().endswith(".txt"):
        raise HTTPException(status_code=415, detail="Only .txt files are supported in this starter.")
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Maximum upload size is 5 MB.")
    key = f"uploads/{uuid.uuid4().hex}/{filename}"
    try:
        aws("s3").put_object(Bucket=BUCKET, Key=key, Body=content,
                            ContentType="text/plain", ServerSideEncryption="AES256")
        return {"uploaded": True, "key": key}
    except (ClientError, BotoCoreError) as exc:
        raise HTTPException(status_code=502, detail=f"S3 upload failed: {exc}")

@app.post("/api/rag/query")
def rag(req: RagRequest):
    if not BUCKET:
        raise HTTPException(status_code=503, detail="Set S3_BUCKET first.")
    try:
        s3 = aws("s3")
        listing = s3.list_objects_v2(Bucket=BUCKET, Prefix="uploads/")
        terms = set(re.findall(r"\w+", req.question.lower()))
        hits = []
        for obj in listing.get("Contents", []):
            if not obj["Key"].endswith(".txt"):
                continue
            text = s3.get_object(Bucket=BUCKET, Key=obj["Key"])["Body"].read().decode("utf-8", "ignore")
            for start in range(0, len(text), 750):
                chunk = text[start:start+900]
                score = len(terms & set(re.findall(r"\w+", chunk.lower())))
                if score:
                    hits.append((score, obj["Key"], chunk))
        hits.sort(key=lambda item: item[0], reverse=True)
        return {"matches": [{"score": s, "key": k, "text": t} for s, k, t in hits[:req.limit]],
                "note": "Lexical demo only. Add embeddings, vector storage and user authorization."}
    except (ClientError, BotoCoreError) as exc:
        raise HTTPException(status_code=502, detail=f"S3 retrieval failed: {exc}")
