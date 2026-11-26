# Guide d'Intégration de l'Agent N8N avec le Serveur MCP via Streamable-HTTP

Ce guide détaille la mise en place de l'agent **N8N** exploitant les outils exposés par notre serveur MCP via le protocole **streamable-http** (JSON-RPC 2.0 over HTTP).

---

## 1. Architecture de l'Intégration N8N ➔ MCP

```mermaid
flowchart LR
    A["👤 Utilisateur (Chat N8N)"] --> B["🤖 AI Agent Node (N8N)"]
    B <--> C["🧠 LLM (GPT-4o-mini)"]
    B <--> D["💾 Buffer Memory"]
    B --> E["🔌 Tool HTTP Request (MCP Client)"]
    E -- "POST /mcp (JSON-RPC 2.0)" --> F["🚀 Serveur Python MCP (Starlette/FastMCP)"]
    F -- "Streamable HTTP Response" --> E
    E --> B
    B --> A
```

---

## 2. Procédure d'importation du Workflow dans N8N

1. Ouvrez votre instance **n8n** (en local sur `http://localhost:5678` ou en ligne).
2. Cliquez sur le bouton **"Add Workflow"** puis sur le menu en haut à droite `...` ➔ **"Import from File"**.
3. Sélectionnez le fichier fourni dans ce projet :
   `part_c_mcp/n8n_mcp_workflow.json`.
4. Le workflow s'affiche avec tous ses nœuds connectés :
   - **Chat Trigger** : Point d'entrée de la conversation.
   - **AI Agent** : Moteur de raisonnement LangChain.
   - **OpenAI Chat Model** : Modèle LLM configuré (`gpt-4o-mini`).
   - **Window Buffer Memory** : Mémoire multi-tours.
   - **MCP Stock Tool** : Outil connecté à l'endpoint `http://host.docker.internal:8000/mcp`.
   - **MCP Shipping Tool** : Outil de calcul de frais de livraison.

---

## 3. Configuration des Accès Réseau (Docker N8N ➔ Host Local)

Si votre serveur MCP tourne sur votre machine hôte (`localhost:8000`) et que n8n s'exécute dans un conteneur Docker :
- Remplacez `localhost:8000` par `http://host.docker.internal:8000/mcp`.
- Si n8n tourne directement en local sans Docker (`npx n8n`), utilisez directement `http://localhost:8000/mcp`.

---

## 4. Protocole JSON-RPC utilisé par l'Outil N8N

Chaque outil envoie une requête POST standardisée MCP vers l'endpoint `/mcp` :

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "get_product_stock_and_price",
    "arguments": {
      "product_sku": "PX-200"
    }
  }
}
```

La réponse est désérialisée automatiquement par l'agent N8N pour formuler sa réponse à l'utilisateur dans l'interface de discussion.
