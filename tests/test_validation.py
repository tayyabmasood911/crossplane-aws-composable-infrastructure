import os
import unittest
import yaml


def load_docs(path):
    with open(path, "r", encoding="utf-8") as f:
        return [d for d in yaml.safe_load_all(f) if d]


MANIFESTS = [
    "crossplane.yaml",
    "definition.yaml",
    "composition.yaml",
    "apis/network/definition.yaml",
    "apis/network/composition.yaml",
    "apis/database/definition.yaml",
    "apis/database/composition.yaml",
    "apis/storage/definition.yaml",
    "apis/storage/composition.yaml",
    "examples/claims/network-claim.yaml",
    "examples/claims/database-claim.yaml",
    "examples/claims/storage-claim.yaml",
    "providers/aws-providers.yaml",
    "providers/providerconfig.example.yaml",
]


class TestCrossplaneManifests(unittest.TestCase):
    def test_core_files_exist(self):
        required = [
            "README.md",
            "Makefile",
            ".github/workflows/ci.yml",
            "config/production.env.example",
            ".gitattributes",
            "SECURITY.md",
            "docs/architecture.svg",
        ] + MANIFESTS
        for path in required:
            self.assertTrue(os.path.exists(path), f"{path} must be present")

    def test_architecture_svg_valid(self):
        with open("docs/architecture.svg", "r", encoding="utf-8") as f:
            content = f.read()
        self.assertIn("#ffffff", content, "Architecture SVG must have white background")
        self.assertIn("<svg", content, "Valid SVG root element required")

    def test_all_manifests_valid_yaml_and_schema(self):
        for path in MANIFESTS:
            docs = load_docs(path)
            self.assertGreater(len(docs), 0, f"{path} must not be empty")
            for doc in docs:
                self.assertIn("apiVersion", doc, path)
                self.assertIn("kind", doc, path)
                self.assertIn("metadata", doc, path)
                self.assertIn("name", doc["metadata"], path)

    def test_providers_cover_configuration_dependencies(self):
        cfg = load_docs("crossplane.yaml")[0]
        deps = {d["provider"] for d in cfg["spec"]["dependsOn"]}
        prov_docs = load_docs("providers/aws-providers.yaml")
        installed = {
            d["spec"]["package"].rsplit(":", 1)[0]
            for d in prov_docs
            if d["kind"] == "Provider"
        }
        self.assertTrue(deps.issubset(installed), f"Missing providers: {deps - installed}")

        pc_docs = load_docs("providers/providerconfig.example.yaml")
        kinds = {d["kind"] for d in pc_docs}
        self.assertIn("ProviderConfig", kinds)
        self.assertIn("DeploymentRuntimeConfig", kinds)

    def test_xrds_match_compositions_and_claims(self):
        xrd_kinds = {}
        claim_kinds = set()
        for path in [
            "apis/network/definition.yaml",
            "apis/database/definition.yaml",
            "apis/storage/definition.yaml",
        ]:
            xrd = load_docs(path)[0]
            self.assertEqual(xrd["kind"], "CompositeResourceDefinition")
            xrd_kinds[xrd["spec"]["names"]["kind"]] = xrd["spec"]["group"]
            claim_kinds.add(xrd["spec"]["claimNames"]["kind"])

        for path in [
            "apis/network/composition.yaml",
            "apis/database/composition.yaml",
            "apis/storage/composition.yaml",
        ]:
            comp = load_docs(path)[0]
            self.assertEqual(comp["kind"], "Composition")
            ref_kind = comp["spec"]["compositeTypeRef"]["kind"]
            self.assertIn(ref_kind, xrd_kinds)

        for path in [
            "examples/claims/network-claim.yaml",
            "examples/claims/database-claim.yaml",
            "examples/claims/storage-claim.yaml",
        ]:
            claim = load_docs(path)[0]
            self.assertIn(claim["kind"], claim_kinds)


if __name__ == "__main__":
    unittest.main()
