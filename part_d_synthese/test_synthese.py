"""
D.4 - Script de Validation et Test de Synthèse (SAV Distributeur)
Exécute automatiquement les deux cas d'usage imposés par le cahier des charges :
- Exemple 1 : Assistance documentaire (PX-200 + photo img_px200_01)
- Exemple 2 : Vérification de garantie (PX-200 + n° série PX200-0042)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from part_d_synthese.orchestrator import build_sav_orchestrator

def print_separator(title: str):
    print("\n" + "=" * 70)
    print(f" {title}")
    print("=" * 70)

def run_tests():
    app = build_sav_orchestrator()

    # =========================================================================
    # EXEMPLE 1 — ASSISTANCE DOCUMENTAIRE
    # =========================================================================
    print_separator("EXEMPLE 1 — ASSISTANCE DOCUMENTAIRE")
    
    query_1 = "Mon imprimante PX-200 affiche un voyant clignotant. Que signifie le pictogramme sur la photo jointe ?"
    img_ref_1 = "img_px200_01"
    
    print(f"💬 Requête Client : « {query_1} »")
    print(f"📷 Référence Photo : {img_ref_1}")
    print("🎯 Attendu : Catégorie 'documentation' | Agent 'agent_documentaire'\n")

    input_data_1 = {
        "user_query": query_1,
        "image_ref": img_ref_1,
        "audit_trail": []
    }

    result_1 = app.invoke(input_data_1)

    print("🔎 Journal d'exécution (Audit Trail) :")
    for log in result_1["audit_trail"]:
        print("  •", log)

    print("\n✅ Catégorie assignée :", result_1["category"])
    print("✅ Agent sélectionné :", result_1["selected_agent"])
    print("\n📬 Réponse finale client :\n")
    print(result_1["final_response"])

    assert result_1["category"] == "documentation", f"Échec: attendu documentation, obtenu {result_1['category']}"
    assert result_1["selected_agent"] == "agent_documentaire", f"Échec: attendu agent_documentaire, obtenu {result_1['selected_agent']}"

    # =========================================================================
    # EXEMPLE 2 — VÉRIFICATION DE GARANTIE
    # =========================================================================
    print_separator("EXEMPLE 2 — VÉRIFICATION DE GARANTIE")
    
    query_2 = "Est-ce que mon imprimante est encore sous garantie ? Son numéro de série est PX200-0042."
    
    print(f"💬 Requête Client : « {query_2} »")
    print("🎯 Attendu : Catégorie 'garantie' | Agent 'agent_garantie'\n")

    input_data_2 = {
        "user_query": query_2,
        "image_ref": None,
        "audit_trail": []
    }

    result_2 = app.invoke(input_data_2)

    print("🔎 Journal d'exécution (Audit Trail) :")
    for log in result_2["audit_trail"]:
        print("  •", log)

    print("\n✅ Catégorie assignée :", result_2["category"])
    print("✅ Agent sélectionné :", result_2["selected_agent"])
    print("\n📬 Réponse finale client :\n")
    print(result_2["final_response"])

    assert result_2["category"] == "garantie", f"Échec: attendu garantie, obtenu {result_2['category']}"
    assert result_2["selected_agent"] == "agent_garantie", f"Échec: attendu agent_garantie, obtenu {result_2['selected_agent']}"

    print_separator("RÉSULTAT DE LA SYNTHÈSE : TOUS LES TESTS SONT VALIDES AVEC SUCCÈS")

if __name__ == "__main__":
    run_tests()
