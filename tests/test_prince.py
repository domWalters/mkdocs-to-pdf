"""Tests for the Prince PDF driver."""

import base64
import logging
import shutil
import sys
from datetime import UTC, datetime, timedelta, timezone
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, cast

import pytest
from mkdocs.commands.build import build
from mkdocs.config import load_config
from pypdf import PdfReader

from mkdocs_to_pdf.drivers.prince import PrinceRenderer, _prince_xmp_data_url

if TYPE_CHECKING:
    import prince_pdf

FIXTURES = Path(__file__).parent / "fixtures"
_LOGGER = "mkdocs_to_pdf.test"
_HAS_PRINCE = find_spec("prince_pdf") is not None

# Emulate `--dump-dom` and record that Chrome was invoked.
_FAKE_CHROME = (
    "#!/bin/sh\n"
    "for last; do :; done\n"
    'touch "$(dirname "$0")/chrome-invoked"\n'
    'cat "$last"\n'
)


def _message(
    severity: str,
    text: str,
    *,
    location: str = "",
) -> "prince_pdf.Message":
    """Build a Prince diagnostic message without importing `prince_pdf`."""
    return cast(
        "prince_pdf.Message",
        SimpleNamespace(severity=severity, location=location, text=text),
    )


def _renderer(*, verbose: bool = False) -> PrinceRenderer:
    """Return a Prince renderer that logs to the test logger."""
    return PrinceRenderer(logging.getLogger(_LOGGER), verbose=verbose)


