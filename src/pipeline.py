import os
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from dotenv import load_dotenv

load_dotenv()

# Estado compartido entre todos los nodos
class PipelineState(TypedDict):
    ofertas_nuevas: int
    embeddings_generados: int
    ofertas_evaluadas: int
    ofertas_notificadas: int
    error: str

# Nodo 1: Collector
def node_collector(state: PipelineState) -> PipelineState:
    print("\n[PIPELINE] Nodo 1: Collector")
    try:
        from collector import collect
        nuevas = collect()
        print(f"[PIPELINE] Ofertas nuevas: {nuevas}")
        return {**state, "ofertas_nuevas": nuevas, "error": ""}
    except Exception as e:
        print(f"[PIPELINE] Error en collector: {e}")
        return {**state, "error": f"collector: {str(e)}"}

# Nodo 2: Embedder
def node_embedder(state: PipelineState) -> PipelineState:
    print("\n[PIPELINE] Nodo 2: Embedder")
    try:
        from embedder import score_jobs
        score_jobs()
        return {**state, "embeddings_generados": state["ofertas_nuevas"], "error": ""}
    except Exception as e:
        print(f"[PIPELINE] Error en embedder: {e}")
        return {**state, "error": f"embedder: {str(e)}"}

# Nodo 3: Matcher
def node_matcher(state: PipelineState) -> PipelineState:
    print("\n[PIPELINE] Nodo 3: Matcher")
    try:
        from matcher import run_matcher
        run_matcher(top_n=20)
        return {**state, "ofertas_evaluadas": 20, "error": ""}
    except Exception as e:
        print(f"[PIPELINE] Error en matcher: {e}")
        return {**state, "error": f"matcher: {str(e)}"}

# Nodo 4: Notifier
def node_notifier(state: PipelineState) -> PipelineState:
    print("\n[PIPELINE] Nodo 4: Notifier")
    try:
        from notifier import notify
        notify()
        return {**state, "error": ""}
    except Exception as e:
        print(f"[PIPELINE] Error en notifier: {e}")
        return {**state, "error": f"notifier: {str(e)}"}

# Nodo 5: Error handler
def node_error(state: PipelineState) -> PipelineState:
    print(f"\n[PIPELINE] Error detectado: {state['error']}")
    print("[PIPELINE] Pipeline detenido. Revisar logs.")
    return state

# Decisión: continuar o ir a error
def should_continue(state: PipelineState) -> str:
    if state.get("error"):
        return "error"
    return "continue"

# Decisión después del collector: hay ofertas nuevas?
def has_new_jobs(state: PipelineState) -> str:
    if state.get("error"):
        return "error"
    if state["ofertas_nuevas"] == 0:
        print("[PIPELINE] No hay ofertas nuevas. Pipeline completado.")
        return "no_jobs"
    return "continue"

def build_pipeline():
    graph = StateGraph(PipelineState)

    # Añadir nodos
    graph.add_node("collector", node_collector)
    graph.add_node("embedder", node_embedder)
    graph.add_node("matcher", node_matcher)
    graph.add_node("notifier", node_notifier)
    graph.add_node("error_handler", node_error)

    # Nodo de entrada
    graph.set_entry_point("collector")

    # Transiciones con condiciones
    graph.add_conditional_edges(
        "collector",
        has_new_jobs,
        {
            "continue": "embedder",
            "no_jobs": "notifier",
            "error": "error_handler"
        }
    )

    graph.add_conditional_edges(
        "embedder",
        should_continue,
        {
            "continue": "matcher",
            "error": "error_handler"
        }
    )

    graph.add_conditional_edges(
        "matcher",
        should_continue,
        {
            "continue": "notifier",
            "error": "error_handler"
        }
    )

    graph.add_edge("notifier", END)
    graph.add_edge("error_handler", END)

    return graph.compile()

if __name__ == "__main__":
    pipeline = build_pipeline()

    initial_state = PipelineState(
        ofertas_nuevas=0,
        embeddings_generados=0,
        ofertas_evaluadas=0,
        ofertas_notificadas=0,
        error=""
    )

    print("="*60)
    print("INICIANDO PIPELINE JOB HUNTER AI")
    print("="*60)

    result = pipeline.invoke(initial_state)

    print("\n" + "="*60)
    print("PIPELINE COMPLETADO")
    print(f"Ofertas nuevas encontradas: {result['ofertas_nuevas']}")
    print(f"Ofertas evaluadas por Claude: {result['ofertas_evaluadas']}")
    print(f"Error: {result['error'] or 'ninguno'}")
    print("="*60)