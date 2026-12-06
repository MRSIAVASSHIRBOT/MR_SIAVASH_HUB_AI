import re
from importlib.resources import files

from fastapi.testclient import TestClient

from mrhub.main import create_app


def test_promptforge_page_and_assets_use_the_existing_strict_csp() -> None:
    client = TestClient(create_app())

    page = client.get("/ui/promptforge.html")
    script = client.get("/ui/promptforge.js")
    stylesheet = client.get("/ui/promptforge.css")

    assert page.status_code == script.status_code == stylesheet.status_code == 200
    policy = page.headers["content-security-policy"]
    assert "default-src 'self'" in policy
    assert "script-src 'self'" in policy
    assert "unsafe-inline" not in policy
    assert 'src="/ui/promptforge.js"' in page.text
    assert 'href="/ui/promptforge.css"' in page.text
    assert "کلید API" in page.text
    assert not re.search(r"\son[a-z]+\s*=", page.text, re.IGNORECASE)


def test_promptforge_never_inserts_user_content_as_html() -> None:
    package = files("mrhub")
    script = package.joinpath("web/promptforge.js").read_text(encoding="utf-8")

    assert ".innerHTML" not in script
    assert ".outerHTML" not in script
    assert "insertAdjacentHTML" not in script
    assert "textContent" in script
    assert "replaceChildren" in script
    assert "normalizeHistory" in script
    assert "MAX_IMPORT_BYTES" in script
    assert "file.size>MAX_IMPORT_BYTES" in script
    assert "eval(" not in script
    assert "new Function(" not in script
    assert "fetch(" not in script
    assert "XMLHttpRequest" not in script
    assert "WebSocket" not in script


def test_promptforge_assets_are_included_in_the_installed_package() -> None:
    package = files("mrhub")
    assert package.joinpath("web/promptforge.html").is_file()
    assert package.joinpath("web/promptforge.css").is_file()
    assert package.joinpath("web/promptforge.js").is_file()
