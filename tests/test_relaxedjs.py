"""End-to-end tests for the ReLaXed PDF engine."""

import textwrap
from pathlib import Path
from types import SimpleNamespace

import pytest
from mkdocs.commands.build import build
from mkdocs.config import load_config

_FAKE_RELAXEDJS = (
    "#!/bin/sh\n"
    'cp "$1" "$(dirname "$0")/rendered.html"\n'
    'echo \'%PDF-1.4\' > "$2"\n'
)


@pytest.fixture(scope="module")
def built_relaxedjs(tmp_path_factory: pytest.TempPathFactory) -> SimpleNamespace:
    """Build a site with `pdf_engine: relaxedjs` and a fake executable."""
    root = tmp_path_factory.mktemp("relaxedjs")
    project = root / "project"
    docs = project / "docs"
    docs.mkdir(parents=True)
    (docs / "index.md").write_text(
        "# ReLaXed Fixture\n\nRendered by ReLaXed.\n",
        encoding="utf-8",
    )
    relaxedjs = root / "relaxedjs"
    relaxedjs.write_text(_FAKE_RELAXEDJS, encoding="utf-8")
    relaxedjs.chmod(0o755)

    config_path = project / "mkdocs.yml"
    config_path.write_text(
        textwrap.dedent(
            f"""
            site_name: ReLaXed Site

            theme:
              name: mkdocs

            plugins:
              - to-pdf:
                  pdf_engine: relaxedjs
                  relaxedjs_path: {relaxedjs}
                  render_js: true
                  headless_chrome_path: {root / "missing-chrome"}
                  html_path: single.html
                  output_path: pdf/document.pdf
            """,
        ).strip(),
        encoding="utf-8",
    )

    site_dir = root / "site"
    config = load_config(
        config_file=str(config_path),
        docs_dir=str(docs),
        site_dir=str(site_dir),
    )
    build(config)

    return SimpleNamespace(
        pdf_path=site_dir / "pdf" / "document.pdf",
        rendered_html_path=root / "rendered.html",
    )


def test_relaxedjs_requires_path(tmp_path: Path) -> None:
    """Selecting ReLaXed without an executable is a configuration error."""
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "index.md").write_text("# Home\n", encoding="utf-8")
    config_path = tmp_path / "mkdocs.yml"
    config_path.write_text(
        """
site_name: Engine Test

theme:
  name: mkdocs

plugins:
  - to-pdf:
      pdf_engine: relaxedjs
""".strip(),
        encoding="utf-8",
    )
    config = load_config(
        config_file=str(config_path),
        docs_dir=str(docs),
        site_dir=str(tmp_path / "site"),
    )

    with pytest.raises(RuntimeError, match="relaxedjs_path"):
        build(config)


def test_relaxedjs_build_succeeds(built_relaxedjs: SimpleNamespace) -> None:
    """ReLaXed writes the PDF without requiring headless Chrome."""
    assert built_relaxedjs.pdf_path.is_file()
    assert built_relaxedjs.pdf_path.read_bytes().startswith(b"%PDF-")


def test_relaxedjs_receives_combined_html(built_relaxedjs: SimpleNamespace) -> None:
    """The HTML passed to ReLaXed is the combined document."""
    html = built_relaxedjs.rendered_html_path.read_text(encoding="utf-8")
    assert "<html" in html
    assert "ReLaXed Fixture" in html
    assert "Rendered by ReLaXed." in html
