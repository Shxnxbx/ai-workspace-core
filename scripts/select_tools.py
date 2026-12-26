"""Read-only, deterministic tool planning from explicit request and inventory."""
import argparse
import json
from pathlib import Path

READ = {
    "provided": ("direct",),
    "compute": ("deterministic_code",),
    "local_repo": ("local_git", "local_files"),
    "remote_repo": ("remote_git", "authenticated_git_cli"),
    "technical_docs": ("official_docs", "versioned_docs", "web_search"),
    "public_web": ("web_search", "web_extract"),
    "public_extract": ("web_extract", "web_search"),
    "interactive": ("service_connector", "authorized_browser"),
    "market": ("financial_data", "primary_source", "web_search"),
    "onchain": ("onchain_data", "primary_source", "web_search"),
    "marketing": ("market_intelligence", "web_search"),
    "account": ("service_connector", "authorized_browser"),
    "design": ("design_connector", "native_artifact"),
    "artifact": ("native_artifact", "service_connector"),
}
WRITE = {
    "local_repo": ("local_git", "local_files"),
    "remote_repo": ("remote_git", "authenticated_git_cli"),
    "account": ("service_connector",),
    "design": ("design_connector", "native_artifact"),
    "artifact": ("native_artifact", "service_connector"),
}
COSTS = {"none", "approved", "unapproved", "unknown"}

def validate_inventory(inventory):
    if not isinstance(inventory, list):
        raise ValueError("Inventory must be a list")
    ids = set()
    for tool in inventory:
        if not isinstance(tool, dict):
            raise ValueError("Invalid tool")
        name, provider = tool.get("id"), tool.get("provider")
        if (not isinstance(name, str) or not name or name.strip() != name or name.casefold() in ids
                or not isinstance(provider, str) or not provider or provider.strip() != provider):
            raise ValueError("Duplicate or invalid id/provider")
        ids.add(name.casefold())
        for key in ("capabilities", "modes"):
            vals = tool.get(key)
            if not isinstance(vals, list) or not vals or any(not isinstance(x, str) or not x for x in vals):
                raise ValueError(f"Invalid {key}")
        if not set(tool["modes"]) <= {"read", "write"}:
            raise ValueError("Invalid modes")
        if type(tool.get("available")) is not bool or tool.get("incremental_cost") not in COSTS:
            raise ValueError("Invalid availability or cost")

def plan(request, inventory):
    if not isinstance(request, dict):
        raise ValueError("Request must be an object")
    validate_inventory(inventory)
    source, op = request.get("source"), request.get("operation")
    if source not in READ or op not in {"read", "write"}:
        raise ValueError("Unknown source or operation")
    for flag in ("high_stakes", "authorized"):
        if flag in request and type(request[flag]) is not bool:
            raise ValueError(f"Invalid {flag}")
    verify = request.get("high_stakes", False) or source in {"market", "onchain"}
    if op == "write" and (source not in WRITE or not request.get("authorized", False)):
        return {"status": "blocked", "reason": "Unsupported write or missing explicit authorization", "execute": False}
    priorities = (READ if op == "read" else WRITE)[source]
    tools = inventory[:]
    if op == "read" and source == "provided":
        tools = [{"id": "direct", "provider": "direct", "capabilities": ["direct"], "modes": ["read"],
                  "available": True, "incremental_cost": "none"}] + [
                      t for t in tools if t["id"].casefold() != "direct"]
    def rank(tool, caps, mode):
        return min((caps.index(cap) for cap in tool["capabilities"] if cap in caps), default=len(caps)), len(tool["modes"]), tool["id"]
    def eligible(caps, mode, exclude_provider=None):
        matching = [t for t in tools if t["available"] and mode in t["modes"] and
                    any(c in caps for c in t["capabilities"]) and
                    (exclude_provider is None or t["provider"].casefold() != exclude_provider.casefold())]
        allowed = [t for t in matching if t["incremental_cost"] in {"none", "approved"}]
        return sorted(allowed, key=lambda t: rank(t, caps, mode)), matching
    usable, matching = eligible(priorities, op)
    if not usable:
        return {"status": "approval_required" if matching else "unavailable",
                "reason": "No eligible tool with known authorized cost and access",
                "execute": False}
    primary = usable[0]
    verification = None
    status = "planned"
    if verify:
        if source in {"account", "interactive", "remote_repo", "local_repo"}:
            verification_caps = ("service_connector", "authorized_browser") if source in {"account", "interactive"} else READ[source]
        else:
            verification_caps = ("primary_source", "official_docs", "web_search")
        candidates, _ = eligible(verification_caps, "read", primary["provider"])
        verification = candidates[0]["id"] if candidates else None
        status = "verification_required" if not verification else "planned_with_verification"
    return {"status": status, "primary": primary["id"],
            "alternatives": [t["id"] for t in usable[1:3]], "verification": verification,
            "verification_required": verify, "execute": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("inventory", type=Path)
    args = parser.parse_args()
    try:
        result = plan(json.loads(args.request.read_text(encoding="utf-8-sig")),
                      json.loads(args.inventory.read_text(encoding="utf-8-sig")))
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
