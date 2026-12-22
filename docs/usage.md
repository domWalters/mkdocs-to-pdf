# Usage

!!! warning "Theme support"

    `mkdocs-to-pdf` is primarily intended for use with the
    [`mkdocs-material`](https://squidfunk.github.io/mkdocs-material/) theme.
    Other themes can be used, but they are not officially supported and are
    used at your own risk.

## Initial Plugin

Enable the plugin in your `mkdocs.yml`:

```yaml
plugins:
  - to-pdf
```

For more information on plugins within `mkdocs`, see the
[official `mkdocs` documentation][mkdocs-plugins].

[mkdocs-plugins]: http://www.mkdocs.org/user-guide/plugins

When building your repository with `mkdocs build`, you will now see the
following message at the end of your build output:

> Converting 10 articles to PDF took 7.1 s

## Options

### Headers and Footers

#### `author`

The author of the document. Used in the header / footer, and written to the
`Author` field of the PDF metadata.

Defaults to the `site_author`.

``` yaml
plugins:
  - to-pdf:
      author: John Smith
```

#### `copyright`

The copyright statement for the document. Used in the header / footer.

The value is parsed as HTML on the cover page. Any tags are stripped from the
plain-text page footer.

Defaults to the top level `copyright`.

``` yaml
plugins:
  - to-pdf:
      copyright: Copyright © <a href="https://example.com">John Smith</a> 2025
```

### Metadata

The plugin writes the `Author`, `Subject`, `Keywords`, `Creator`,
`CreationDate` and `ModDate` fields of the PDF metadata. `Author` comes from
[`author`](#author); the rest are configured under `metadata`. With WeasyPrint,
the `Producer` is prefixed with `mkdocs-to-pdf <version>, `, with Prince
(`pdf_engine: prince`), Prince writes its own `Producer`.

#### `metadata.description`

The summary of the document, written to the PDF `Subject`.

Defaults to the top level `site_description`. When neither is set, the
`Subject` is left empty.

#### `metadata.keywords`

A comma-separated list of keywords, written to the PDF `Keywords`.

By default no keywords are set.

``` yaml
plugins:
  - to-pdf:
      metadata:
        description: A complete reference for the plugin
        keywords: mkdocs, pdf, documentation
```

### Cover

#### `cover`

Covers generate by default.

Set `cover` to false if you don't want a cover to generate.

``` yaml
plugins:
  - to-pdf:
      cover: false
```

#### `cover_title`

The title on the cover page.

Defaults to the `site_name`.

``` yaml
plugins:
  - to-pdf:
      cover_title: Title for the Cover Page
```

#### `cover_subtitle`

The subtitle on the cover page.

By default there is no subtitle.

``` yaml
plugins:
  - to-pdf:
      cover_subtitle: Subtitle for the Cover Page
```

#### `cover_logo`

The logo to use on the cover page. URL or relative path to `docs`.

By default these is no logo.

``` yaml
plugins:
  - to-pdf:
      cover_logo: https://commons.wikimedia.org/wiki/File:Octicons-mark-github.svg
```

#### `back_cover`

Back covers don't generate by default.

Set to true if you want a back cover to generate.

``` yaml
plugins:
  - to-pdf:
      back_cover: true
```

#### `back_cover_qrcode`

Whether to add a QR code to the back cover. Off by default.

``` yaml
plugins:
  - to-pdf:
      back_cover: true
      back_cover_qrcode: true
```

#### `back_cover_qr_url`

The URL encoded in the back cover QR code. When empty, the `site_url` (or
`repo_url`) is used.

``` yaml
plugins:
  - to-pdf:
      back_cover: true
      back_cover_qrcode: true
      back_cover_qr_url: https://example.com
```

#### `back_cover_barcode`

Whether to add a barcode to the back cover. Off by default.

``` yaml
plugins:
  - to-pdf:
      back_cover: true
      back_cover_barcode: true
      back_cover_barcode_value: "123456789012"
      back_cover_barcode_kind: code128
```

#### `back_cover_barcode_value`

The value encoded in the back cover barcode. No barcode is drawn when empty.

#### `back_cover_barcode_kind`

The barcode type, a `python-barcode` kind (for example `code39`, `code128`,
`ean13`). Defaults to `code128`.

### Customizing the PDF

The recommended way to change how the generated PDF looks — fonts, colours,
heading sizes, underlines, and the page headers and footers — is a custom
`styles.scss` file. It is compiled with [Sass][sass] and appended to the
built-in styles, so you can use variables, nesting and `@import`, and your
rules override the defaults.

By default the plugin loads `styles.scss` from a `templates` directory at the
root of your project, so creating `templates/styles.scss` is enough:

``` scss
// templates/styles.scss

// The defaults use grey headings and red underlines; plain black suits paper.
article h1,
article h2,
article h3 {
  color: #000 !important;
  border-bottom-color: #a9a9a9 !important;
}
```

To keep the file elsewhere, point
[`custom_template_path`](#custom_template_path) at its directory.

`styles.scss` is rendered as a [Jinja2][jinja] template *before* it is
compiled, using the same variables as the cover templates. This lets you define
a value once in the `extra` section of `mkdocs.yml` and reuse it across both
your cover and your styles:

``` yaml
# mkdocs.yml
extra:
  brand_colour: "#0055aa"
```

``` scss
// templates/styles.scss
$brand: {{ brand_colour }};

article h1 {
  color: $brand !important;
  border-bottom-color: $brand !important;
}
```

The available variables are every key under `extra` plus `author`,
`copyright`, `cover_title`, `cover_subtitle`, `cover_logo`, the `back_cover_*`
options, `site_url`, `repo_url` and `now`. Because the file is a Jinja2
template, a literal `{{` must be escaped (for example `{{ '{{' }}`).

[sass]: https://sass-lang.com/
[jinja]: https://jinja.palletsprojects.com/

#### `custom_template_path`

A directory containing the custom `styles.scss` and optional custom cover
templates. Defaults to `templates`.

It may contain any of:

- `styles.scss`: print styles, compiled and appended *after* the built-in
  styles, so your rules win. Use `!important` to override theme rules that
  have higher specificity.
- `cover.html.j2` and/or `back_cover.html.j2`: custom cover templates.

``` yaml
plugins:
  - to-pdf:
      custom_template_path: docs/assets/stylesheets
```

This is the path to the **directory**, not to `styles.scss` itself.

To see the styles you can override, browse the installed package's
`mkdocs_to_pdf/styles/*.scss` and `mkdocs_to_pdf/themes/*.scss`.

!!! note
    A relative `custom_template_path` is resolved against the *working
    directory*, not the directory containing `mkdocs.yml`. Use an absolute
    path, or run `mkdocs` from the directory containing your config (for
    example, `mkdocs build -f path/to/mkdocs.yml` resolves relative paths
    differently than running it from that directory).

#### Common style changes

Change the heading colours and underlines:

``` scss
article {
  h1 {
    border-bottom: 2px solid #0000ff !important;
  }

  h2 {
    border-bottom: 1px solid #000099 !important;
  }
}
```

Make `h4`–`h6` the same size and weight as the body text:

``` scss
article h4,
article h5,
article h6 {
  color: #000 !important;
  font-size: 1em !important;
  font-weight: normal !important;
}
```

Stop inline code shrinking below the body font size:

``` scss
pre,
code,
var,
samp,
kbd,
tt {
  font-size: 1em;
}
```

Recolour the page header and footer with the CSS `@page` rule:

``` scss
@page {
  color: #000;
}
```

### Template filters

Custom cover templates can use these Jinja2 filters:

- `qrcode(value, ...)`: encode `value` as an SVG QR code data URI.
- `barcode(value, kind, ...)`: encode `value` as an SVG barcode data URI,
  where `kind` is a `python-barcode` type (for example `code39`, `code128`,
  `ean13`).

For example, in a custom `back_cover.html.j2`:

``` html
<img src="{{ 'https://example.com' | qrcode }}"/>
<img src="{{ '1234567890' | barcode('code39') }}"/>
```

### Headings and Table of Contents

#### `toc_title`

The title for the Table of Contents.

Defaults to `"Table of Contents"`.

``` yaml
plugins:
  - to-pdf:
      toc_title: "Table of Contents"
```

#### `toc_level`

The depth of headings to show in the Table of Contents. 1 to 6.

Defaults to `2`.

``` yaml
plugins:
  - to-pdf:
      toc_level: 2
```

#### `ordered_chapter_level`

The depth of headings to provide numbers to. Headings deeper than this number
will not receive a section number.

Defaults to `3`.

``` yaml
plugins:
  - to-pdf:
      ordered_chapter_level: 2
```

#### `heading_shift`

Heading shifts are enabled by default. Set to false to disable heading shifting.

When false, all headings will use the same font and size, no matter how deep
they are.

``` yaml
plugins:
  - to-pdf:
      heading_shift: false
```

### Excluding content

#### `exclude_pages`

A list of patterns for pages to omit from the PDF entirely. Each entry is a
regular expression matched from the start of a page's URL, so `bugs/` excludes
every page under `bugs/`.

``` yaml
plugins:
  - to-pdf:
      exclude_pages:
        - "bugs/"
        - "appendix/contribute/"
```

Excluded pages contribute no content, headings, or table of contents entries.

Default is `[]`.

#### `excludes_children`

A list of heading IDs whose descendants are omitted from heading numbering and
the table of contents. The matching heading itself is still numbered and
listed; headings deeper than it are skipped until a heading at the same or a
shallower level is reached.

The ID is the page path followed by `:` and the heading's anchor, for example
`page-one/:section-a` for `## Section A` on `page-one.md`, or
`.:introduction` for a heading on the top-level page.

Default is `[]`.

``` yaml
plugins:
  - to-pdf:
      excludes_children:
        - "release-notes/:upgrading"
        - "release-notes/:changelog"
```

#### `exclude_elements`

A list of CSS selectors for elements to remove from the combined document
before the PDF is rendered. This is useful for web-only widgets, such as
floating feedback buttons or banners, that have no place in the PDF.

``` yaml
plugins:
  - to-pdf:
      exclude_elements:
        - ".feedback-button"
        - "#web-only-banner"
        - "div[data-print='false']"
```

The selectors are matched against the combined document after the pages, the
table of contents and the cover have been assembled, so they can target any
element in the PDF. Every element matching a selector, including its children,
is removed.

Removing an element does not remove its stylesheet. If the goal is only to
avoid web-only styling, a `@media print` rule in
[`styles.scss`](#custom_template_path) is often enough:

``` scss
@media print {
  .feedback-button {
    display: none !important;
  }
}
```

A selector that is not valid CSS fails the build with an error. A selector
that matches nothing is reported as a warning.

Default is `[]`.

### Output

#### `output_path`

The path to write the PDF to. The root of this path is the `site` directory.

Default is `"pdf/document.pdf"`.

``` yaml
plugins:
  - to-pdf:
      output_path: document.pdf
```

#### `html_path`

If set, output HTML to a file, which can be used for Epub conversion.
The root of this path is the `site` directory.

Default is `""`.

``` yaml
plugins:
  - to-pdf:
      html_path: single.html
```

#### `pdf_engine`

The backend used to turn the combined HTML into a PDF. Supported values:

| Value        | Engine                   | Requirements                                                                  |
| ------------ | ------------------------ | ----------------------------------------------------------------------------- |
| `weasyprint` | [WeasyPrint][weasyprint] | Default                                                                       |
| `prince`     | [Prince][prince]         | Requires optional `prince` extra (see [Installation](installation.md#prince)) |
| `relaxedjs`  | [ReLaXed][relaxedjs]     | Requires `relaxedjs_path` to be set                                           |

Using `prince` is subject to Prince's licensing terms, see
[Prince](installation.md#prince).

If no engine is specified:

- If `render_js` and `relaxedjs_path` are both set, `relaxedjs` will be used.
- Otherwise, `weasyprint` will be used.

``` yaml
plugins:
  - to-pdf:
      pdf_engine: prince
```

With `pdf_engine: relaxedjs`, no headless Chrome pre-render is performed,
since ReLaXed handles JavaScript itself.

[weasyprint]: https://weasyprint.org/
[prince]: https://www.princexml.com/
[relaxedjs]: https://github.com/RelaxedJS/ReLaXed

#### `enabled_if_env`

PDFs will only be build if the environment variable referenced here is set to
"1".

``` yaml
plugins:
  - to-pdf:
      enabled_if_env: ENABLE_PDF_EXPORT
```

Then `mkdocs serve` won't build them anymore:

```console
$ mkdocs serve
INFO    -  Browser Connected: http://127.0.0.1:8000/
INFO    -  Running task: builder (delay: None)
INFO    -  Building documentation...
WARNING -  without generate PDF(set environment variable ENABLE_PDF_EXPORT to 1 to enable)
... 2 seconds later ...
INFO    -  Reload 1 waiters: /.../index.md
```

And `mkdocs build` can be called with the appropriate environment variable:

```console
$ ENABLE_PDF_EXPORT=1 mkdocs build
...
INFO    -  Converting 10 articles to PDF took 7.1s
INFO    -  Documentation built in 8.29 seconds
```

### Debug

#### `verbose`

Set to true to see all messages (warnings, info, and debug) from the PDF engine
during build.

Errors are always reported, regardless of this setting. Note that each PDF
engine may use a different level for equivalent diagnostics: e.g. WeasyPrint
reports an error when an image fails to load, whereas Prince reports a warning,
which is silent if not `verbose`. See [`pdf_engine`](#pdf_engine).

``` yaml
plugins:
  - to-pdf:
      verbose: true
```

#### `debug_html`

Set to true to output HTML to `stdout` during build

``` yaml
plugins:
  - to-pdf:
      debug_html: true
```
