# makesitex

A small static-site generator based on Sunaina Pai's
[makesite](https://github.com/sunainapai/makesite). It renders Markdown or
HTML with Jinja templates configured from `site.json`.

## Installation

Install the command directly from GitHub:

```sh
python -m pip install \
  "makesitex @ git+https://github.com/luismedel/makesitex.git@master"
```

For a reproducible site build, pin a tag or commit in its requirements file:

```text
makesitex @ git+https://github.com/luismedel/makesitex.git@<commit>
```

You can also run the command as `python -m makesitex`.

## Quick start

A site needs only three entries in its working directory:

```text
content/
layout/
site.json
```

Generate it with:

```sh
makesitex --output public
```

Build and preview the included example:

```sh
git clone https://github.com/luismedel/makesitex.git
cd makesitex
python -m venv .e_make
.e_make/bin/pip install -e .
.e_make/bin/makesitex --output public
cp -R static/. public/
python -m http.server 8000 -d public
```

The generator renders pages only; copy static assets as a separate build step.

## Command-line interface

```text
makesitex [OPTIONS]

  --all                Include files prefixed with an underscore.
  --config FILE        Configuration file. Default: site.json.
  --layout DIRECTORY   Jinja template directory. Default: layout.
  --content DIRECTORY  Content directory. Default: content.
  --output DIRECTORY   Output directory. Default: public.
  --overwrite-output   Allow writing into an existing output directory.
  --help               Show the command help.
```

## Site structure

```text
content/
  _index.md
  404.md
  blog/
    _index.md
    2026-11-27-hello.md
layout/
  page.html
  post.html
  list.html
  item.html
  feed.xml
  item.xml
  feed.atom
  item.atom
site.json
```

- Root content becomes regular pages.
- `content/_index.md` becomes the home page.
- Configure subdirectories through `content_dirs` to generate listings and
  feeds.
- Files prefixed with `_` are excluded from normal post generation. The
  special `_index.md` file supplies introductory content for an index.
- `--all` includes underscore-prefixed files.

Markdown files may contain a simple front-matter block:

```markdown
---
title: Hello
slug: hello-world
date: 2026-11-27
summary: A short description.
template: post.html
---

Page content.
```

The date and slug default to values inferred from a filename such as
`2026-11-27-hello.md`. Front matter overrides those inferred values.

## Configuration

Values from `site.json` are available directly to content and templates:

```json
{
    "author": "Luis Medel",
    "site_subtitle": "Another makesitex site",
    "site_description": "",
    "date_human_format": "%d %b, %Y",
    "markdown_extensions": [
        "fenced_code",
        "pymdownx.tilde",
        "pymdownx.tasklist"
    ],
    "content_dirs": {
        "blog": {
            "title": "My blog",
            "slug": "blog",
            "generate_index": true,
            "generate_rss": true
        }
    }
}
```

Each entry in `content_dirs` corresponds to `content/<name>/`:

- `title` is exposed to its templates.
- `slug` changes its output directory; it defaults to the entry name.
- `generate_index` renders `layout/list.html` and `layout/item.html`.
- `generate_rss` renders both RSS and Atom feeds.

The generator also provides these values:

- `short_date`: date formatted as `YYYY-MM-DD`.
- `human_date`: date formatted with `date_human_format`.
- `rfc_2822_date`: feed-compatible date.
- `current_year`: year at build time.
- `current_content_dir`: configuration for the section being rendered.
- `content`: rendered page body or rendered list items.

If a page defines `template` in its front matter, that template replaces the
default `page.html` or `post.html`.

## Rendering process

1. Load defaults and merge `site.json`.
2. Create the Jinja environment from `layout/`.
3. Read front matter and infer missing dates and slugs.
4. Render Jinja expressions inside the source content.
5. Convert Markdown to HTML using the configured extensions.
6. Apply the page or post template.
7. Build configured indexes and feeds.
8. Write the resulting files to the output directory.

## Using the Python API

```python
from makesitex_core import BuildOptions, SiteBuilder, SitePaths

SiteBuilder(
    SitePaths(
        config="site.json",
        layout="layout",
        content="content",
        output="public",
    ),
    BuildOptions(include_drafts=False, overwrite_output=True),
).build()
```

## Development

Install the project and linting tools:

```sh
python -m venv .e_make
.e_make/bin/pip install -e .
.e_make/bin/pip install -r requirements-linting.txt
```

Run the checks:

```sh
.e_make/bin/ruff check makesitex.py makesitex_core.py
.e_make/bin/ruff format --check makesitex.py makesitex_core.py
.e_make/bin/mypy --ignore-missing-imports \
  --python-version=3.11 makesitex.py makesitex_core.py
```

## Example site

[luismedel.github.io/makesitex](https://luismedel.github.io/makesitex/).

## License

MIT. See [LICENSE](LICENSE).
