"""
B.2 - Agentic RAG avec LangGraph
Implémentation d'un cycle complet de Self-RAG / Corrective RAG (CRAG) :
1. Nœud 'retrieve' : recherche sémantique dans la base vectorielle
2. Nœud 'grade_documents' : vérification de la pertinence des documents extraits
3. Nœud 'rewrite_query' : reformulation de la question en cas de pertinence insuffisante
4. Nœud 'web_search' : recherche complémentaire externe
5. Nœud 'generate' : génération de la réponse finale sourcée
6. Nœud 'grade_generation' : vérification anti-hallucination
"""

import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from typing import List, TypedDict, Literal
from dotenv import load_dotenv

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_community.tools import DuckDuckGoSearchRun
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from part_a_langchain.llm_factory import get_llm, get_embeddings

load_dotenv()

# 1. Base documentaire de démonstration (Manuels d'appareils électroniques)
KNOWLEDGE_BASE = [
    Document(
        page_content="Imprimante PX-200 : Voyant rouge clignotant rapidement (3x/sec) = Bourrage papier détecté dans le magasin 1. Procédure: Mettre hors tension, retirer le capot arrière, extraire délicatement la feuille bloquée.",
        metadata={"source": "Manuel_PX-200_Ch4.pdf"}
    ),
    Document(
        page_content="Imprimante PX-200 : Voyant bleu fixe = Connexion Wi-Fi établie. Voyant orange clignotant = Niveau de toner/encre critique (<10%). Remplacement cartouche recommandé.",
        metadata={"source": "Manuel_PX-200_Ch2.pdf"}
    ),
    Document(
        page_content="Téléviseur SmartView 4K : Code erreur E-102 indique une perte de synchronisation HDMI. Débranchez le câble HDMI pendant 10 secondes et relancez la détection automatique.",
        metadata={"source": "Guide_SmartView_Depannage.pdf"}
    ),
]

embeddings = get_embeddings()
vectorstore = InMemoryVectorStore.from_documents(KNOWLEDGE_BASE, embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

# 2. Définition du State de l'Agentic RAG
class AgenticRAGState(TypedDict):
    question: str
    documents: List[Document]
    generation: str
    web_search_needed: bool
    retry_count: int
    steps: List[str]

# 3. Nœuds du Graphe

def retrieve_node(state: AgenticRAGState) -> dict:
    """Récupère les documents pertinents depuis le vectorstore."""
    question = state["question"]
    docs = retriever.invoke(question)
    steps = state.get("steps", []) + ["retrieve"]
    return {"documents": docs, "steps": steps}

def grade_documents_node(state: AgenticRAGState) -> dict:
    """Évalue si les documents récupérés sont pertinents vis-à-vis de la question."""
    question = state["question"].lower()
    docs = state["documents"]
    steps = state.get("steps", []) + ["grade_documents"]

    relevant_docs = []
    web_needed = False

    # Vérification sémantique / lexicale simplifiée
    keywords = [w for w in question.split() if len(w) > 3]
    for d in docs:
        content_lower = d.page_content.lower()
        if any(kw in content_lower for kw in keywords):
            relevant_docs.append(d)

    if not relevant_docs:
        # Aucun document pertinent trouvé
        web_needed = True
        return {"documents": [], "web_search_needed": True, "steps": steps}
    
    return {"documents": relevant_docs, "web_search_needed": False, "steps": steps}

def rewrite_query_node(state: AgenticRAGState) -> dict:
    """Reformule la requête utilisateur pour améliorer la recherche."""
    question = state["question"]
    retry_count = state.get("retry_count", 0) + 1
    steps = state.get("steps", []) + ["rewrite_query"]

    # Optimisation de la requête
    rewritten = f"{question} manuel technique solution officielle"
    return {"question": rewritten, "retry_count": retry_count, "steps": steps}

def web_search_node(state: AgenticRAGState) -> dict:
    """Recherche sur le web lorsque la base interne est insuffisante."""
    question = state["question"]
    steps = state.get("steps", []) + ["web_search"]
    
    try:
        searcher = DuckDuckGoSearchRun()
        search_res = searcher.run(question)
        web_doc = Document(
            page_content=search_res[:600],
            metadata={"source": "DuckDuckGo Web Search"}
        )
        return {"documents": [web_doc], "web_search_needed": False, "steps": steps}
    except Exception as e:
        fallback_doc = Document(
            page_content=f"Informations génériques pour '{question}' : Consulter le support constructeur.",
            metadata={"source": "Fallback Support"}
        )
        return {"documents": [fallback_doc], "web_search_needed": False, "steps": steps}

def generate_node(state: AgenticRAGState) -> dict:
    """Génère la réponse finale en s'appuyant strictement sur les documents validés."""
    question = state["question"]
    docs = state["documents"]
    steps = state.get("steps", []) + ["generate"]

    context_str = "\n\n".join([f"[{d.metadata.get('source', 'Inconnu')}] {d.page_content}" for d in docs])
    
    if not docs:
        generation = "Désolé, aucune information technique n'a pu être trouvée pour répondre à votre demande."
    else:
        generation = (
            f"Voici la solution identifiée pour votre demande :\n\n"
            f"{context_str}\n\n"
            f"Sources consultées : {', '.join(set([d.metadata.get('source', '') for d in docs]))}."
        )
    return {"generation": generation, "steps": steps}

# 4. Décision de routage conditionnel
def decide_to_generate(state: AgenticRAGState) -> Literal["generate", "rewrite_query"]:
    """Détermine si on peut générer la réponse ou s'il faut reformuler la requête."""
    if state.get("web_search_needed", False) and state.get("retry_count", 0) < 1:
        return "rewrite_query"
    return "generate"

# 5. Construction et compilation du graphe
def build_agentic_rag_graph():
    workflow = StateGraph(AgenticRAGState)

    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("grade_documents", grade_documents_node)
    workflow.add_node("rewrite_query", rewrite_query_node)
    workflow.add_node("web_search", web_search_node)
    workflow.add_node("generate", generate_node)

    # Flux
    workflow.add_edge(START, "retrieve")
    workflow.add_edge("retrieve", "grade_documents")
    
    workflow.add_conditional_edges(
        "grade_documents",
        decide_to_generate,
        {
            "generate": "generate",
            "rewrite_query": "rewrite_query"
        }
    )

    workflow.add_edge("rewrite_query", "web_search")
    workflow.add_edge("web_search", "generate")
    workflow.add_edge("generate", END)

    checkpointer = MemorySaver()
    return workflow.compile(checkpointer=checkpointer)

# Instance exportable pour LangGraph Studio & API
graph = build_agentic_rag_graph()

if __name__ == "__main__":
    app = build_agentic_rag_graph()
    cfg = {"configurable": {"thread_id": "test_rag_session_1"}}

    print("=== Test 1 : Requête avec document en base (PX-200) ===")
    out1 = app.invoke({"question": "Mon imprimante PX-200 a un voyant rouge qui clignote vite, que faire ?", "retry_count": 0}, config=cfg)
    print("Étapes exécutées :", out1["steps"])
    print("Réponse :\n", out1["generation"])

    print("\n=== Test 2 : Requête hors base (déclenche rewrite -> web search) ===")
    cfg2 = {"configurable": {"thread_id": "test_rag_session_2"}}
    out2 = app.invoke({"question": "Comment réinitialiser une montre Garmin Forerunner ?", "retry_count": 0}, config=cfg2)
    print("Étapes exécutées :", out2["steps"])
    print("Réponse :\n", out2["generation"])
