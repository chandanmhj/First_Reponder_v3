from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RepositorySmoke(unittest.TestCase):
    def test_document_heads(self):
        from html.parser import HTMLParser

        class Head(HTMLParser):
            def handle_starttag(self, tag, attrs):
                if tag == "meta":
                    attributes = dict(attrs)
                    keys.append(attributes.get("name") or attributes.get("property"))
                elif tag == "title":
                    keys.append(tag)

        for path in ['frontend/index.html']:
            with self.subTest(path=path):
                keys = []
                source = (ROOT / path).read_text(encoding="utf8")
                Head().feed(source.split("</head>")[0])
                required = ['title', 'robots'] if path == 'raw_design.html' else ['title', 'description', 'og:title', 'og:description']
                for key in required:
                    self.assertEqual(keys.count(key), 1, key)

    def test_python_sources_compile(self):
        for relative in (
            'backend/features/__init__.py',
            'backend/features/auth/__init__.py',
            'backend/features/auth/models.py',
            'backend/features/auth/router.py',
            'backend/features/first_responder/__init__.py',
            'backend/features/first_responder/db.py',
            'backend/features/first_responder/groq_requesting.py',
            'backend/features/first_responder/image_processing.py',
            'backend/features/first_responder/knowledge_base.py',
            'backend/features/first_responder/media_map.py',
            'backend/features/first_responder/models.py',
            'backend/features/first_responder/planning.py',
            'backend/features/first_responder/rag.py',
            'backend/features/first_responder/router.py',
            'backend/features/first_responder/signals.py',
            'backend/features/hospital_selector/__init__.py',
            'backend/features/hospital_selector/hospitals_data.py',
            'backend/features/hospital_selector/matcher.py',
            'backend/features/hospital_selector/models.py',
            'backend/features/hospital_selector/router.py',
            'backend/features/hospital_selector/specialty_keywords.py',
            'backend/features/nutriscan/__init__.py',
            'backend/features/nutriscan/advisory.py',
            'backend/features/nutriscan/db.py',
            'backend/features/nutriscan/groq_requesting.py',
            'backend/features/nutriscan/image_processing.py',
            'backend/features/nutriscan/models.py',
            'backend/features/nutriscan/router.py',
            'backend/main.py',
            'backend/shared/__init__.py',
            'backend/shared/config.py',
            'backend/shared/security.py',
            'backend/shared/session.py',
            'backend/shared/users_db.py',
            'backend/tests/test_planning.py',
            'backend/tests/test_routing.py',
        ):
            with self.subTest(path=relative):
                compile((ROOT / relative).read_bytes(), relative, "exec")

    def test_frontend_package_json_scripts(self):
        import json

        manifest = json.loads((ROOT / "frontend/package.json").read_text())
        self.assertTrue(manifest["scripts"]["build"].strip())
        self.assertTrue(manifest.get("dependencies") or manifest.get("devDependencies"))


if __name__ == "__main__":
    unittest.main()
