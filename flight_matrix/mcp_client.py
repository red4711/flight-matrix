#!/usr/bin/env python3
"""Ignav MCP client (Streamable HTTP, stateless). Same account/billing as REST.

Usage:
  python -m flight_matrix.mcp_client list-tools
  python -m flight_matrix.mcp_client call search_airports '{"query":"Cancun"}'

Auth: IGNAV_API_KEY env (X-Api-Key header). In Muse, the custom.ignav
connector helper at ~/workspace/custom-connectors/custom.ignav/bin/ignav_mcp.py
does the same via credential surrogate.
"""
import json, os, sys, urllib.request

def rpc(payload):
    headers = {"Content-Type": "application/json",
               "Accept": "application/json, text/event-stream"}
    key = os.environ.get("IGNAV_API_KEY")
    if key:
        headers["X-Api-Key"] = key
    req = urllib.request.Request("https://ignav.com/mcp",
        data=json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read())

if __name__ == "__main__":
    if sys.argv[1] == "list-tools":
        print(json.dumps(rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"], indent=1))
    else:
        print(json.dumps(rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                              "params": {"name": sys.argv[2],
                                         "arguments": json.loads(sys.argv[3])}})))
