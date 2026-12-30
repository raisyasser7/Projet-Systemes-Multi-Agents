"""Client MCP : appelle les outils exposés par le serveur MCP (mcp_server).

Intégration MCP obligatoire (sections 6 & 9). Au moins un outil métier
(`recommend_interim_care`, `check_red_flags`) est servi via le protocole MCP.

Robustesse : si le serveur MCP est indisponible (ou MCP_DISABLED=1), on bascule
automatiquement sur l'implémentation locale (`care_tools`) afin que le graphe
reste exécutable en toutes circonstances.
"""

import asyncio
import os
import sys
from pathlib import Path
from typing import List

from . import care_tools

# Chemin vers le serveur MCP : <repo>/mcp_server/server.py
_SERVER_PATH = (
    Path(__file__).resolve().parents[3] / "mcp_server" / "server.py"
)

MCP_DISABLED = os.getenv("MCP_DISABLED", "0") == "1"


def _run(coro):
    """Exécute une coroutine, même si une boucle asyncio tourne déjà.

    FastAPI/Streamlit peuvent être dans un contexte async ; on isole alors
    l'appel dans un thread dédié.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
        return ex.submit(lambda: asyncio.run(coro)).result()


async def _call_tool(name: str, arguments: dict):
    """Ouvre une session MCP (stdio), appelle l'outil et renvoie le texte."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(command=sys.executable, args=[str(_SERVER_PATH)])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)
            # Le contenu MCP est une liste de blocs ; on concatène le texte.
            parts = [c.text for c in result.content if getattr(c, "type", None) == "text"]
            return "\n".join(parts)


def recommend_interim_care(symptoms: str) -> str:
    """Appelle l'outil MCP `recommend_interim_care`, avec repli local."""
    if MCP_DISABLED or not _SERVER_PATH.exists():
        return care_tools.recommend_interim_care(symptoms)
    try:
        return _run(_call_tool("recommend_interim_care", {"symptoms": symptoms}))
    except Exception as exc:  # pragma: no cover - dépend de l'environnement
        print(f"[MCP] Repli local (recommend_interim_care) : {exc}", file=sys.stderr)
        return care_tools.recommend_interim_care(symptoms)


def check_red_flags(symptoms: str) -> List[str]:
    """Appelle l'outil MCP `check_red_flags`, avec repli local."""
    if MCP_DISABLED or not _SERVER_PATH.exists():
        return care_tools.check_red_flags(symptoms)
    try:
        raw = _run(_call_tool("check_red_flags", {"symptoms": symptoms}))
        # FastMCP sérialise une liste en JSON ; on tente d'abord ce format.
        import json

        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [str(x) for x in parsed]
        except (ValueError, TypeError):
            pass
        return [line.strip("-• ").strip() for line in raw.splitlines() if line.strip()]
    except Exception as exc:  # pragma: no cover
        print(f"[MCP] Repli local (check_red_flags) : {exc}", file=sys.stderr)
        return care_tools.check_red_flags(symptoms)
