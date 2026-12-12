"""Revisa que la documentación del skill siga sana: nombre, links internos y reglas de idioma."""
from pathlib import Path
import re
import unittest

SKILL = Path(__file__).resolve().parents[2]
REPO = SKILL.parent
DOCS = sorted(SKILL.rglob("*.md")) + sorted(REPO.glob("*.md"))
LINK = re.compile(r"\]\(([^)\s]+)\)")
# Voseo rioplatense: el público es chileno y se le habla de tú.
VOSEO = re.compile(r"\b(probá|tenés|podés|querés|sabés|mirá|hacé|decí)\b", re.IGNORECASE)


def frontmatter(text):
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        raise AssertionError("SKILL.md no tiene frontmatter YAML.")
    fields = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith(" "):
            fields[key.strip()] = value.strip().strip('"')
    return fields


class DocsTests(unittest.TestCase):
    def test_skill_name_matches_folder_and_description_fits(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        fields = frontmatter(text)
        self.assertEqual(fields.get("name"), SKILL.name)
        self.assertRegex(fields["name"], r"^[a-z0-9-]{1,64}$")
        description = fields.get("description", "")
        self.assertTrue(0 < len(description) <= 1024, len(description))
        self.assertNotRegex(description, r"[<>]")
        self.assertLess(len(text.splitlines()), 500)

    def test_relative_links_resolve(self):
        broken = []
        for doc in DOCS:
            for target in LINK.findall(doc.read_text(encoding="utf-8")):
                if re.match(r"^(https?:|mailto:|#)", target):
                    continue
                path = target.split("#", 1)[0]
                if path and not (doc.parent / path).exists():
                    broken.append(f"{doc.relative_to(REPO)} -> {target}")
        self.assertEqual(broken, [])

    def test_language_rules(self):
        for doc in DOCS:
            text = doc.read_text(encoding="utf-8")
            with self.subTest(doc=doc.name):
                # Se permite citar la palabra entre comillas para enunciar la regla.
                self.assertIsNone(re.search(r"(?<!«)gratis", text, re.IGNORECASE), "Usa «sin costo».")
                self.assertIsNone(VOSEO.search(text), "Usa tuteo chileno.")


if __name__ == "__main__":
    unittest.main()
