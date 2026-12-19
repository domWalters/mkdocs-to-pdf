"""Resolve the plugin configuration into runtime options."""

from importlib.util import find_spec
from logging import Logger
from typing import Literal, cast

from mkdocs.config import config_options
from mkdocs.config.base import Config

from .drivers.event_hook import EventHookHandler
from .drivers.headless_chrome import HeadlessChromeDriver
from .drivers.relaxedjs import RelaxedJSRenderer
from .templates.template import Template

PdfEngine = Literal["weasyprint", "prince", "relaxedjs"]
_PDF_ENGINES: tuple[PdfEngine, ...] = ("weasyprint", "prince", "relaxedjs")


class MetadataConfig(Config):  # type: ignore[no-untyped-call]
    """Overrides for the generated PDF metadata."""

    description = config_options.Type(str, default="")
    keywords = config_options.Type(str, default="")


class Options:
    """The resolved plugin options."""

    config_scheme = (
        ("enabled_if_env", config_options.Type(str)),
        ("verbose", config_options.Type(bool, default=False)),
        ("debug_html", config_options.Type(bool, default=False)),
        ("show_anchors", config_options.Type(bool, default=False)),
        ("output_path", config_options.Type(str, default="pdf/document.pdf")),
        ("html_path", config_options.Type(str, default=None)),
        ("theme_handler_path", config_options.Type(str, default=None)),
        ("author", config_options.Type(str, default="")),
        ("copyright", config_options.Type(str, default="")),
        ("metadata", config_options.SubConfig(MetadataConfig)),
        ("cover", config_options.Type(bool, default=True)),
        ("back_cover", config_options.Type(bool, default=False)),
        ("back_cover_qrcode", config_options.Type(bool, default=False)),
        ("back_cover_qr_url", config_options.Type(str, default="")),
        ("back_cover_barcode", config_options.Type(bool, default=False)),
        ("back_cover_barcode_value", config_options.Type(str, default="")),
        ("back_cover_barcode_kind", config_options.Type(str, default="code128")),
        ("cover_title", config_options.Type(str, default="")),
        ("cover_subtitle", config_options.Type(str, default="")),
        ("cover_logo", config_options.Type(str, default=None)),
        ("custom_template_path", config_options.Type(str, default="templates")),
        ("toc_title", config_options.Type(str, default="Table of contents")),
        ("heading_shift", config_options.Type(bool, default=True)),
        ("toc_level", config_options.Type(int, default=2)),
        ("ordered_chapter_level", config_options.Type(int, default=3)),
        ("excludes_children", config_options.Type(list, default=[])),
        ("exclude_pages", config_options.Type(list, default=[])),
        ("exclude_elements", config_options.Type(list, default=[])),
        ("convert_iframe", config_options.Type(list, default=[])),
        ("two_columns_level", config_options.Type(int, default=0)),
        (
            "pdf_engine",
            config_options.Optional(config_options.Choice(_PDF_ENGINES)),
        ),
        ("render_js", config_options.Type(bool, default=False)),
        ("headless_chrome_path", config_options.Type(str, default="chromium-browser")),
        ("relaxedjs_path", config_options.Type(str, default=None)),
    )

    def __init__(
        self,
        local_config: Config,
        config: Config,
        logger: Logger,
    ) -> None:
        """
        Resolve the options from the plugin and MkDocs configs.

        Args:
            local_config: The plugin configuration.
            config: The MkDocs configuration.
            logger: The logger.

        Raises:
            RuntimeError: If the configured PDF engine is missing a required
                executable path or optional package.

        """
        self.strict = bool(config["strict"])

        self.verbose = local_config["verbose"]
        self.debug_html = local_config["debug_html"]
        self.show_anchors = local_config["show_anchors"]

        self.output_path = local_config["output_path"]
        self.html_path = local_config.get("html_path", None)
        self.theme_handler_path = local_config.get("theme_handler_path", None)

        # Author and Copyright
        self._author = str(local_config["author"] or config["site_author"] or "")
        self._copyright = str(local_config["copyright"] or config["copyright"] or "")

        # PDF metadata overrides
        metadata = local_config["metadata"]
        self._description = str(
            metadata["description"] or config["site_description"] or "",
        )
        self._keywords = str(metadata["keywords"] or "")

        # Cover
        self.cover = local_config["cover"]
        self.back_cover = local_config["back_cover"]
        self.back_cover_qrcode = local_config["back_cover_qrcode"]
        self._back_cover_qr_url = str(local_config["back_cover_qr_url"] or "")
        self.back_cover_barcode = local_config["back_cover_barcode"]
        self._back_cover_barcode_value = str(
            local_config["back_cover_barcode_value"] or "",
        )
        self._back_cover_barcode_kind = str(
            local_config["back_cover_barcode_kind"] or "code128",
        )
        self._cover_title = ""
        self._cover_subtitle = ""
        self._cover_logo = ""
        if self.cover or self.back_cover:
            self._cover_title = str(local_config["cover_title"] or config["site_name"])
            self._cover_subtitle = str(local_config["cover_subtitle"])
            self._cover_logo = str(local_config["cover_logo"] or "")

        # path to custom template 'cover.html' and custom scss 'styles.scss'
        self.custom_template_path = local_config["custom_template_path"]

        # TOC and Chapter heading
        self.toc_title = local_config["toc_title"]
        self.heading_shift = local_config["heading_shift"]
        self.toc_level = local_config["toc_level"]
        self.ordered_chapter_level = local_config["ordered_chapter_level"]
        self.excludes_children = local_config["excludes_children"]

        # Page
        self.exclude_pages, self.exclude_elements = (
            local_config["exclude_pages"],
            local_config["exclude_elements"],
        )
        self.convert_iframe = local_config["convert_iframe"]

        self.two_columns_level = local_config["two_columns_level"]

        # PDF backend
        self.pdf_engine: PdfEngine = self._resolve_pdf_engine(
            cast("PdfEngine | None", local_config["pdf_engine"]),
            render_js=local_config["render_js"],
            relaxedjs_path=local_config["relaxedjs_path"],
        )
        if self.pdf_engine == "prince" and find_spec("prince_pdf") is None:
            msg = (
                "`pdf_engine: prince` requires the optional `prince-pdf` package "
                "(available through the `prince` extra)"
            )
            raise RuntimeError(msg)

        self.js_renderer: HeadlessChromeDriver | None = None
        self.relaxed_js: RelaxedJSRenderer | None = None
        self._setup_js_renderer(local_config, logger)

        # Theming
        self.theme_name = config["theme"].name
        self.theme_handler_path = local_config.get("theme_handler_path", None)
        if not self.theme_handler_path:
            # Read from global config only if plugin config is not set
            self.theme_handler_path = config.get("theme_handler_path", None)

        # Template handler(Jinja2 wrapper)
        self._template = Template(self, config)

        self._hook = EventHookHandler(self, config, logger)

        # for system
        self._logger = logger

    @staticmethod
    def _resolve_pdf_engine(
        provided: PdfEngine | None,
        *,
        render_js: bool,
        relaxedjs_path: str | None,
    ) -> PdfEngine:
        """
        Select the PDF engine based on the provided options.

        Args:
            provided: The provided PDF engine, if any.
            render_js: Whether JavaScript pre-rendering is enabled.
            relaxedjs_path: Path to the ReLaXed executable, if set.

        Returns:
            The selected PDF engine.

        """
        if provided is not None:
            return provided
        if render_js and relaxedjs_path:
            return "relaxedjs"
        return "weasyprint"

    def _setup_js_renderer(self, local_config: Config, logger: Logger) -> None:
        """
        Set up the JavaScript renderer based on the selected PDF engine.

        Args:
            local_config: The plugin configuration.
            logger: The logger.

        Raises:
            RuntimeError: If `pdf_engine=relaxedjs` with no `relaxedjs_path`,
                or if a configured executable cannot be found.

        """
        if self.pdf_engine == "relaxedjs":
            relaxedjs_path = local_config["relaxedjs_path"]
            if not relaxedjs_path:
                msg = "`pdf_engine: relaxedjs` requires `relaxedjs_path` to be set"
                raise RuntimeError(msg)
            self.relaxed_js = RelaxedJSRenderer.setup(relaxedjs_path, logger)
        elif local_config["render_js"]:
            headless_chrome_path = local_config["headless_chrome_path"]
            if headless_chrome_path:
                self.js_renderer = HeadlessChromeDriver.setup(
                    headless_chrome_path,
                    logger,
                )

    @property
    def author(self) -> str:
        """The document author."""
        return self._author

    @property
    def copyright(self) -> str:
        """The document copyright statement."""
        return self._copyright

    @property
    def description(self) -> str:
        """The document summary, written to the PDF subject."""
        return self._description

    @property
    def keywords(self) -> str:
        """Comma-separated keywords, written to the PDF metadata."""
        return self._keywords

    @property
    def cover_title(self) -> str:
        """The cover page title."""
        return self._cover_title

    @property
    def cover_subtitle(self) -> str:
        """The cover page subtitle."""
        return self._cover_subtitle

    @property
    def cover_logo(self) -> str:
        """The cover page logo."""
        return self._cover_logo

    @property
    def back_cover_qr_url(self) -> str:
        """The URL encoded in the back-cover QR code, if any."""
        return self._back_cover_qr_url

    @property
    def back_cover_barcode_value(self) -> str:
        """The value encoded in the back-cover barcode, if any."""
        return self._back_cover_barcode_value

    @property
    def back_cover_barcode_kind(self) -> str:
        """The barcode type used for the back-cover barcode."""
        return self._back_cover_barcode_kind

    @property
    def logger(self) -> Logger:
        """The logger."""
        return self._logger

    @property
    def template(self) -> Template:
        """The template handler."""
        return self._template

    @property
    def hook(self) -> EventHookHandler:
        """The event hook handler."""
        return self._hook
