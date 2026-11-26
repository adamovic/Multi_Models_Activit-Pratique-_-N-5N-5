"""
B.1 - Bases de LangGraph
Démonstration des concepts fondamentaux :
- State & Schema (TypedDict, Sequence/List, add_messages reducer)
- Nodes (fonctions de traitement du state)
- Edges normaux & Conditional Edges (routage dynamique)
- Checkpointer (MemorySaver pour persistance et mémoire de conversation par thread)
- ToolNode & boucle agentique ReAct
"""

import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from typing import Annotated, Sequence, TypedDict, Literal
from dotenv import load_dotenv

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver

from part_a_langchain.llm_factory import get_llm

load_dotenv()

# 1. Définition des outils
@tool
def check_device_status(device_name: str) -> str:
    """Vérifie l'état opérationnel d'un appareil électronique."""
    catalog = {
        "imprimante": "Statut: En ligne. Prête à imprimer. Niveau d'encre: 85%.",
        "scanner": "Statut: En veille. Capteur calibré.",
        "routeur": "Statut: Opérationnel. 12 périphériques connectés."
    }
    return catalog.get(device_name.lower(), f"Appareil '{device_name}' non répertorié dans le parc matériel.")

tools = [check_device_status]

# 2. Définition de l'état (State)
class AgentState(TypedDict):
    # 'add_messages' assure la concaténation incrémentale propre des messages
    messages: Annotated[Sequence[BaseMessage], add_messages]
    sender: str

# 3. Définition du modèle et liaison des outils
llm = get_llm(model="gpt-4o-mini", temperature=0)
llm_with_tools = llm.bind_tools(tools)

# 4. Fonctions de nœuds (Nodes)
def agent_node(state: AgentState) -> dict:
    """Nœud Agent : appelle le LLM avec l'historique des messages."""
    messages = state["messages"]
    system_msg = SystemMessage(content="Tu es un assistant technique LangGraph. Utilise l'outil 'check_device_status' si besoin.")
    
    # Appel du modèle
    response = llm_with_tools.invoke([system_msg] + list(messages))
    return {"messages": [response], "sender": "Agent"}

# 5. Construction du StateGraph
def build_basic_graph():
    workflow = StateGraph(AgentState)

    # Ajout des nœuds
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", ToolNode(tools))

    # Définition des arêtes
    workflow.add_edge(START, "agent")

    # Arête conditionnelle : si l'agent a demandé un tool -> "tools", sinon -> END
    workflow.add_conditional_edges(
        "agent",
        tools_condition,
        {"tools": "tools", END: END}
    )

    # Retour des outils vers l'agent pour formuler la réponse finale
    workflow.add_edge("tools", "agent")

    # Configuration de la mémoire / Checkpointer pour les sessions multi-tours
    checkpointer = MemorySaver()
    app = workflow.compile(checkpointer=checkpointer)
    return app

# Graphe compilé exportable pour LangGraph Studio
graph = build_basic_graph()

if __name__ == "__main__":
    graph = build_basic_graph()
    
    # Test avec persistance de thread
    thread_config = {"configurable": {"thread_id": "session_test_42"}}

    print("=== Tour 1 : Question avec appel d'outil ===")
    inputs = {"messages": [HumanMessage(content="Quel est l'état actuel de mon imprimante ?")]}
    output = graph.invoke(inputs, config=thread_config)
    last_msg = output["messages"][-1]
    print("Réponse Agent :", last_msg.content)

    print("\n=== Tour 2 : Question s'appuyant sur l'historique du thread ===")
    inputs_2 = {"messages": [HumanMessage(content="Et pour le scanner ?")]}
    output_2 = graph.invoke(inputs_2, config=thread_config)
    print("Réponse Agent :", output_2["messages"][-1].content)
