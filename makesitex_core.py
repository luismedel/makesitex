"""Core building blocks for the makesitex static-site generator."""

# The MIT License (MIT)
#
# Copyright (c) 2018-2022 Sunaina Pai
# Copyright (c) 2023-2026 Luis Medel
#
# Permission is hereby granted, free of charge, to any person obtaining
# a copy of this software and associated documentation files (the
# "Software"), to deal in the Software without restriction, including
# without limitation the rights to use, copy, modify, merge, publish,
# distribute, sublicense, and/or sell copies of the Software, and to
# permit persons to whom the Software is furnished to do so, subject to
# the following conditions:
#
# The above copyright notice and this permission notice shall be
# included in all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
# EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
# MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
# IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY
# CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,
# TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE
# SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

import glob
import json
import os
import re
import sys
import typing as t
from dataclasses import dataclass
from datetime import datetime

import click
from braceexpand import braceexpand
from jinja2 import Environment, FileSystemLoader, Template, select_autoescape
from typing_extensions import Never


Params = t.Dict[str, t.Any]


def log(msg: str, color: str = "white", is_err: bool = False) -> None:
    """Log a message to the terminal."""
    click.secho(msg, fg=color, err=is_err)


def log_info(msg: str) -> None:
    log(f"[i] {msg}", color="blue")


def log_warn(msg: str) -> None:
    log(f"[w] {msg}", color="yellow")


def log_critical(msg: str) -> Never:
    """Log a critical error and exit."""
    log(msg, color="red", is_err=True)
    sys.exit(1)


