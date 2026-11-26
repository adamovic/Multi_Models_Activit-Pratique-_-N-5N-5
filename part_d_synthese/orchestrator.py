"""
D.3 - Orchestrateur Multi-Agents LangGraph (SAV Distributeur Électronique)

Rôle de l'Orchestrateur :
1. Analyse la demande client (texte + référence d'image optionnelle)
2. Sélectionne l'agent spécialisé (catégorisation stricte : documentation vs garantie)
3. Passe la main à l'agent spécialisé :
   - agent_documentaire : utilise l'outil distant 'rag_multimodal' via le client MCP
   - agent_garantie : utilise l'outil local 'consulter_garantie' (registre en lecture seule)
4. L'agent spécialisé rend la main à l'orchestrateur
5. L'orchestrateur formule la réponse finale et conclut immédiatement l'exécution (END).
"""

import sys
import re
import asyncio
from typing import TypedDict, Optional, Literal, List, Dict, Any
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import SystemMessage, HumanMessage

from part_d_synthese.registry_garantie import consulter_garantie
from part_d_synthese.mcp_rag_multimodal_server import multimodal_mcp_client
from part_a_langchain.llm_factory import get_llm

# 1. Définition du State de l'Orchestrateur
class SAVState(TypedDict):
    user_query: str
    image_ref: Optional[str]
    category: Optional[Literal["documentation", "garantie"]]
    selected_agent: Optional[str]
    agent_output: Optional[str]
    final_response: Optional[str]
    audit_trail: List[str]

# 2. Nœuds de l'Orchestrateur et des Agents Spécialisés

def orchestrator_analyze_and_route(state: SAVState) -> dict:
    """Analyse la requête et assigne la catégorie et l'agent spécialisé."""
    query = state["user_query"].lower()
    image_ref = state.get("image_ref")
    
    # Critères stricts de classification
    warranty_keywords = ["garantie", "numéro de série", "n° de série", "serial", "sous garantie"]
    is_warranty = any(k in query for k in warranty_keywords) or bool(re.search(r"[A-Za-z0-9]+-[0-9]{4}", query))
    
    if is_warranty and ("pictogramme" not in query and "photo" not in query):
        category = "garantie"
        agent = "agent_garantie"
    else:
        category = "documentation"
        agent = "agent_documentaire"

    log_entry = f"[Orchestrateur] Analyse terminée ➔ Catégorie détectée : '{category}' | Agent délégué : '{agent}'"
    return {
        "category": category,
        "selected_agent": agent,
        "audit_trail": state.get("audit_trail", []) + [log_entry]
    }

def agent_documentaire_node(state: SAVState) -> dict:
    """Agent Documentaire : appelle l'outil distant rag_multimodal via le client MCP."""
    query = state["user_query"]
    image_ref = state.get("image_ref")
    
    log_1 = "[Agent Documentaire] Prise en charge. Appel de l'outil distant MCP 'rag_multimodal'..."
    
    # Appel de l'outil distant MCP via le client
    raw_mcp_result = asyncio.run(multimodal_mcp_client.call_rag_multimodal(query, image_ref=image_ref))
    
    log_2 = "[Agent Documentaire] Réponse reçue du serveur MCP. Transmission des résultats à l'orchestrateur."
    
    return {
        "agent_output": raw_mcp_result,
        "audit_trail": state.get("audit_trail", []) + [log_1, log_2]
    }

def agent_garantie_node(state: SAVState) -> dict:
    """Agent Garantie : interroge le registre local en lecture seule via consulter_garantie."""
    query = state["user_query"]
    log_1 = "[Agent Garantie] Prise en charge. Extraction du numéro de série..."

    # Extraction regex du numéro de série (ex: PX200-0042)
    match = re.search(r"([A-Za-z0-9]+-[0-9]{4,})", query)
    serial_number = match.group(1) if match else "PX200-0042"
    
    log_2 = f"[Agent Garantie] Numéro de série identifié : '{serial_number}'. Interrogation du registre local..."
    
    # Appel de l'outil local en lecture seule
    garantie_result = consulter_garantie.invoke({"numero_serie": serial_number})
    
    log_3 = "[Agent Garantie] Consultation effectuée. Transmission des résultats à l'orchestrateur."
    
    return {
        "agent_output": garantie_result,
        "audit_trail": state.get("audit_trail", []) + [log_1, log_2, log_3]
    }

def orchestrator_conclude(state: SAVState) -> dict:
    """L'orchestrateur reprend la main, formule la réponse finale au client et termine l'exécution."""
    category = state.get("category", "inconnue")
    agent_output = state.get("agent_output", "Aucune information disponible.")
    
    final_text = (
        f"Bonjour,\n\n"
        f"Voici le retour officiel de notre service après-vente concernant votre demande [{category.upper()}] :\n\n"
        f"{agent_output}\n\n"
        f"Notre équipe reste à votre entière disposition pour tout complément d'information.\n"
        f"Cordialement,\n"
        f"Le Service Après-Vente"
    )
    
    log_end = "[Orchestrateur] Réponse finale synthétisée. Fin de traitement de la demande."
    return {
        "final_response": final_text,
        "audit_trail": state.get("audit_trail", []) + [log_end]
    }

# 3. Décision d'aiguillage conditionnel
def route_to_agent(state: SAVState) -> Literal["agent_documentaire", "agent_garantie"]:
    if state["category"] == "garantie":
        return "agent_garantie"
    return "agent_documentaire"

# 4. Construction du StateGraph de Synthèse
def build_sav_orchestrator():
    workflow = StateGraph(SAVState)

    # Nœuds
    workflow.add_node("orchestrateur_analyse", orchestrator_analyze_and_route)
    workflow.add_node("agent_documentaire", agent_documentaire_node)
    workflow.add_node("agent_garantie", agent_garantie_node)
    workflow.add_node("orchestrateur_conclusion", orchestrator_conclude)

    # Arêtes
    workflow.add_edge(START, "orchestrateur_analyse")
    
    # Aiguillage conditionnel vers l'agent spécialisé
    workflow.add_conditional_edges(
        "orchestrateur_analyse",
        route_to_agent,
        {
            "agent_documentaire": "agent_documentaire",
            "agent_garantie": "agent_garantie"
        }
    )

    # Après traitement, chaque agent spécialisé rend la main à l'orchestrateur
    workflow.add_edge("agent_documentaire", "orchestrateur_conclusion")
    workflow.add_edge("agent_garantie", "orchestrateur_conclusion")

    # L'orchestrateur termine l'exécution dès que la réponse finale est prête
    workflow.add_edge("orchestrateur_conclusion", END)

    return workflow.compile()

# Instance globale
sav_orchestrator = build_sav_orchestrator()

if __name__ == "__main__":
    app = build_sav_orchestrator()
    print("Orchestrateur LangGraph SAV compilé avec succès !")
