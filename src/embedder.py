import numpy as np
import pickle
import sqlite3
from sentence_transformers import SentenceTransformer
from database import get_connection

model = SentenceTransformer('all-MiniLM-L6-v2')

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

def generate_cv_embedding():
    embedding = model.encode(CV_TEXT)
    np.save("cv_embedding.npy", embedding)
    print(f"CV embedding generado. Dimensiones: {embedding.shape}")
    return embedding

def generate_job_embeddings():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, title, company, description FROM jobs WHERE embedding IS NULL')
    jobs = cursor.fetchall()
    print(f"Generando embeddings para {len(jobs)} ofertas...")

    for job_id, title, company, description in jobs:
        text = f"{title} {company} {description or ''}"
        embedding = model.encode(text)
        embedding_blob = pickle.dumps(embedding)
        cursor.execute('UPDATE jobs SET embedding = ? WHERE id = ?', 
                      (embedding_blob, job_id))

    conn.commit()
    conn.close()
    print("Embeddings de ofertas generados.")

def compute_similarity(cv_embedding, job_embedding_blob):
    job_embedding = pickle.loads(job_embedding_blob)
    similarity = np.dot(cv_embedding, job_embedding) / (
        np.linalg.norm(cv_embedding) * np.linalg.norm(job_embedding)
    )
    return float(similarity)

def score_jobs():
    cv_embedding = generate_cv_embedding()
    generate_job_embeddings()

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, title, company, embedding FROM jobs WHERE embedding IS NOT NULL')
    jobs = cursor.fetchall()

    print("\nScoring ofertas por similitud con el CV:")
    results = []
    for job_id, title, company, embedding_blob in jobs:
        score = compute_similarity(cv_embedding, embedding_blob)
        results.append((score, title, company, job_id))
        cursor.execute('UPDATE jobs SET score = ? WHERE id = ?', (score, job_id))

    conn.commit()
    conn.close()

    results.sort(reverse=True)
    print("\nTop 10 ofertas por similitud RAG:")
    for score, title, company, _ in results[:10]:
        print(f"  {score:.3f} → {title} - {company}")

    print("\nBottom 5 (peor match):")
    for score, title, company, _ in results[-5:]:
        print(f"  {score:.3f} → {title} - {company}")

if __name__ == "__main__":
    score_jobs()