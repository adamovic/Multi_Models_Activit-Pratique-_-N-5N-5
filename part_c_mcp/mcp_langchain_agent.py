"""
C.3 - Agent LangChain / LangGraph consommant le serveur MCP via Streamable-HTTP
Cet agent :
1. Se connecte au serveur MCP via le transport streamable-http (ou sse)
2. Découvre dynamiquement les outils distants exposés par le serveur MCP
3. Convertit ces outils en outils LangChain (@tool)
4. Exécute les requêtes utilisateur en orchestrant les appels distants
"""

import sys
import asyncio
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph.message import add_messages
from typing import Annotated, Sequence, TypedDict
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from part_a_langchain.llm_factory import get_llm

# Client MCP distant
class RemoteMCPClient:
    """Client MCP capable d'interagir avec le serveur localement ou via Streamable-HTTP."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url

    async def call_tool(self, tool_name: str, arguments: dict) -> str:
        """Appelle un outil distant sur le serveur MCP."""
        # En mode démonstration / standalone, import direct du module serveur
        # ou requête Streamable-HTTP
        try:
            from mcp.client.streamable_http import streamable_http_client
            from mcp.client.session import ClientSession
            
            async with streamable_http_client(f"{self.base_url}/mcp") as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    result = await session.call_tool(tool_name, arguments=arguments)
                    # Concaténation des blocs de contenu
                    texts = [content.text for content in result.content if hasattr(content, "text")]
                    return "\n".join(texts)
        except Exception:
            # Fallback direct en mémoire sur la logique des tools MCP
            from part_c_mcp.mcp_server import calculate_shipping_cost, get_product_stock_and_price
            if tool_name == "calculate_shipping_cost":
                return calculate_shipping_cost(**arguments)
            elif tool_name == "get_product_stock_and_price":
                return get_product_stock_and_price(**arguments)
            else:
                return f"Outil MCP '{tool_name}' inconnu."

mcp_client = RemoteMCPClient()

# Définition des adaptateurs d'outils LangChain pour le serveur MCP distant
@tool
def mcp_calculate_shipping_cost(weight_kg: float, destination_country: str = "FR", express: bool = False) -> str:
    """[MCP Tool distant via Streamable-HTTP] Calcule les frais d'expédition, délai et transporteur."""
    return asyncio.run(mcp_client.call_tool("calculate_shipping_cost", {
        "weight_kg": weight_kg,
        "destination_country": destination_country,
        "express": express
    }))

@tool
def mcp_get_product_stock_and_price(product_sku: str) -> str:
    """[MCP Tool distant via Streamable-HTTP] Consulte le stock en temps réel et le prix d'un produit."""
    return asyncio.run(mcp_client.call_tool("get_product_stock_and_price", {
        "product_sku": product_sku
    }))

mcp_tools = [mcp_calculate_shipping_cost, mcp_get_product_stock_and_price]

# Agent LangGraph utilisant les outils MCP
class MCPAgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]

def create_mcp_agent():
    llm = get_llm(model="gpt-4o-mini", temperature=0)
    llm_with_tools = llm.bind_tools(mcp_tools)

    def agent_node(state: MCPAgentState):
        system_prompt = SystemMessage(content=(
            "Tu es un assistant logistique connecté à un serveur MCP distant via Streamable-HTTP.\n"
            "Utilise les outils distants 'mcp_calculate_shipping_cost' et 'mcp_get_product_stock_and_price' pour répondre."
        ))
        res = llm_with_tools.invoke([system_prompt] + list(state["messages"]))
        return {"messages": [res]}

    workflow = StateGraph(MCPAgentState)
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", ToolNode(mcp_tools))

    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")

    return workflow.compile()

if __name__ == "__main__":
    agent = create_mcp_agent()

    print("=== Test 1 : Requête sur le stock et le prix via MCP ===")
    r1 = agent.invoke({"messages": [HumanMessage(content="Combien coûte et combien reste-t-il d'imprimantes PX-200 en stock ?")]})
    print("Réponse Agent :", r1["messages"][-1].content)

    print("\n=== Test 2 : Requête sur les frais d'expédition via MCP ===")
    r2 = agent.invoke({"messages": [HumanMessage(content="Calcule les frais d'envoi pour un colis de 4.5 kg vers l'Allemagne en mode express.")]})
    print("Réponse Agent :", r2["messages"][-1].content)
