"""
D.1 - Registre de Garantie (Lecture Seule) & Outil Local
Fournit la consultation en lecture seule des statuts de garantie par numéro de série.
"""

from datetime import datetime
from typing import Dict, Any, Optional
from langchain_core.tools import tool

# Base de données en lecture seule des garanties appareils
WARRANTY_REGISTRY: Dict[str, Dict[str, Any]] = {
    "PX200-0042": {
        "numero_serie": "PX200-0042",
        "appareil": "Imprimante Jet d'Encre PX-200",
        "date_achat": "2025-04-10",
        "duree_garantie_mois": 24,
        "date_expiration": "2027-04-10",
        "client": "Société Dupont & Fils",
        "statut_base": "Active",
        "extension_garantie": True
    },
    "PX200-0099": {
        "numero_serie": "PX200-0099",
        "appareil": "Imprimante Jet d'Encre PX-200",
        "date_achat": "2022-01-15",
        "duree_garantie_mois": 24,
        "date_expiration": "2024-01-15",
        "client": "Cabinet Médical Val-d'Or",
        "statut_base": "Expirée",
        "extension_garantie": False
    },
    "ST400-0105": {
        "numero_serie": "ST400-0105",
        "appareil": "Scanner ScanTech 400",
        "date_achat": "2025-08-20",
        "duree_garantie_mois": 24,
        "date_expiration": "2027-08-20",
        "client": "Atelier Design Graphique",
        "statut_base": "Active",
        "extension_garantie": False
    }
}

def query_warranty_registry(serial_number: str) -> Dict[str, Any]:
    """Interroge le registre en lecture seule."""
    sn_clean = serial_number.upper().strip()
    record = WARRANTY_REGISTRY.get(sn_clean)
    
    if not record:
        return {
            "found": False,
            "numero_serie": sn_clean,
            "message": f"Le numéro de série '{sn_clean}' n'est pas répertorié dans le registre officiel des garanties."
        }
    
    # Calcul dynamique de validité par rapport à la date actuelle
    exp_date = datetime.strptime(record["date_expiration"], "%Y-%m-%d")
    is_active = datetime.now() <= exp_date
    
    return {
        "found": True,
        "numero_serie": record["numero_serie"],
        "appareil": record["appareil"],
        "date_achat": record["date_achat"],
        "date_expiration": record["date_expiration"],
        "client": record["client"],
        "sous_garantie": is_active,
        "statut": "SOUS GARANTIE" if is_active else "GARANTIE EXPIRÉE",
        "extension": "Oui" if record["extension_garantie"] else "Non"
    }

@tool
def consulter_garantie(numero_serie: str) -> str:
    """[Outil Local - Lecture Seule] Interroge le registre officiel pour vérifier si un appareil est sous garantie."""
    result = query_warranty_registry(numero_serie)
    if not result["found"]:
        return result["message"]
    
    statut_str = "est toujours SOUS GARANTIE" if result["sous_garantie"] else "n'est PLUS SOUS GARANTIE (expirée)"
    return (
        f"Registre Garantie - Appareil: {result['appareil']} (N° Série: {result['numero_serie']}) | "
        f"Statut: L'appareil {statut_str} (Date d'achat: {result['date_achat']}, Expiration: {result['date_expiration']}) | "
        f"Client enregistré: {result['client']} | Extension: {result['extension']}."
    )

if __name__ == "__main__":
    print("Test local du registre de garantie :")
    print(consulter_garantie.invoke({"numero_serie": "PX200-0042"}))
    print(consulter_garantie.invoke({"numero_serie": "PX200-0099"}))
