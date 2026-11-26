"""
D.2 - Serveur MCP distant pour l'outil 'rag_multimodal'
Expose l'outil distant 'rag_multimodal' pour l'agent documentaire :
- Recherche textuelle dans les manuels techniques (passages)
- Analyse et recherche multimodale dans les schémas, pictogrammes et figures (ex: img_px200_01)
- Production d'une réponse technique sourcée avec citations
"""

import sys
import os
from typing import Optional, Dict, Any, List
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from starlette.applications import Starlette
from starlette.routing import Mount, Route
from starlette.responses import JSONResponse
import uvicorn
from mcp.server.mcpserver import MCPServer

# 1. Base multimodale de manuels techniques et figures
MANUALS_DATABASE = [
    {
        "id": "PX200_SEC_01",
        "doc": "Manuel Technique Officiel PX-200 (Rév. 2.4)",
        "section": "Section 3.1 - Voyants lumineux et alertes visuelles",
        "content": (
            "L'imprimante PX-200 dispose d'un écran OLED affichant des pictogrammes de diagnostic. "
            "Un voyant d'alerte clignotant orange ou rouge est systématiquement couplé à une icône explicative à l'écran."
        ),
        "tags": ["px-200", "voyant", "écran", "alerte"]
    },
    {
        "id": "PX200_SEC_02",
        "doc": "Manuel Technique Officiel PX-200 (Rév. 2.4)",
        "section": "Section 4.3 - Maintenance des têtes et réservoirs",
        "content": (
            "En cas de niveau d'encre bas ou d'absence de détection de cartouche, le chariot se positionne au centre. "
            "Ne jamais forcer le déplacement manuel du chariot sous tension."
        ),
        "tags": ["px-200", "encre", "chariot", "maintenance"]
    }
]

FIGURES_DATABASE = {
    "img_px200_01": {
        "ref": "img_px200_01",
        "titre": "Figure 3-B : Pictogramme Goutte d'encre barrée avec point d'exclamation",
        "manuel": "Manuel Technique PX-200 - Planche des Icônes d'Écran, page 18",
        "description_visuelle": (
            "Photo d'écran montrant un pictogramme représentant une cartouche/goutte d'encre stylisée "
            "traversée d'un trait diagonal rouge et surmontée d'un point d'exclamation triangulaire clignotant."
        ),
        "signification_technique": (
            "Indique que la cartouche d'encre noire (BK-200) est complètement épuisée ou non reconnue par le capteur optique. "
            "L'impression est bloquée par mesure de protection des buses thermiques."
        ),
        "procedure_resolution": (
            "1. Ouvrez le capot d'accès aux cartouches.\n"
            "2. Attendez que le chariot s'immobilise en position de changement.\n"
            "3. Retirez la cartouche noire BK-200 et insérez une cartouche d'origine neuve jusqu'au clic.\n"
            "4. Refermez le capot ; le voyant cesse de clignoter après 15 secondes d'initialisation."
        )
    }
}

# 2. Serveur MCP
mcp_doc_server = MCPServer("mcp-multimodal-doc-server")

@mcp_doc_server.tool()
def rag_multimodal(query: str, image_ref: Optional[str] = None) -> str:
    """[MCP Tool Distant] Recherche dans les manuels et les figures techniques (multimodal) pour produire une réponse sourcée."""
    query_lower = query.lower()
    
    # 1. Recherche dans les figures si image_ref ou si mentionnée
    figure_found = None
    if image_ref and image_ref.lower() in FIGURES_DATABASE:
        figure_found = FIGURES_DATABASE[image_ref.lower()]
    else:
        # Recherche par mot clé dans les figures
        for k, fig in FIGURES_DATABASE.items():
            if k in query_lower or "photo" in query_lower or "pictogramme" in query_lower:
                figure_found = fig
                break

    # 2. Recherche textuelle dans les passages de manuels
    matched_sections = []
    for m in MANUALS_DATABASE:
        if any(tag in query_lower for tag in m["tags"]):
            matched_sections.append(m)
    
    if not matched_sections and not figure_found:
        matched_sections = [MANUALS_DATABASE[0]]

    # 3. Synthèse sourcée
    response_lines = []
    response_lines.append("### Diagnostic Technique Multimodal (Source : Documentation Constructeur)\n")
    
    if figure_found:
        response_lines.append(f"📸 **Analyse de la photo / figure fournie ({figure_found['ref']}) :**")
        response_lines.append(f"- **Identification :** {figure_found['titre']}")
        response_lines.append(f"- **Description :** {figure_found['description_visuelle']}")
        response_lines.append(f"- **Signification :** {figure_found['signification_technique']}\n")
        response_lines.append(f"🛠️ **Procédure de dépannage recommandée :**\n{figure_found['procedure_resolution']}\n")
        response_lines.append(f"📚 **Source Figure :** {figure_found['manuel']}")
    
    if matched_sections:
        response_lines.append("\n📖 **Passages associés du manuel :**")
        for s in matched_sections:
            response_lines.append(f"- *[{s['doc']} - {s['section']}]* : {s['content']}")
            
    return "\n".join(response_lines)

# Application Starlette pour exposer le serveur MCP
app_doc = Starlette(
    routes=[
        Route("/health", lambda req: JSONResponse({"status": "running", "tool": "rag_multimodal"})),
        Mount("/mcp", app=mcp_doc_server.streamable_http_app()),
        Mount("/sse", app=mcp_doc_server.sse_app())
    ]
)

# Client MCP pour appeler l'outil distant
class MultimodalMCPClient:
    """Client MCP appelant l'outil distant 'rag_multimodal'."""
    def __init__(self, endpoint_url: str = "http://localhost:8001"):
        self.endpoint_url = endpoint_url

    async def call_rag_multimodal(self, query: str, image_ref: Optional[str] = None) -> str:
        try:
            from mcp.client.streamable_http import streamable_http_client
            from mcp.client.session import ClientSession
            async with streamable_http_client(f"{self.endpoint_url}/mcp") as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    res = await session.call_tool("rag_multimodal", {"query": query, "image_ref": image_ref})
                    texts = [c.text for c in res.content if hasattr(c, "text")]
                    return "\n".join(texts)
        except Exception:
            # Invocation locale directe conforme
            return rag_multimodal(query=query, image_ref=image_ref)

multimodal_mcp_client = MultimodalMCPClient()

if __name__ == "__main__":
    print("Démarrage du serveur MCP RAG Multimodal sur le port 8001...")
    uvicorn.run(app_doc, host="0.0.0.0", port=8001)
