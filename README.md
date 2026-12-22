# MkDocs to PDF

[![PyPi version](https://img.shields.io/pypi/v/mkdocs-to-pdf.svg)][pypi]
[![PyPi downloads](https://img.shields.io/pypi/dm/mkdocs-to-pdf.svg)][pypi]

---

`mkdocs-to-pdf` is an [`mkdocs`][mkdocs] plugin to generate a PDF from an
`MkDocs` repository. It also works with [`properdocs`][properdocs], a drop-in
`MkDocs` fork.

This repository is a fork of [`mkdocs-with-pdf`][mkdocs-with-pdf], which itself
was inspired by [`mkdocs-pdf-export-plugin`][mkdocs-pdf-export-plugin].

> **Theme support**
>
> `mkdocs-to-pdf` is primarily intended for use with the
> [`mkdocs-material`][mkdocs-material] theme. Other themes can be used, but
> they are not officially supported and are used at your own risk.

## Features

- Supports [`mkdocs-material`][mkdocs-material].
- Supports [`pymdown-extensions`][pymdown-extensions].
- Automatically generated cover page and table of contents.
- Automatically numbered headings from h1 to h6.
- Selectable PDF engines: WeasyPrint, Prince, ReLaXed.

## Examples

See common markdown examples on [the website][readthedocs] and accompanying PDF.

## Samples

See the [`samples` directory][samples] for easily generated example PDF files
showcasing the documentation for other popular projects that use `MkDocs` for
their documentation.

[mkdocs-material]: https://squidfunk.github.io/mkdocs-material/
[mkdocs-pdf-export-plugin]: https://github.com/zhaoterryy/mkdocs-pdf-export-plugin
[mkdocs-with-pdf]: https://github.com/orzih/mkdocs-with-pdf
[mkdocs]: https://www.mkdocs.org/
[pymdown-extensions]: https://facelessuser.github.io/pymdown-extensions/
[properdocs]: https://properdocs.org/
[pypi]: https://pypi.org/project/mkdocs-to-pdf
[readthedocs]: https://mkdocs-to-pdf.readthedocs.io/en/stable/
[samples]: https://github.com/domWalters/mkdocs-to-pdf/tree/develop/samples
