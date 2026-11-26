"""
Interface Web Streamlit pour le Chatbot Agentic RAG avec LangGraph
Lancement : uv run streamlit run part_b_langgraph/streamlit_app.py
"""

import streamlit as st
import time
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from part_b_langgraph.agentic_rag_graph import build_agentic_rag_graph

# Configuration de la page
st.set_page_config(
    page_title="Chatbot Agentic RAG - LangGraph",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 Chatbot Agentic RAG (LangGraph & Self-Correction)")
st.markdown("""
Ce chatbot implémente un cycle **Corrective / Self-RAG** complet :
1. **Recherche sémantique** dans les manuels techniques internes (`retrieve`).
2. **Évaluation de pertinence** des passages (`grade_documents`).
3. **Reformulation & Fallback Web** si information absente (`rewrite_query` ➔ `web_search`).
4. **Génération sourcée et anti-hallucination** (`generate`).
""")

# Initialisation du graphe dans la session
if "graph" not in st.session_state:
    st.session_state.graph = build_agentic_rag_graph()

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Bonjour ! Je suis votre assistant SAV expert. Posez-moi une question technique sur vos appareils (ex: imprimante PX-200, téléviseur SmartView 4K...)."}
    ]

# Barre latérale (Sidebar)
with st.sidebar:
    st.header("⚙️ Configuration & Outils")
    st.info("💡 **Graphe LangGraph actif** : Self-RAG avec MemorySaver.")
    
    st.subheader("📋 Questions d'exemples rapides :")
    examples = [
        "Mon imprimante PX-200 a son voyant rouge qui clignote vite. Que faire ?",
        "Que signifie le voyant orange clignotant sur l'imprimante PX-200 ?",
        "Mon écran SmartView affiche le code E-102.",
        "Quelle est la capitale du Pérou ? (Test Fallback Web)"
    ]
    
    for ex in examples:
        if st.button(ex, key=f"btn_{ex[:15]}"):
            st.session_state.preset_prompt = ex

    if st.button("🗑️ Réinitialiser la conversation"):
        st.session_state.messages = [
            {"role": "assistant", "content": "Bonjour ! Je suis votre assistant SAV expert. Posez-moi une question technique sur vos appareils."}
        ]
        st.rerun()

# Affichage des messages existants
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "details" in msg:
            with st.expander("🔍 Voir les détails du graphe LangGraph"):
                st.write("**Étapes exécutées :**", " ➔ ".join(msg["details"].get("steps", [])))
                docs = msg["details"].get("documents", [])
                if docs:
                    st.write("**Documents consultés :**")
                    for d in docs:
                        source = d.metadata.get("source", "Web/Inconnu")
                        st.caption(f"📄 **{source}** : {d.page_content}")

# Gestion de la saisie utilisateur
user_prompt = st.chat_input("Décrivez votre problème technique...")
if "preset_prompt" in st.session_state and st.session_state.preset_prompt:
    user_prompt = st.session_state.preset_prompt
    st.session_state.preset_prompt = None

if user_prompt:
    # Ajout du message utilisateur
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    # Exécution du graphe LangGraph
    with st.chat_message("assistant"):
        status_placeholder = st.status("🧠 L'agent LangGraph analyse votre demande...", expanded=True)
        
        with status_placeholder:
            st.write("🔎 **Étape 1 :** Recherche dans la base documentaire (`retrieve`)...")
            time.sleep(0.3)
            st.write("⚖️ **Étape 2 :** Évaluation de la pertinence des documents (`grade_documents`)...")
            time.sleep(0.3)
            
            # Invocation du graphe
            thread_id = f"st_session_{int(time.time())}"
            config = {"configurable": {"thread_id": thread_id}}
            result = st.session_state.graph.invoke(
                {"question": user_prompt, "retry_count": 0},
                config=config
            )
            
            steps = result.get("steps", [])
            if "rewrite_query" in steps:
                st.write("🔄 **Étape 3 :** Documents internes insuffisants. Reformulation de la requête (`rewrite_query`)...")
                time.sleep(0.2)
                st.write("🌐 **Étape 4 :** Recherche web de secours en cours (`web_search`)...")
                time.sleep(0.3)
            st.write("✍️ **Étape finale :** Synthèse et génération de la réponse (`generate`)...")
            status_placeholder.update(label="✅ Réponse générée par l'agent !", state="complete", expanded=False)

        generation = result.get("generation", "Aucune réponse générée.")
        st.markdown(generation)

        with st.expander("🔍 Voir les détails du graphe LangGraph"):
            st.write("**Étapes exécutées :**", " ➔ ".join(steps))
            docs = result.get("documents", [])
            if docs:
                st.write("**Documents consultés :**")
                for d in docs:
                    source = d.metadata.get("source", "Web/Inconnu")
                    st.caption(f"📄 **{source}** : {d.page_content}")

        # Sauvegarde dans la session
        st.session_state.messages.append({
            "role": "assistant",
            "content": generation,
            "details": {
                "steps": steps,
                "documents": result.get("documents", [])
            }
        })
