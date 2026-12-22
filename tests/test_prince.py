"""Tests for the Prince PDF driver."""

import base64
import logging
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
from types import SimpleNamespace
from typing import TYPE_CHECKING, cast

import pytest
from pypdf import PdfReader

from mkdocs_to_pdf.drivers.prince import PrinceRenderer, _prince_xmp_data_url

if TYPE_CHECKING:
    import prince_pdf

_LOGGER = "mkdocs_to_pdf.test"
_HAS_PRINCE = find_spec("prince_pdf") is not None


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
        renderer._log_message(_message("err", "boom", location="doc.html"))

    records = [(record.levelno, record.getMessage()) for record in caplog.records]
    assert records == [(logging.ERROR, "doc.html: boom")]


def test_prince_warning_suppressed_without_verbose(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Warnings are suppressed when verbose is off."""
    renderer = _renderer(verbose=False)

    with caplog.at_level(logging.DEBUG, logger=_LOGGER):
        renderer._log_message(_message("wrn", "missing image"))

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
        renderer._log_message(_message(severity, "message"))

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