def to_bool(value: t.Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    if isinstance(value, str):
        return value.lower() in (
            "true",
            "yes",
            "ok",
            "si",
            "sí",
            "bai",
            "oui",
            "da",
            "1",
        )
    return False


def read_file(filename: str) -> str:
    try:
        with open(filename, "r") as file:
            return file.read()
    except Exception as ex:
        log_critical(f"Error reading from {filename}: {str(ex)}")


def write_file(filename: str, text: str) -> None:
    base_dir = os.path.dirname(filename)
    os.makedirs(base_dir, exist_ok=True)
    if os.path.isfile(filename):
        log_warn(f"Overwriting existing file {filename}")
    try:
        with open(filename, "w") as file:
            file.write(text)
    except Exception as ex:
        log_critical(f"Error writing to {filename}: {str(ex)}")


def expand_files(pattern: str, max_results: int = 0) -> t.List[str]:
    """Expand a file pattern into a list of existing files."""
    result: t.List[str] = []
    for expanded_pattern in braceexpand(pattern):
        result.extend(
            filename
            for filename in glob.glob(expanded_pattern)
            if os.path.isfile(filename)
        )
    return result[:max_results] if max_results else result


def truncate(text: str, words: int = 25) -> str:
    """Remove tags and truncate text to the specified number of words."""
    clean = text.replace('"', "'").replace("\n", " ")
    return " ".join(re.sub("(?s)<.*?>", " ", clean).split()[:words])


def read_header(text: str) -> t.Tuple[Params, int]:
    """Parse a front-matter header and return its values and end position."""
    values: Params = {}
    end = 0

    lines = text.split("\n")
    if lines[0].strip() == "---":
        end += len(lines[0]) + 1

        index = 1
        while lines[index].strip() != "---":
            end += len(lines[index]) + 1
            match = re.match(r"^([^:]+):(.*)$", lines[index])
            if match:
                values[match.group(1).strip()] = match.group(2).strip()
            index += 1
        end += len(lines[index]) + 1

    return values, end


def format_time(date_str: str, output_format: str) -> str:
    """Reformat a textual date using the specified format string."""
    patterns: t.Tuple[str, ...] = (
        "%Y-%m-%d",
        "%Y%m%d",
    )

    for pattern in patterns:
        try:
            date = datetime.strptime(date_str, pattern)
            return date.strftime(output_format)
        except ValueError:
            continue
    log_warn(f"Can't parse date {date_str}")
    return ""


def read_content(filename: str, site_params: Params) -> Params:
    """Read content and metadata from a file into a dictionary."""
    try:
        text = read_file(filename)
        content = dict(site_params)

        date_slug = os.path.basename(filename).split(".")[0]
        match = re.search(r"^(?:(\d\d\d\d-\d\d-\d\d)-)?(.+)$", date_slug)
        if match:
            content.update(
                {
                    "date": match.group(1) or "1970-01-01",
                    "slug": match.group(2),
                }
            )

        header, end = read_header(text)
        content.update(header)
        text = text[end:]

        content.update(
            {
                "content": text,
                "short_date": format_time(content["date"], "%Y-%m-%d"),
                "human_date": format_time(
                    content["date"], content["date_human_format"]
                ),
                "rfc_2822_date": format_time(
                    content["date"], "%a, %d %b %Y %H:%M:%S +0000"
                ),
            }
        )

        return content
    except Exception as ex:
        log_critical(f"Unable to read contents from {filename}: {str(ex)}")


def render_template(template: t.Union[Template, str], params: Params) -> str:
    if isinstance(template, str):
        template = Template(template)
    return template.render(**params)


@dataclass(frozen=True)
class SitePaths:
    """Filesystem locations used during a site build."""

    config: str = "site.json"
    layout: str = "layout"
    content: str = "content"
    output: str = "public"


@dataclass(frozen=True)
class BuildOptions:
    """Flags that change which content is built and where it is written."""

    include_drafts: bool = False
    overwrite_output: bool = False


@dataclass(frozen=True)
class SiteLayouts:
    """Templates required by the site generator."""

    page: Template
    post: Template
    listing: Template
    list_item: Template
    rss: Template
    rss_item: Template
    atom: Template
    atom_item: Template

    @classmethod
    def load(cls, environment: Environment) -> "SiteLayouts":
        return cls(
            page=environment.get_template("page.html"),
            post=environment.get_template("post.html"),
            listing=environment.get_template("list.html"),
            list_item=environment.get_template("item.html"),
            rss=environment.get_template("feed.xml"),
            rss_item=environment.get_template("item.xml"),
            atom=environment.get_template("feed.atom"),
            atom_item=environment.get_template("item.atom"),
        )


class ContentRenderer:
    """Read content files and render pages, indexes, and feeds."""

    def __init__(self, environment: Environment, site_params: Params) -> None:
        self.environment = environment
        self.site_params = site_params

    def render_page(self, path: str, params: Params | None = None) -> Params | None:
        """Render content from the first file matching a path pattern."""
        filename = next(iter(expand_files(path, max_results=1)), None)
        if not filename:
            log_info(f"No files match pattern {path}")
            return None

        page_params = read_content(filename, params or self.site_params)
        page_params["content"] = render_template(page_params["content"], page_params)

        if filename.endswith((".md", ".mkd", ".mkdn", ".mdown", ".markdown")):
            try:
                import markdown

                page_params["content"] = markdown.markdown(
                    page_params["content"],
                    extensions=self.site_params.get("markdown_extensions", []),
                )
            except ImportError as ex:
                log_critical(f"Cannot render Markdown in {path}: {str(ex)}")

        return page_params

    def render_pages(
        self,
        pattern: str,
        destination_pattern: str,
        default_layout: Template,
        params: Params | None = None,
    ) -> t.List[Params]:
        """Render every content file matching a pattern."""
        pages: t.List[Params] = []
        render_params = params or self.site_params

        for source_path in expand_files(pattern):
            page_params = self.render_page(source_path, render_params)
            if not page_params:
                continue

            pages.append(page_params)
            custom_template: str | None = page_params.get("template")
            layout = (
                self.environment.get_template(custom_template)
                if custom_template
                else default_layout
            )
            output = render_template(layout, page_params)

            destination = render_template(destination_pattern, page_params)
            log_info(f"Rendering {source_path} > {destination} ...")
            write_file(destination, output)

        return sorted(pages, key=lambda page: page["date"], reverse=True)

    def render_index(
        self,
        front_content: Params | None,
        pages: t.List[Params],
        destination_pattern: str,
        list_layout: Template,
        item_layout: Template,
        params: Params | None = None,
    ) -> None:
        """Render an index or feed from a collection of pages."""
        index_params = dict(params or self.site_params)
        items = []
        for page_params in pages:
            item_params = dict(index_params, **page_params)
            item_params["summary"] = (
                page_params.get("summary")
                or page_params.get("description")
                or truncate(page_params["content"])
            )
            items.append(render_template(item_layout, item_params))

        if front_content:
            index_params["front_content"] = front_content.get("content", "")
        index_params["content"] = "".join(items)
        output = render_template(list_layout, index_params)

        destination = render_template(destination_pattern, index_params)
        log_info(f"Rendering {len(items)} items ...")
        write_file(destination, output)


class SiteBuilder:
    """Coordinate a complete site build."""

    def __init__(self, paths: SitePaths, options: BuildOptions) -> None:
        self.paths = paths
        self.options = options

    def build(self) -> None:
        self._prepare_output()
        site_params = self._load_site_params()
        environment = Environment(
            loader=FileSystemLoader(self.paths.layout),
            autoescape=select_autoescape(),
        )
        layouts = SiteLayouts.load(environment)
        renderer = ContentRenderer(environment, site_params)

        self._build_root_pages(renderer, layouts)

        content_dirs: Params = site_params.get("content_dirs", {})
        for directory, metadata in content_dirs.items():
            self._build_content_directory(
                directory,
                metadata,
                site_params,
                renderer,
                layouts,
            )

    def _prepare_output(self) -> None:
        try:
            os.makedirs(
                self.paths.output,
                exist_ok=self.options.overwrite_output,
            )
        except Exception as ex:
            log_critical(
                f"Error creating output directory {self.paths.output}: {str(ex)}"
            )

    def _load_site_params(self) -> Params:
        site_params: Params = {
            "author": "Admin",
            "site_subtitle": "",
            "site_description": "",
            "date_human_format": "%d %b, %Y",
            "current_year": datetime.now().year,
        }

        if os.path.isfile(self.paths.config):
            log_info(f"Reading configuration from {self.paths.config}")
            site_params.update(json.loads(read_file(self.paths.config)))
        else:
            log_warn(
                f"Configuration file {self.paths.config} not found. Using defaults."
            )

        log_info(f"Generating site with params: {json.dumps(site_params, indent=2)}")
        return site_params

    def _build_root_pages(
        self,
        renderer: ContentRenderer,
        layouts: SiteLayouts,
    ) -> None:
        renderer.render_pages(
            f"{self.paths.content}/[!_]*.{{md,html}}",
            f"{self.paths.output}/{{{{ slug }}}}/index.html",
            layouts.page,
        )
        renderer.render_pages(
            f"{self.paths.content}/_index.{{md,html}}",
            f"{self.paths.output}/index.html",
            layouts.page,
        )

    def _build_content_directory(
        self,
        directory: str,
        metadata: Params,
        site_params: Params,
        renderer: ContentRenderer,
        layouts: SiteLayouts,
    ) -> None:
        output_subdir: str = metadata.get("slug", directory)
        title: str = metadata.get("title", directory.capitalize())
        log_info(f"Rendering content dir {title} => {output_subdir} ...")

        directory_params = dict(
            dir=output_subdir,
            title=title,
            current_content_dir=metadata,
            **site_params,
        )
        exclusion_prefix = "" if self.options.include_drafts else "[!_]"
        pages = renderer.render_pages(
            f"{self.paths.content}/{directory}/{exclusion_prefix}*.{{md,html}}",
            f"{self.paths.output}/{output_subdir}/{{{{ slug }}}}/index.html",
            layouts.post,
            directory_params,
        )

        if to_bool(metadata.get("generate_index")):
            self._build_generated_index(
                directory,
                title,
                output_subdir,
                pages,
                site_params,
                directory_params,
                renderer,
                layouts,
            )
        else:
            renderer.render_pages(
                f"{self.paths.content}/{directory}/_index.{{md,html}}",
                f"{self.paths.output}/{output_subdir}/index.html",
                layouts.page,
                site_params,
            )

        if to_bool(metadata.get("generate_rss")):
            self._build_feeds(
                output_subdir,
                pages,
                directory_params,
                renderer,
                layouts,
            )

    def _build_generated_index(
        self,
        directory: str,
        title: str,
        output_subdir: str,
        pages: t.List[Params],
        site_params: Params,
        directory_params: Params,
        renderer: ContentRenderer,
        layouts: SiteLayouts,
    ) -> None:
        log_info("Generating index ...")
        front_content = renderer.render_page(
            f"{self.paths.content}/{directory}/_index.{{md,html}}",
            site_params,
        )
        if front_content:
            log_info(f"Found front content for {title}")

        renderer.render_index(
            front_content,
            pages,
            f"{self.paths.output}/{output_subdir}/index.html",
            layouts.listing,
            layouts.list_item,
            directory_params,
        )

    def _build_feeds(
        self,
        output_subdir: str,
        pages: t.List[Params],
        directory_params: Params,
        renderer: ContentRenderer,
        layouts: SiteLayouts,
    ) -> None:
        log_info("Generating RSS ...")
        renderer.render_index(
            None,
            pages,
            f"{self.paths.output}/{output_subdir}/feed.xml",
            layouts.rss,
            layouts.rss_item,
            directory_params,
        )
        renderer.render_index(
            None,
            pages,
            f"{self.paths.output}/{output_subdir}/feed.atom",
            layouts.atom,
            layouts.atom_item,
            directory_params,
        )