def test_prince_setup_requires_optional_package(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Selecting Prince without `prince-pdf` names the extra to install."""
    monkeypatch.setattr(
        "mkdocs_to_pdf.drivers.prince.find_spec",
        lambda _name: None,
    )

    with pytest.raises(RuntimeError, match="prince-pdf"):
        PrinceRenderer.setup(logging.getLogger(_LOGGER), verbose=False)


def _stub_prince_pdf(
    monkeypatch: pytest.MonkeyPatch,
) -> list[dict[str, object]]:
    """Replace `prince_pdf.html_to_pdf` with a recorder and return its calls."""
    calls: list[dict[str, object]] = []

    def html_to_pdf(
        html_string: str,
        output: str,
        *,
        args: list[str],
        on_message: object,
    ) -> None:
        calls.append(
            {
                "html_string": html_string,
                "output": output,
                "args": args,
                "on_message": on_message,
            },
        )

    monkeypatch.setitem(
        sys.modules,
        "prince_pdf",
        SimpleNamespace(html_to_pdf=html_to_pdf),
    )
    return calls


def test_prince_write_pdf_normalizes_base_url_and_sets_metadata(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """The base URL gets a trailing slash and metadata flags are passed."""
    calls = _stub_prince_pdf(monkeypatch)
    created = datetime(2026, 2, 25, 12, 30, tzinfo=UTC)
    output = str(tmp_path / "document.pdf")

    _renderer().write_pdf(
        "<html></html>",
        output,
        base_url="file:///site",
        created=created,
        description="A manual",
    )

    assert len(calls) == 1
    call = calls[0]
    assert call["html_string"] == "<html></html>"
    assert call["output"] == output
    args = cast("list[str]", call["args"])
    assert "--baseurl=file:///site/" in args
    assert "--pdf-subject=A manual" in args
    assert any(
        arg.startswith("--pdf-xmp=data:application/rdf+xml;base64,") for arg in args
    )


def test_prince_write_pdf_skips_empty_subject(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """An existing trailing slash is kept and an empty subject is omitted."""
    calls = _stub_prince_pdf(monkeypatch)

    _renderer().write_pdf(
        "<html></html>",
        str(tmp_path / "document.pdf"),
        base_url="file:///site/",
        created=datetime(2026, 2, 25, tzinfo=UTC),
        description="",
    )

    args = cast("list[str]", calls[0]["args"])
    assert "--baseurl=file:///site/" in args
    assert not any(arg.startswith("--pdf-subject=") for arg in args)


def test_prince_xmp_data_url_encodes_utc_dates() -> None:
    """The XMP packet carries both dates as UTC in a base64 data URL."""
    created = datetime(
        2026,
        2,
        25,
        14,
        30,
        tzinfo=timezone(timedelta(hours=2)),
    )

    url = _prince_xmp_data_url(created)

    prefix = "data:application/rdf+xml;base64,"
    assert url.startswith(prefix)
    xmp = base64.b64decode(url.removeprefix(prefix)).decode("utf-8")
    timestamp = "2026-02-25T12:30:00Z"
    assert f'xmp:CreateDate="{timestamp}"' in xmp
    assert f'xmp:ModifyDate="{timestamp}"' in xmp


def test_prince_error_logged_without_verbose(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Errors are logged even when verbose is off, including their location."""
    renderer = _renderer(verbose=False)

    with caplog.at_level(logging.DEBUG, logger=_LOGGER):
        renderer._log_message(  # ruff: ignore[private-member-access]
            _message("err", "boom", location="doc.html"),
        )

    records = [(record.levelno, record.getMessage()) for record in caplog.records]
    assert records == [(logging.ERROR, "doc.html: boom")]


def test_prince_warning_suppressed_without_verbose(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Warnings are suppressed when verbose is off."""
    renderer = _renderer(verbose=False)

    with caplog.at_level(logging.DEBUG, logger=_LOGGER):
        renderer._log_message(  # ruff: ignore[private-member-access]
            _message("wrn", "missing image"),
        )

    assert caplog.records == []


@pytest.mark.parametrize(
    ("severity", "level"),
    [
        pytest.param("err", logging.ERROR, id="error"),
        pytest.param("wrn", logging.WARNING, id="warning"),
        pytest.param("inf", logging.INFO, id="info"),
        pytest.param("dbg", logging.DEBUG, id="debug"),
    ],
)
def test_prince_messages_logged_when_verbose(
    caplog: pytest.LogCaptureFixture,
    severity: str,
    level: int,
) -> None:
    """Verbose mode logs every severity at its matching level."""
    renderer = _renderer(verbose=True)

    with caplog.at_level(logging.DEBUG, logger=_LOGGER):
        renderer._log_message(  # ruff: ignore[private-member-access]
            _message(severity, "message"),
        )

    records = [(record.levelno, record.getMessage()) for record in caplog.records]
    assert records == [(level, "message")]


@pytest.mark.skipif(not _HAS_PRINCE, reason="prince extra is not installed")
def test_prince_build_succeeds(built_prince: SimpleNamespace) -> None:
    """The fixture builds to combined HTML and a Prince PDF."""
    assert built_prince.html_path.is_file()
    assert built_prince.pdf_path.is_file()
    assert built_prince.pdf_path.read_bytes().startswith(b"%PDF-")


@pytest.mark.skipif(not _HAS_PRINCE, reason="prince extra is not installed")
def test_prince_pdf_metadata(built_prince: SimpleNamespace) -> None:
    """Prince writes the configured metadata, dates and its own producer."""
    metadata = PdfReader(str(built_prince.pdf_path)).metadata
    assert metadata is not None
    assert metadata.title == "Prince Site"
    assert metadata.author == "Document Author"
    assert metadata.subject == "Prince description from config"
    assert metadata.keywords == "fixture, metadata, pdf"
    assert metadata.creation_date is not None
    assert metadata.modification_date is not None
    assert (metadata.creator or "").startswith("mkdocs-to-pdf")
    assert (metadata.producer or "").startswith("Prince")


@pytest.mark.skipif(not _HAS_PRINCE, reason="prince extra is not installed")
def test_prince_pdf_contains_rendered_content(built_prince: SimpleNamespace) -> None:
    """The fixture content reaches the PDF text."""
    reader = PdfReader(str(built_prince.pdf_path))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "Prince Fixture" in text
    assert "Prince renders this page." in text
    assert "Second page content." in text


@pytest.mark.skipif(not _HAS_PRINCE, reason="prince extra is not installed")
def test_prince_pdf_embeds_assets(built_prince: SimpleNamespace) -> None:
    """The fixture image is resolved via the base URL and embedded in the PDF."""
    reader = PdfReader(str(built_prince.pdf_path))
    image_count = 0
    for page in reader.pages:
        resources = page.get("/Resources")
        if resources is None:
            continue
        xobjects = resources.get_object().get("/XObject")
        if xobjects is None:
            continue
        image_count += sum(
            1
            for xobject in xobjects.get_object().values()
            if xobject.get_object().get("/Subtype") == "/Image"
        )
    assert image_count > 0


@pytest.mark.skipif(not _HAS_PRINCE, reason="prince extra is not installed")
def test_prince_pdf_outline_and_internal_links(built_prince: SimpleNamespace) -> None:
    """The Prince PDF carries the outline and the cross-page link."""
    reader = PdfReader(str(built_prince.pdf_path))
    outline_titles = [str(getattr(node, "title", node)) for node in reader.outline]
    assert "1. Prince Fixture" in outline_titles
    assert "2. Second Page" in outline_titles

    pages = reader.pages
    index_page = next(
        page
        for page in pages
        if "Prince renders this page." in (page.extract_text() or "")
    )
    target_index = next(
        i
        for i, page in enumerate(pages)
        if "Second page content." in (page.extract_text() or "")
    )
    target_ref = pages[target_index].indirect_reference

    links = [
        annotation.get_object()
        for annotation in index_page.get("/Annots") or []
        if annotation.get_object().get("/Subtype") == "/Link"
    ]
    assert links
    assert any(
        link.get("/Dest") is not None and link["/Dest"][0] == target_ref
        for link in links
    )


@pytest.mark.skipif(not _HAS_PRINCE, reason="prince extra is not installed")
def test_prince_render_js_uses_headless_chrome(tmp_path: Path) -> None:
    """`render_js` pre-renders with headless Chrome when Prince is selected."""
    project = tmp_path / "project"
    shutil.copytree(FIXTURES / "prince", project)
    chrome = tmp_path / "chrome"
    chrome.write_text(_FAKE_CHROME, encoding="utf-8")
    chrome.chmod(0o755)
    config_path = project / "mkdocs.yml"
    config_path.write_text(
        config_path.read_text(encoding="utf-8").replace(
            "      pdf_engine: prince\n",
            "      pdf_engine: prince\n"
            "      render_js: true\n"
            f"      headless_chrome_path: {chrome}\n",
        ),
        encoding="utf-8",
    )
    site_dir = tmp_path / "site"
    config = load_config(
        config_file=str(config_path),
        docs_dir=str(project / "docs"),
        site_dir=str(site_dir),
    )

    build(config)

    assert (tmp_path / "chrome-invoked").is_file()
