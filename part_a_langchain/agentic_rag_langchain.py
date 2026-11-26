"""
A.6 - Chatbot basé sur un RAG Agentique avec LangChain
Architecture :
1. Base documentaire vectorielle (InMemoryVectorStore + OpenAIEmbeddings)
2. Outil Retriever spécialisé
3. Outil de recherche Web de secours (Fallback DuckDuckGo)
4. Agent autonome qui décide quand interroger la base documentaire,
   évalue les passages retournés, affine la requête ou bascule sur le web si nécessaire.
"""

import os
from dotenv import load_dotenv
from part_a_langchain.llm_factory import get_llm, get_embeddings
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_core.documents import Document
from langchain_core.tools import tool
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
try:
    from langchain.agents import create_tool_calling_agent, AgentExecutor
except ImportError:
    from langchain_classic.agents import create_tool_calling_agent, AgentExecutor

load_dotenv()

# 1. Préparation de la base de connaissances documentaire
SAMPLE_MANUALS = [
    Document(
        page_content="Imprimante PX-200 : Le voyant rouge clignotant rapidement (3 clignotements par seconde) signale un bourrage papier dans le bac d'alimentation principal. Ouvrez le capot arrière pour dégager la feuille sans tirer brusquement.",
        metadata={"source": "Manuel_PX-200_Section_4.2.pdf", "topic": "voyant_bourrage"}
    ),
    Document(
        page_content="Imprimante PX-200 : Le voyant orange fixe indique que le niveau d'encre noire est inférieur à 15%. Le voyant bleu clignotant indique que le mode Wi-Fi Direct est en attente d'appairage.",
        metadata={"source": "Manuel_PX-200_Section_2.1.pdf", "topic": "voyants_statut"}
    ),
    Document(
        page_content="Écran connecté VisionTab 10 : La réinitialisation d'usine s'effectue en maintenant enfoncés simultanément les boutons Marche/Arrêt et Volume Bas pendant 12 secondes jusqu'à l'apparition du logo.",
        metadata={"source": "Manuel_VisionTab10_Sec7.pdf", "topic": "reset"}
    ),
]

embeddings = get_embeddings()
vectorstore = InMemoryVectorStore.from_documents(SAMPLE_MANUALS, embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

# 2. Définition de l'outil Retriever pour l'agent
@tool
def search_product_manuals(query: str) -> str:
    """Recherche dans la base de connaissances interne des manuels d'appareils électroniques."""
    docs = retriever.invoke(query)
    if not docs:
        return "Aucun document pertinent trouvé dans la documentation interne."
    
    formatted = []
    for d in docs:
        formatted.append(f"[Source: {d.metadata.get('source', 'Inconnu')}]\n{d.page_content}")
    return "\n\n".join(formatted)

# 3. Outil de recherche externe en cas de lacune
web_search_tool = DuckDuckGoSearchRun(
    name="web_search",
    description="Recherche sur le web des informations générales lorsque la documentation interne est insuffisante."
)

def create_agentic_rag_chatbot():
    llm = get_llm(model="gpt-4o-mini", temperature=0)
    tools = [search_product_manuals, web_search_tool]

    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "Tu es un agent d'assistance technique expert (RAG Agentique).\n"
            "DIRECTIVES :\n"
            "1. Pour toute question sur les appareils, consulte TOUJOURS d'abord 'search_product_manuals'.\n"
            "2. Évalue la pertinence des extraits retournés. S'ils répondent à la question, cite explicitement la source.\n"
            "3. Si la documentation interne ne contient pas l'information ou est insuffisante, utilise 'web_search' en second recours.\n"
            "4. Sois précis, méthodique et rassurant."
        )),
        MessagesPlaceholder(variable_name="chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=True)

if __name__ == "__main__":
    bot = create_agentic_rag_chatbot()

    print("\n--- TEST 1 : Question couverte par la documentation interne ---")
    r1 = bot.invoke({"input": "Que faire si mon imprimante PX-200 a son voyant rouge qui clignote rapidement ?"})
    print("\nRéponse finale:\n", r1["output"])

    print("\n--- TEST 2 : Question hors documentation interne (déclenche web search) ---")
    r2 = bot.invoke({"input": "Qui est le PDG actuel de Sony et où est situé son siège social ?"})
    print("\nRéponse finale:\n", r2["output"])
