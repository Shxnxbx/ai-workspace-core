import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("selector", ROOT / "scripts/select_tools.py")
selector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(selector)

def tool(id, cap, **kwargs):
    return dict(id=id, provider=id, capabilities=[cap], modes=["read"], available=True,
                incremental_cost="none") | kwargs

class SelectionTests(unittest.TestCase):
    def plan(self, source, inventory=(), **kwargs):
        return selector.plan(dict(source=source, operation="read") | kwargs, list(inventory))

    def test_direct_without_tools(self):
        self.assertEqual(self.plan("provided")["primary"], "direct")

    def test_repo_prefers_connector(self):
        result = self.plan("remote_repo", [tool("cli", "authenticated_git_cli"), tool("github", "remote_git")])
        self.assertEqual(result["primary"], "github")
        self.assertFalse(result["execute"])

    def test_no_public_fallback_for_private_repo(self):
        self.assertEqual(self.plan("remote_repo", [tool("web", "web_search")])["status"], "unavailable")

    def test_missing_tool_fallback(self):
        result = self.plan("technical_docs", [tool("vendor", "official_docs", available=False),
                                              tool("context", "versioned_docs")])
        self.assertEqual(result["primary"], "context")

    def test_paid_not_approved(self):
        tools = [tool("extract", "web_extract", incremental_cost="unknown"), tool("web", "web_search")]
        self.assertEqual(self.plan("public_extract", tools)["primary"], "web")
        self.assertEqual(self.plan("public_extract", tools[:1])["status"], "approval_required")

    def test_readonly_preferred(self):
        tools = [tool("a_dual", "remote_git", modes=["read", "write"]), tool("z_read", "remote_git")]
        self.assertEqual(self.plan("remote_repo", tools)["primary"], "z_read")

    def test_write_requires_authorization(self):
        t = [tool("git", "remote_git", modes=["read", "write"])]
        self.assertEqual(self.plan("remote_repo", t, operation="write")["status"], "blocked")
        self.assertEqual(self.plan("remote_repo", t, operation="write", authorized=True)["primary"], "git")

    def test_market_requires_verification(self):
        tools = [tool("data", "financial_data"), tool("filings", "primary_source")]
        result = self.plan("market", tools)
        self.assertEqual(result["verification"], "filings")
        self.assertEqual(result["status"], "planned_with_verification")

    def test_same_provider_not_independent(self):
        tools = [tool("data", "financial_data"), tool("claims", "primary_source", provider="data")]
        self.assertEqual(self.plan("market", tools)["status"], "verification_required")

    def test_high_stakes_direct_requires_verification(self):
        self.assertEqual(self.plan("provided", high_stakes=True)["status"], "verification_required")

    def test_invalid_inventory(self):
        with self.assertRaises(ValueError):
            self.plan("remote_repo", [tool("same", "remote_git"), tool("same", "remote_git")])

if __name__ == "__main__":
    unittest.main()
