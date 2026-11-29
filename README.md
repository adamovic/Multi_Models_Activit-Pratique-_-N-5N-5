# Projet Multi-Agents & Agentic AI : LangChain, LangGraph & MCP

[Télécharger le compte rendu d’exécution de l’activité 5 (PDF)](./Compte-rendu-execution-activite-5.pdf)

Ce dépôt regroupe l'implémentation complète des 4 parties du projet d'IA Agentique :

1. **Partie A — LangChain** : Agent simple, gestion de la mémoire, outils personnalisés et prédéfinis (DuckDuckGo, Tavily, PythonREPLTool), middlewares (dynamic_model, dynamic_prompt, tool_error_handling, GuardRails, Human In The Loop) et chatbot RAG Agentique.
2. **Partie B — LangGraph** : Fondamentaux de LangGraph (StateGraph, nœuds, arêtes conditionnelles, persistance/MemorySaver), Chatbot Agentic RAG (Self-Correction / CRAG), configuration LangGraph Studio et interface web interactive Streamlit.
3. **Partie C — MCP (Model Context Protocol)** : Serveur MCP exposant deux outils via le protocole Streamable-HTTP (`/mcp`) et SSE (`/sse`), guide de test avec `@modelcontextprotocol/inspector`, agent LangChain/LangGraph consommateur MCP, et agent N8N avec workflow JSON importable.
4. **Partie D — Travail de Synthèse** : Orchestrateur SAV LangGraph pour distributeur d'appareils électroniques :
   - Routage vers `agent_documentaire` (outil distant `rag_multimodal` via client MCP) pour le dépannage technique + photos/pictogrammes (`img_px200_01`).
   - Routage vers `agent_garantie` (outil local en lecture seule `consulter_garantie`) pour la vérification des garanties via le numéro de série (`PX200-0042`).

---

## 📂 Structure du Projet

```text
multi-agent-actv-5/
├── part_a_langchain/
│   ├── llm_factory.py            # Gestion unifiée des modèles & fallback intelligent
│   ├── simple_agent.py           # A.1 - Simple agent LangChain
│   ├── agent_memory.py           # A.2 - Agent avec mémoire de conversation multi-tours
│   ├── agent_tools.py            # A.3 & A.4 - Tools personnalisés + DuckDuckGo, Tavily, PythonREPL
│   ├── agent_middlewares.py      # A.5 - Middlewares (Dynamic Model/Prompt, Error Handling, GuardRails, HITL)
│   ├── agentic_rag_langchain.py  # A.6 - Chatbot RAG Agentique avec LangChain
│   └── run_all_part_a.py         # Lanceur de test consolidé pour la partie A
├── part_b_langgraph/
│   ├── langgraph_basics.py       # B.1 - StateGraph, Nodes, ToolsCondition, MemorySaver
│   ├── agentic_rag_graph.py      # B.2 - Graphe Agentic RAG (Retrieve -> Grade -> Rewrite -> Generate)
│   └── streamlit_app.py          # B.4 - Interface Web Streamlit interactive
├── part_c_mcp/
│   ├── mcp_server.py             # C.1 - Serveur MCP (Streamable-HTTP & SSE) exposant 2 outils
│   ├── test_inspector.md         # C.2 - Guide pas à pas d'inspection avec @modelcontextprotocol/inspector
│   ├── mcp_langchain_agent.py    # C.3 - Agent LangChain/LangGraph consommant le serveur MCP
│   ├── n8n_mcp_workflow.json     # C.4 - Fichier workflow JSON pour N8N
│   └── n8n_guide.md              # C.4 - Guide d'intégration N8N
├── part_d_synthese/
│   ├── registry_garantie.py      # Registre de garantie en lecture seule & outil local consulter_garantie
│   ├── mcp_rag_multimodal_server.py # Serveur MCP distant exposant l'outil rag_multimodal
│   ├── orchestrator.py           # Orchestrateur LangGraph, aiguillage et agents spécialisés
│   └── test_synthese.py          # Tests automatiques des Exemples 1 & 2
├── langgraph.ipynb               # Notebook interactif documenté
├── langgraph.json                # Manifeste de configuration pour LangGraph Studio
└── pyproject.toml                # Dépendances gérées via uv
```

---

## 🚀 Installation & Prérequis

Le projet utilise le gestionnaire d'environnement moderne **uv**.

```powershell
# Cloner le projet ou se placer dans le répertoire
cd multi-agent-actv-5

# Synchroniser l'environnement virtuel
uv sync
```

Pour configurer vos clés d'API (optionnel grâce au mode simulation intégré) :
Créez un fichier `.env` à la racine :
```ini
OPENAI_API_KEY=votre_cle_openai
TAVILY_API_KEY=votre_cle_tavily
```

---

## 🧪 Exécution des Différentes Parties

### 1. Partie A — LangChain
Pour exécuter l'ensemble des modules de la Partie A :
```powershell
uv run python -m part_a_langchain.run_all_part_a
```

### 2. Partie B — LangGraph
- **Bases de LangGraph & Checkpointer :**
  ```powershell
  uv run python part_b_langgraph/langgraph_basics.py
  ```
- **Cycle Agentic RAG (Self-RAG) :**
  ```powershell
  uv run python part_b_langgraph/agentic_rag_graph.py
  ```
- **Interface Web Streamlit :**
  ```powershell
  uv run streamlit run part_b_langgraph/streamlit_app.py
  ```
- **LangGraph Studio :**
  ```powershell
  uv run langgraph dev
  ```
  *(Ouvre l'interface visuelle LangGraph Studio en s'appuyant sur `langgraph.json`)*.

### 3. Partie C — MCP (Model Context Protocol)
- **Lancer le serveur MCP :**
  ```powershell
  uv run python part_c_mcp/mcp_server.py
  ```
- **Tester avec l'inspecteur MCP officiel :**
  ```powershell
  npx @modelcontextprotocol/inspector http://localhost:8000/sse
  ```
- **Lancer l'agent LangChain/LangGraph MCP :**
  ```powershell
  uv run python part_c_mcp/mcp_langchain_agent.py
  ```
- **Agent N8N :** Importer `part_c_mcp/n8n_mcp_workflow.json` dans n8n (voir [part_c_mcp/n8n_guide.md](part_c_mcp/n8n_guide.md)).

### 4. Partie D — Travail de Synthèse (SAV Distributeur)
Exécution des deux cas d'usage imposés :
```powershell
uv run python part_d_synthese/test_synthese.py
```

Résultats validés :
- **Exemple 1 (Assistance documentaire) :**
  - Requête : *« Mon imprimante PX-200 affiche un voyant clignotant. Que signifie le pictogramme sur la photo jointe ? »* (Réf. `img_px200_01`).
  - Détection : Catégorie `documentation` ➔ Délégué à `agent_documentaire`.
  - Outil : Appel distant MCP `rag_multimodal` ➔ Diagnostic de la Figure 3-B (cartouche d'encre noire BK-200 épuisée/bloquée) + procédure de dépannage sourcée.
- **Exemple 2 (Vérification de garantie) :**
  - Requête : *« Est-ce que mon imprimante est encore sous garantie ? Son numéro de série est PX200-0042. »*.
  - Détection : Catégorie `garantie` ➔ Délégué à `agent_garantie`.
  - Outil : Appel local `consulter_garantie` ➔ Consultation en lecture seule du registre, confirmation de garantie active jusqu'au 10/04/2027.
- **Clôture :** Dans les deux cas, l'agent spécialisé rend la main à l'orchestrateur qui synthétise la réponse client finale et termine immédiatement l'exécution.
