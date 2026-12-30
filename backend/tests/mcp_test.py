"""Vérifie l'aller-retour MCP réel (client -> serveur FastMCP -> client)."""

from backend.app.tools import mcp_client


def main() -> None:
    print("MCP_DISABLED:", mcp_client.MCP_DISABLED)
    print("Serveur:", mcp_client._SERVER_PATH, "existe:", mcp_client._SERVER_PATH.exists())

    flags = mcp_client.check_red_flags("douleur thoracique et perte de connaissance")
    print("check_red_flags (via MCP):", flags)

    care = mcp_client.recommend_interim_care("toux seche et fievre depuis 3 jours")
    print("recommend_interim_care (via MCP):", care)


if __name__ == "__main__":
    main()
