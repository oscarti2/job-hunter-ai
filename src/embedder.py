import pickle
import numpy as np
from vertexai.language_models import TextEmbeddingModel
import vertexai
from database import (
    get_jobs_without_embedding,
    update_embedding,
    get_unscored_jobs,
    update_score
)

vertexai.init(project="job-hunter-ai-oscar", location="europe-west1")
model = TextEmbeddingModel.from_pretrained("text-embedding-004")

CV_TEXT = """
CDAO con más de 20 años de experiencia liderando transformación de datos e IA
en grandes organizaciones. Construcción de funciones desde cero en entornos
con déficit estructural. Puente real entre negocio y tecnología.

Tecnologías: Microsoft Fabric, Databricks, Azure Synapse, Delta Lake, dbt, Power BI,
Azure AI Foundry, GCP Gemini, Azure OpenAI, GitHub Copilot.

Arquitecturas: RAG pipelines, sistemas agénticos MCP/A2A, orquestación multi-agente.

Evaluación y Gobierno: LLM Eval frameworks, guardrails, Prompt Shield, EU AI Act,
GDPR, ISO 42001.

Experiencia: CDAO en Sacyr IBEX 35, Head of Data en Alcampo,
Head of Data & BI en SEUR Grupo DPD, Fujitsu.

Busco: Director/Head of Data & AI en empresas grandes y técnicas
con alcance internacional. No roles operativos ni de analista.
"""

def generate_embedding(text):
    embeddings = model.get_embeddings([text])
    return embeddings[0].values

def generate_cv_embedding():
    embedding = generate_embedding(CV_TEXT)
    embedding_array = np.array(embedding)
    np.save("cv_embedding.npy", embedding_array)
    print(f"CV embedding generado. Dimensiones: {embedding_array.shape}")
    return embedding_array

def generate_job_embeddings():
    jobs = get_jobs_without_embedding()
    print(f"Generando embeddings para {len(jobs)} ofertas...")

    for job in jobs:
        text = f"{job['title']} {job.get('company', '')} {job.get('description', '')}"
        embedding = generate_embedding(text)
        embedding_blob = pickle.dumps(np.array(embedding))
        update_embedding(job["id"], embedding_blob)
        print(f"  ✓ {job['title']}")

def compute_similarity(cv_embedding, embedding_blob):
    job_embedding = pickle.loads(embedding_blob)
    similarity = np.dot(cv_embedding, job_embedding) / (
        np.linalg.norm(cv_embedding) * np.linalg.norm(job_embedding)
    )
    return float(similarity)

def score_jobs():
    cv_embedding = generate_cv_embedding()
    generate_job_embeddings()

    jobs = get_unscored_jobs()
    print(f"\nScoring {len(jobs)} ofertas por similitud con el CV:")

    results = []
    for job in jobs:
        if not job.get("embedding"):
            continue
        score = compute_similarity(cv_embedding, job["embedding"])
        update_score(job["id"], score)
        results.append((score, job.get("title"), job.get("company")))

    results.sort(reverse=True)
    print("\nTop 10 ofertas por similitud RAG:")
    for score, title, company in results[:10]:
        print(f"  {score:.3f} → {title} - {company}")

if __name__ == "__main__":
    score_jobs()