import os
import json
from anthropic import Anthropic
from dotenv import load_dotenv
from database import get_top_jobs_by_rag, update_claude_score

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

Regla crítica: Si es consultora clara el score máximo es 25.
Si hay duda sobre si el rol es interno o de consultoría, score normal
pero añade advertencia en el campo advertencias."""


def evaluate_job_with_claude(job):
    job_text = f"""
Título: {job.get('title')}
Empresa: {job.get('company')}
Ubicación: {job.get('location')}
Descripción: {job.get('description') or 'No disponible'}
Salario: {job.get('salary_min')} - {job.get('salary_max')}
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


def run_matcher(top_n=20):
    jobs = get_top_jobs_by_rag(limit=top_n)

    if not jobs:
        print("No hay ofertas nuevas para evaluar por Claude.")
        return

    print(f"Evaluando {len(jobs)} ofertas con Claude...\n")

    for i, job in enumerate(jobs):
        print(f"[{i+1}/{len(jobs)}] {job.get('title')} - {job.get('company')}")
        try:
            evaluation = evaluate_job_with_claude(job)
            score = evaluation['score']
            justification = evaluation['recomendacion']
            update_claude_score(job['id'], score, justification)
            print(f"  Score: {score} | {justification}")
        except Exception as e:
            print(f"  Error: {e}")

    print("\nEvaluación completada.")


if __name__ == "__main__":
    run_matcher()