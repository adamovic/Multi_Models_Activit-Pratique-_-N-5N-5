"""
A.2 - Agent avec Mémoire (Conversation History)
Ajout d'une gestion de mémoire multi-tours à l'agent avec RunnableWithMessageHistory.
"""

import os
from dotenv import load_dotenv
from part_a_langchain.llm_factory import get_llm
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.tools import tool
try:
    from langchain.agents import create_tool_calling_agent, AgentExecutor
except ImportError:
    from langchain_classic.agents import create_tool_calling_agent, AgentExecutor

load_dotenv()

@tool
def multiply(a: float, b: float) -> float:
    """Multiplie deux nombres."""
    return a * b

# Store en mémoire pour stocker l'historique par session_id
session_store = {}

def get_session_history(session_id: str):
    if session_id not in session_store:
        session_store[session_id] = InMemoryChatMessageHistory()
    return session_store[session_id]

def create_agent_with_memory():
    llm = get_llm(model="gpt-4o-mini", temperature=0)
    tools = [multiply]

    prompt = ChatPromptTemplate.from_messages([
        ("system", "Tu es un assistant poli qui se souvient des détails partagés par l'utilisateur."),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_tool_calling_agent(llm, tools, prompt)
    executor = AgentExecutor(agent=agent, tools=tools, verbose=False)

    agent_with_history = RunnableWithMessageHistory(
        executor,
        get_session_history,
        input_messages_key="input",
        history_messages_key="chat_history",
    )
    return agent_with_history

if __name__ == "__main__":
    agent = create_agent_with_memory()
    config = {"configurable": {"session_id": "user_session_123"}}

    print("--- Tour 1 : Présentation ---")
    r1 = agent.invoke({"input": "Bonjour, je m'appelle Alice et j'ai 3 chats."}, config=config)
    print("Agent :", r1["output"])

    print("\n--- Tour 2 : Calcul avec outil ---")
    r2 = agent.invoke({"input": "Si chaque chat mange 2 boîtes par jour, combien de boîtes au total ?", "chat_history": []}, config=config)
    print("Agent :", r2["output"])

    print("\n--- Tour 3 : Test de la mémoire contextuelle ---")
    r3 = agent.invoke({"input": "Quel est mon prénom et combien d'animaux ai-je ?", "chat_history": []}, config=config)
    print("Agent :", r3["output"])
