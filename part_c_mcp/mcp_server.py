"""
C.1 - Serveur MCP (Model Context Protocol) via Streamable-HTTP & SSE
Expose deux outils :
1. calculate_shipping_cost : Calcul des frais d'expédition selon le poids et la destination
2. get_product_stock_and_price : Consultation du stock et du prix d'un produit électronique

Ce serveur supporte les transports :
- Streamable-HTTP (point d'accès /mcp)
- Server-Sent Events SSE (point d'accès /sse et /messages)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from starlette.applications import Starlette
from starlette.routing import Mount, Route
from starlette.responses import JSONResponse
import uvicorn
from mcp.server.mcpserver import MCPServer

# 1. Initialisation du serveur MCP
mcp_server = MCPServer("sav-logistique-server")

# 2. Définition des 2 outils (Tools)

@mcp_server.tool()
def calculate_shipping_cost(weight_kg: float, destination_country: str = "FR", express: bool = False) -> str:
    """Calcule les frais d'expédition, le délai estimé et le transporteur selon le poids et le pays de destination."""
    base_rate = 5.0
    per_kg_rate = 2.5
    
    country = destination_country.upper().strip()
    multiplier = 1.0 if country in ["FR", "FRANCE"] else 1.6 if country in ["BE", "CH", "DE", "ES", "IT"] else 2.5
    
    cost = (base_rate + (weight_kg * per_kg_rate)) * multiplier
    if express:
        cost += 12.0
        delay = "24h chrono"
        carrier = "DHL Express"
    else:
        delay = "48h à 72h ouvrées"
        carrier = "Colissimo Domicile"
        
    return (
        f"Expédition vers {country} ({weight_kg:.2f} kg) via {carrier} | "
        f"Mode: {'Express' if express else 'Standard'} | "
        f"Délai estimé: {delay} | Coût total TTC: {cost:.2f} EUR"
    )

@mcp_server.tool()
def get_product_stock_and_price(product_sku: str) -> str:
    """Consulte le niveau de stock en temps réel, l'entrepôt et le prix de vente conseillé d'un produit."""
    sku = product_sku.upper().strip()
    inventory = {
        "PX-200": {"name": "Imprimante Jet d'Encre Multifonction PX-200", "stock": 42, "entrepot": "Lyon-Nord", "prix_eur": 189.99, "garantie_ans": 2},
        "ST-400": {"name": "Scanner Haute Résolution ScanTech 400", "stock": 8, "entrepot": "Paris-Sud", "prix_eur": 249.00, "garantie_ans": 2},
        "TAB-10": {"name": "Tablette tactile VisionTab 10", "stock": 19, "entrepot": "Marseille", "prix_eur": 329.50, "garantie_ans": 3},
        "PX200-CART-BK": {"name": "Cartouche d'encre Noir PX-200 XL", "stock": 150, "entrepot": "Lyon-Nord", "prix_eur": 24.90, "garantie_ans": 1}
    }
    
    item = inventory.get(sku)
    if not item:
        return f"Produit avec SKU '{sku}' introuvable dans le catalogue des stocks."
    
    dispo = "En stock" if item["stock"] > 10 else "Stock limité" if item["stock"] > 0 else "Rupture de stock"
    return (
        f"Produit: {item['name']} (SKU: {sku}) | Stock disponible: {item['stock']} unités ({dispo}) | "
        f"Entrepôt: {item['entrepot']} | Prix: {item['prix_eur']} EUR TTC | Garantie: {item['garantie_ans']} an(s)"
    )

# 3. Création de l'application combinée Streamable-HTTP + SSE
async def health(request):
    return JSONResponse({
        "status": "healthy",
        "server": "sav-logistique-server",
        "protocol": "Model Context Protocol (MCP)",
        "transports": {
            "streamable_http": "/mcp",
            "sse": "/sse"
        },
        "tools": ["calculate_shipping_cost", "get_product_stock_and_price"]
    })

streamable_app = mcp_server.streamable_http_app()
sse_app = mcp_server.sse_app()

app = Starlette(
    routes=[
        Route("/health", health, methods=["GET"]),
        Mount("/sse", app=sse_app),
        Mount("/mcp", app=streamable_app),
    ]
)

def run_server(host: str = "0.0.0.0", port: int = 8000):
    print("=" * 60)
    print(f"🚀 Serveur MCP démarré sur http://localhost:{port}")
    print(f"📡 Endpoint Streamable-HTTP : http://localhost:{port}/mcp")
    print(f"📡 Endpoint SSE : http://localhost:{port}/sse")
    print(f"🩺 Endpoint Health : http://localhost:{port}/health")
    print("=" * 60)
    uvicorn.run(app, host=host, port=port, log_level="info")

if __name__ == "__main__":
    run_server()
