"""Tests for resolving the configured PDF engine."""

import pytest

from mkdocs_to_pdf.options import Options, PdfEngine


@pytest.mark.parametrize(
    ("provided", "render_js", "relaxedjs_path", "expected"),
    [
        pytest.param(None, False, None, "weasyprint", id="default"),
        pytest.param(None, True, None, "weasyprint", id="render-js"),
        pytest.param(None, False, "/bin/relaxed", "weasyprint", id="path-only"),
        pytest.param(None, True, "/bin/relaxed", "relaxedjs", id="inferred"),
        pytest.param(
            "weasyprint",
            True,
            "/bin/relaxed",
            "weasyprint",
            id="explicit-weasyprint",
        ),
        pytest.param("prince", True, "/bin/relaxed", "prince", id="explicit-prince"),
        pytest.param("relaxedjs", False, None, "relaxedjs", id="explicit-relaxedjs"),
    ],
)
def test_resolve_pdf_engine(
    provided: PdfEngine | None,
    render_js: bool,  # ruff: ignore[boolean-type-hint-positional-argument]
    relaxedjs_path: str | None,
    expected: PdfEngine,
) -> None:
    """An explicit engine wins; otherwise relaxedjs requires both JS options."""
    assert (
        Options._resolve_pdf_engine(  # ruff: ignore[private-member-access]
            provided,
            render_js=render_js,
            relaxedjs_path=relaxedjs_path,
        )
        == expected
    )
