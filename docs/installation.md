# Installation

## Users

`mkdocs-to-pdf` is available on [PyPi](https://pypi.io/project/mkdocs-to-pdf):

```bash
pip install mkdocs-to-pdf
```

By default PDFs are rendered with WeasyPrint. To use `pdf_engine: prince`,
install the `prince` extra:

```bash
pip install "mkdocs-to-pdf[prince]"
```

See [`pdf_engine`](usage.md#pdf_engine).

`mkdocs-to-pdf` works with both [`mkdocs`][mkdocs] and [`properdocs`][properdocs],
a drop-in `mkdocs` fork. Use `properdocs build` in place of `mkdocs build`.

[mkdocs]: https://www.mkdocs.org/
[properdocs]: https://properdocs.org/

## Developers

There are several sets of extras:

- `prince`: Optional Prince PDF engine (the same extra as for users).
- `docs`: Extra packages to build the `docs` directory.
- `samples`: Extra packages to build everything in the
  [`samples`](https://github.com/domWalters/mkdocs-to-pdf/tree/develop/samples)
  directory.

There is also the `all` extra, which installs all of these.

For example:

```bash
pip install mkdocs-to-pdf[all]
```

## Requirements

### WeasyPrint

`mkdocs-to-pdf` depends on [`weasyprint`][weasyprint] (regardless of selected
PDF engine).
`weasyprint` has OS specific dependencies. Follow the guidance in the
[`weasyprint` documentation][weasyprint-install].

[weasyprint]: http://weasyprint.org/
[weasyprint-install]: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#installation

### Prince

The optional `prince` extra installs [`prince-pdf`][prince-pdf], which bundles
the [Prince][prince] PDF engine. Installing this extra installs Prince and is
subject to the [Prince End User License Agreement][prince-license].

The `prince-pdf` Python wrapper is MIT-licensed, but the bundled Prince engine
is proprietary. Without a purchased license, Prince may be used only as
permitted by the EULA, and generated PDFs include Prince notices/watermarking
that must not be removed. Commercial use requires an appropriate [Prince
license][prince-purchase].

To use a purchased license, set `PRINCE_LICENSE_FILE` to the path of your
license file. Set `PRINCE_PATH` to use a separately installed Prince executable
instead of the bundled engine.

[prince-pdf]: https://pypi.org/project/prince-pdf/
[prince]: https://www.princexml.com/
[prince-license]: https://www.princexml.com/license/
[prince-purchase]: https://www.princexml.com/purchase/
