import os
import json
import pickle
import numpy as np
from anthropic import Anthropic
from dotenv import load_dotenv
from database import get_connection

load_dotenv()

client = Anthropic()

CV_SUMMARY = """
Nombre: Oscar Cuevas
Rol objetivo: CDAO / Director de Datos & IA
Experiencia: 20+ años liderando transformación de datos e IA en grandes organizaciones
Último rol: CDAO en Sacyr (IBEX 35)
Experiencia previa: Head of Data en Alcampo, Head of Data & BI en SEUR (Grupo DPD)

Tecnologías clave: Microsoft Fabric, Azure AI Foundry, GCP, RAG, agentes MCP/A2A,
LLM Eval, EU AI Act, ISO 42001, Power BI, Databricks

Criterios de búsqueda:
- Rol mínimo: Manager/Director/Head of, preferiblemente C-suite
- Sector: tecnológico o empresa grande con fuerte componente técnico
- Excluir: consultoras (Accenture, Deloitte, PwC, Capgemini y similares)
- Zona gris (boutiques digitales): incluir con advertencia en justificación
- Modalidad: indiferente (remoto/presencial/híbrido)
- Geografía: España e internacional
"""

SYSTEM_PROMPT = """Eres un evaluador experto en selección de perfiles directivos de Datos e IA.

Tu tarea es evaluar si una oferta de trabajo encaja con el perfil de un candidato.

Devuelve ÚNICAMENTE un JSON con esta estructura exacta, sin texto adicional, sin markdown, sin backticks:
{
    "score": <número entre 0 y 100>,
    "encaja": <true o false>,
    "motivos_positivos": ["motivo1", "motivo2"],
    "motivos_negativos": ["motivo1", "motivo2"],
    "advertencias": ["advertencia1"],
    "recomendacion": "<una frase concisa>"
}

Criterios de scoring:
90-100: Encaje perfecto. Rol directivo senior en empresa técnica grande.
70-89:  Buen encaje. Algún criterio no cumplido pero rol relevante.
50-69:  Encaje parcial. Verificar detalles. Posible zona gris.
30-49:  Encaje bajo. Falta nivel jerárquico o sector no adecuado.
0-29:   No encaja. Consultora, rol operativo, o sector irrelevante.

Regla crítica: Si es consultora clara (Accenture, Deloitte, PwC, Capgemini, 
McKinsey, KPMG, EY, Gfi, CGI y similares) el score máximo es 25.
Si hay duda sobre si el rol es interno o de consultoría, score normal 
pero añade advertencia en el campo advertencias."""


def evaluate_job_with_claude(job):
    job_text = f"""
Título: {job['title']}
Empresa: {job['company']}
Ubicación: {job['location']}
Descripción: {job['description'] or 'No disponible'}
Salario: {job['salary_min']} - {job['salary_max']}
"""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Perfil del candidato:\n{CV_SUMMARY}\n\nOferta a evaluar:\n{job_text}"
            }
        ]
    )
    raw = response.content[0].text.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)


def save_claude_score(job_id, score, justification):
    conn = get_connection()
    conn.execute(
        'UPDATE jobs SET score_claude = ?, score_claude_justification = ? WHERE id = ?',
        (score, justification, job_id)
    )
    conn.commit()
    conn.close()


def run_matcher(top_n=20):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, title, company, location, description, salary_min, salary_max, score, url
        FROM jobs
        WHERE score IS NOT NULL
        AND score_claude IS NULL
        ORDER BY score DESC
        LIMIT ?
    ''', (top_n,))
    columns = ['id', 'title', 'company', 'location', 'description',
               'salary_min', 'salary_max', 'rag_score', 'url']
    jobs = [dict(zip(columns, row)) for row in cursor.fetchall()]
    conn.close()

    if not jobs:
        print("No hay ofertas nuevas para evaluar. Todas ya tienen score de Claude.")
    else:
        print(f"Evaluando {len(jobs)} ofertas nuevas con Claude...\n")
        for i, job in enumerate(jobs):
            print(f"[{i+1}/{len(jobs)}] {job['title']} - {job['company']}")
            try:
                evaluation = evaluate_job_with_claude(job)
                score = evaluation['score']
                justification = evaluation['recomendacion']
                save_claude_score(job['id'], score, justification)
                print(f"  Score: {score} | {justification}")
            except Exception as e:
                print(f"  Error evaluando: {e}")

    conn2 = get_connection()
    cursor2 = conn2.cursor()
    cursor2.execute('''
        SELECT title, company, url, score, score_claude, score_claude_justification
        FROM jobs
        WHERE score_claude IS NOT NULL
        ORDER BY score_claude DESC
        LIMIT 10
    ''')
    results = cursor2.fetchall()
    conn2.close()

    print("\n" + "="*60)
    print("TOP OFERTAS RECOMENDADAS POR CLAUDE")
    print("="*60)

    for title, company, url, rag_score, claude_score, justification in results:
        if claude_score >= 50:
            print(f"\n{'='*40}")
            print(f"Score Claude: {claude_score}/100 | RAG: {rag_score:.3f}")
            print(f"Rol: {title}")
            print(f"Empresa: {company}")
            print(f"Recomendación: {justification}")
            print(f"URL: {url}")


if __name__ == "__main__":
    run_matcher()