"""
A.1 - Simple Agent avec LangChain
Démonstration de la création d'un agent simple utilisant le paradigme Tool Calling de LangChain.
"""

import os
from dotenv import load_dotenv
from part_a_langchain.llm_factory import get_llm
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import tool
try:
    from langchain.agents import create_tool_calling_agent, AgentExecutor
except ImportError:
    from langchain_classic.agents import create_tool_calling_agent, AgentExecutor

load_dotenv()

# Définition d'un outil simple
@tool
def get_current_time(timezone: str = "UTC") -> str:
    """Retourne l'heure actuelle dans le fuseau horaire spécifié (ex: UTC, Europe/Paris)."""
    from datetime import datetime
    import zoneinfo
    try:
        tz = zoneinfo.ZoneInfo(timezone)
        return datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    except Exception:
        return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

def create_simple_agent():
    """Initialise et retourne un simple agent LangChain avec tool-calling."""
    llm = get_llm(model="gpt-4o-mini", temperature=0)
    tools = [get_current_time]

    prompt = ChatPromptTemplate.from_messages([
        ("system", "Tu es un assistant IA serviable et concis. Utilise les outils à ta disposition si nécessaire."),
        MessagesPlaceholder(variable_name="chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_tool_calling_agent(llm, tools, prompt)
    executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
    return executor

if __name__ == "__main__":
    agent_executor = create_simple_agent()
    query = "Quelle heure est-il à Paris ?"
    print(f"\n--- Question : {query} ---")
    response = agent_executor.invoke({"input": query})
    print(f"--- Réponse : {response['output']} ---\n")
