"""
A.3 & A.4 - Tools Personnalisés et Tools Prédéfinis
Intégration de :
- Outils personnalisés (@tool)
- Outils prédéfinis : DuckDuckGo, Tavily, PythonREPLTool
"""

import os
from dotenv import load_dotenv
from part_a_langchain.llm_factory import get_llm
from langchain_core.tools import tool
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_experimental.tools import PythonREPLTool
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
try:
    from langchain.agents import create_tool_calling_agent, AgentExecutor
except ImportError:
    from langchain_classic.agents import create_tool_calling_agent, AgentExecutor

load_dotenv()

# 1. Outils personnalisés (@tool)
@tool
def calculate_vat(price_ht: float, rate_percent: float = 20.0) -> dict:
    """Calcule le montant de la TVA et le prix TTC à partir d'un montant HT."""
    vat_amount = round(price_ht * (rate_percent / 100.0), 2)
    price_ttc = round(price_ht + vat_amount, 2)
    return {
        "price_ht": price_ht,
        "rate_percent": rate_percent,
        "vat_amount": vat_amount,
        "price_ttc": price_ttc
    }

@tool
def get_order_status(order_id: str) -> dict:
    """Consulte le statut d'une commande client par son identifiant (ex: CMD-1001)."""
    database = {
        "CMD-1001": {"status": "Expédiée", "transporteur": "Chronopost", "livraison_estimee": "Demain"},
        "CMD-1002": {"status": "En préparation", "transporteur": "Colissimo", "livraison_estimee": "Dans 3 jours"},
        "CMD-1003": {"status": "Livrée", "date": "Hier"}
    }
    return database.get(order_id, {"status": "Inconnue", "message": f"Commande {order_id} introuvable."})

# 2. Outils prédéfinis
# DuckDuckGo
ddg_tool = DuckDuckGoSearchRun(name="duckduckgo_search", description="Recherche d'informations récentes sur le web via DuckDuckGo.")

# Python REPL
python_repl_tool = PythonREPLTool(name="python_repl", description="Exécute du code Python pour des calculs complexes, de la manipulation de données ou des algorithmes.")

# Tavily (avec gestion gracieuse en cas d'absence de clé)
def get_tavily_tool():
    tavily_key = os.getenv("TAVILY_API_KEY")
    if tavily_key:
        try:
            from langchain_community.tools.tavily_search import TavilySearchResults
            return TavilySearchResults(max_results=3)
        except Exception:
            pass
    # Outil de fallback simulé si pas de clé Tavily
    @tool
    def tavily_search(query: str) -> str:
        """Moteur de recherche Tavily optimisé pour les agents IA (simulation si clé non configurée)."""
        return f"[Tavily Search API Result for '{query}']: Données synthétiques pertinentes trouvées sur le web pour la requête '{query}'."
    return tavily_search

tavily_tool = get_tavily_tool()

def create_rich_tools_agent():
    tools = [calculate_vat, get_order_status, ddg_tool, tavily_tool, python_repl_tool]
    llm = get_llm(model="gpt-4o-mini", temperature=0)

    prompt = ChatPromptTemplate.from_messages([
        ("system", "Tu es un assistant polyvalent capable d'utiliser le web, Python et des outils métiers."),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=True)

if __name__ == "__main__":
    executor = create_rich_tools_agent()

    print("\n=== Test 1: Outil Métier TVA ===")
    res1 = executor.invoke({"input": "Calcule la TVA pour un article de 150 euros HT avec un taux de 20%."})
    print("Réponse:", res1["output"])

    print("\n=== Test 2: Python REPL Tool ===")
    res2 = executor.invoke({"input": "Utilise Python pour calculer la somme des 10 premiers nombres premiers."})
    print("Réponse:", res2["output"])

    print("\n=== Test 3: Recherche Web DuckDuckGo ===")
    res3 = executor.invoke({"input": "Quelle est la dernière version majeure de Python sortie récemment ? Cherche sur DuckDuckGo."})
    print("Réponse:", res3["output"])
