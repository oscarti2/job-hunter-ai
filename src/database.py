import os
from google.cloud import firestore
from datetime import datetime

def get_client():
    return firestore.Client(project="job-hunter-ai-oscar")

def job_exists(job_id):
    client = get_client()
    doc = client.collection("jobs").document(job_id).get()
    return doc.exists

def save_job(job):
    client = get_client()
    doc_ref = client.collection("jobs").document(job["id"])
    if not doc_ref.get().exists:
        doc_ref.set({
            "title": job.get("title"),
            "company": job.get("company"),
            "location": job.get("location"),
            "description": job.get("description"),
            "url": job.get("url"),
            "salary_min": job.get("salary_min"),
            "salary_max": job.get("salary_max"),
            "date_posted": job.get("date_posted"),
            "date_collected": datetime.utcnow().isoformat(),
            "embedding": None,
            "score": None,
            "score_claude": None,
            "score_claude_justification": None,
            "notified": False
        })

def get_unscored_jobs():
    client = get_client()
    docs = client.collection("jobs").where("score", "==", None).stream()
    return [doc.to_dict() | {"id": doc.id} for doc in docs]

def get_jobs_without_embedding():
    client = get_client()
    docs = client.collection("jobs").where("embedding", "==", None).stream()
    return [doc.to_dict() | {"id": doc.id} for doc in docs]

def update_embedding(job_id, embedding_blob):
    client = get_client()
    client.collection("jobs").document(job_id).update({
        "embedding": embedding_blob
    })

def update_score(job_id, score):
    client = get_client()
    client.collection("jobs").document(job_id).update({
        "score": score
    })

def update_claude_score(job_id, score, justification):
    client = get_client()
    client.collection("jobs").document(job_id).update({
        "score_claude": score,
        "score_claude_justification": justification
    })

def mark_as_notified(job_id):
    client = get_client()
    client.collection("jobs").document(job_id).update({
        "notified": True
    })

def get_top_jobs_for_notification(min_score=60, limit=5):
    client = get_client()
    docs = (
        client.collection("jobs")
        .where("score_claude", ">=", min_score)
        .where("notified", "==", False)
        .order_by("score_claude", direction=firestore.Query.DESCENDING)
        .limit(limit)
        .stream()
    )
    return [doc.to_dict() | {"id": doc.id} for doc in docs]

def get_top_jobs_by_rag(limit=20):
    client = get_client()
    docs = (
        client.collection("jobs")
        .where("score", "!=", None)
        .where("score_claude", "==", None)
        .order_by("score", direction=firestore.Query.DESCENDING)
        .limit(limit)
        .stream()
    )
    return [doc.to_dict() | {"id": doc.id} for doc in docs]