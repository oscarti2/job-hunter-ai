from database import get_top_jobs_for_notification, get_top_jobs_by_rag

jobs_para_notificar = get_top_jobs_for_notification()
print(f"Ofertas listas para notificar: {len(jobs_para_notificar)}")

jobs_para_matcher = get_top_jobs_by_rag()
print(f"Ofertas pendientes de evaluar con Claude: {len(jobs_para_matcher)}")