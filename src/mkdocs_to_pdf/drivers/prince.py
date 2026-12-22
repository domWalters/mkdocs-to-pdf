"""Prince PDF rendering driver."""

import base64
import logging
from datetime import UTC, datetime
from importlib.util import find_spec
from logging import Logger
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import prince_pdf


class PrinceRenderer:
    """'Prince' PDF renderer."""

    @classmethod
    def setup(cls, logger: Logger, *, verbose: bool) -> "PrinceRenderer":
        """
        Create a renderer after verifying the optional package is installed.

        Args:
            logger: The logger.
            verbose: Whether to log non-error diagnostics.

        Returns:
            The renderer instance.

        Raises:
            RuntimeError: If `prince-pdf` is not installed.

        """
        if find_spec("prince_pdf") is None:
            msg = (
                "`pdf_engine: prince` requires the optional `prince-pdf` package "
                "(available through the `prince` extra)"
            )
            raise RuntimeError(msg)

        return cls(logger, verbose=verbose)

    def __init__(self, logger: Logger, *, verbose: bool) -> None:
        """
        Store the logger and verbosity.

        Args:
            logger: The logger.
            verbose: Whether to log non-error diagnostics.

        """
        self._logger = logger
        self._verbose = verbose

    def write_pdf(
        self,
        html_string: str,
        output: str,
        *,
        base_url: str,
        created: datetime,
        description: str,
    ) -> None:
        """
        Render the HTML to a PDF via Prince.

        Args:
            html_string: The HTML to render.
            output: The output PDF path.
            base_url: The URL of the site directory, used to resolve assets.
            created: The document creation and modification date.
            description: The document subject, if any.

        """
        # Checked by `setup`.
        import prince_pdf  # ruff: ignore[import-outside-top-level]

        if not base_url.endswith("/"):
            base_url += "/"

        args = [
            f"--baseurl={base_url}",
            f"--pdf-xmp={_prince_xmp_data_url(created)}",
        ]
        if description:
            args.append(f"--pdf-subject={description}")

        prince_pdf.html_to_pdf(
            html_string,
            output,
            args=args,
            on_message=self._log_message,
        )

    def _log_message(self, message: "prince_pdf.Message") -> None:
        """
        Log a Prince diagnostic message.

        Args:
            message: The diagnostic emitted by Prince.

        """
        level = {
            "err": logging.ERROR,
            "wrn": logging.WARNING,
            "inf": logging.INFO,
            "dbg": logging.DEBUG,
        }.get(message.severity, logging.INFO)

        if level < logging.ERROR and not self._verbose:
            return

        text = message.text
        if message.location:
            text = f"{message.location}: {text}"

        self._logger.log(level, "%s", text)


def _prince_xmp_data_url(created: datetime) -> str:
    """
    Build the XMP data URL Prince needs to write the PDF dates.

    Prince does not populate `CreationDate` or `ModDate` from HTML metadata.
    Passing this packet to `--pdf-xmp` makes Prince write both the Info
    dictionary dates and the XMP dates.

    Args:
        created: The document creation and modification date.

    Returns:
        The XMP packet as a base64 `data:` URL.

    """
    timestamp = created.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    xmp = (
        '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>\n'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">\n'
        ' <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">\n'
        '  <rdf:Description rdf:about=""\n'
        '    xmlns:xmp="http://ns.adobe.com/xap/1.0/"\n'
        f'    xmp:CreateDate="{timestamp}"\n'
        f'    xmp:ModifyDate="{timestamp}"/>\n'
        " </rdf:RDF>\n"
        "</x:xmpmeta>\n"
        '<?xpacket end="w"?>\n'
    )

    payload = base64.b64encode(xmp.encode("utf-8")).decode("ascii")
    return f"data:application/rdf+xml;base64,{payload}"
