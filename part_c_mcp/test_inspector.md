# Guide de Test du Serveur MCP avec l'outil @modelcontextprotocol/inspector

Ce document explique comment tester interactivement le serveur MCP avec l'inspecteur officiel de la spécification MCP (**@modelcontextprotocol/inspector**).

---

## 1. Démarrage du Serveur MCP en arrière-plan

Ouvrez un premier terminal dans le projet et lancez le serveur MCP :

```powershell
uv run python part_c_mcp/mcp_server.py
```

Le serveur sera accessible sur :
- **Health Check** : `http://localhost:8000/health`
- **Streamable-HTTP** : `http://localhost:8000/mcp`
- **Server-Sent Events (SSE)** : `http://localhost:8000/sse`

---

## 2. Lancement de l'inspecteur MCP

Dans un second terminal, exécutez la commande `npx` suivante :

### Option A : Connexion via le transport SSE
```powershell
npx @modelcontextprotocol/inspector http://localhost:8000/sse
```

### Option B : Connexion via Streamable-HTTP
```powershell
npx @modelcontextprotocol/inspector http://localhost:8000/mcp
```

L'inspecteur démarre et ouvre automatiquement une interface web (généralement sur `http://localhost:5173` ou un port similaire).

---

## 3. Ce que vous observez dans l'inspecteur

Dans l'interface web de l'inspecteur MCP :

1. **Onglet "Connected"** : Un voyant vert indique la poignée de main MCP réussie (`client_initialize` / `server_initialize`).
2. **Onglet "Tools"** : Vous retrouvez la liste des outils déclarés par le serveur :
   - `calculate_shipping_cost`
     - Paramètres : `weight_kg` (number), `destination_country` (string), `express` (boolean)
   - `get_product_stock_and_price`
     - Paramètre : `product_sku` (string)
3. **Exécution de test direct** :
   - Cliquez sur `get_product_stock_and_price`
   - Saisissez `product_sku: "PX-200"`
   - Cliquez sur **"Run Tool"**
   - Le résultat JSON/texte renvoyé s'affiche instantanément :
     `"Produit: Imprimante Jet d'Encre Multifonction PX-200 (SKU: PX-200) | Stock disponible: 42 unités (En stock) ..."`
