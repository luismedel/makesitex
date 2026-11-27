#!/usr/bin/env python

# The MIT License (MIT)
#
# Copyright (c) 2018-2022 Sunaina Pai
# Copyright (c) 2023      Luis Medel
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

import click
from makesitex_core import BuildOptions, SiteBuilder, SitePaths, log_info


def make_site(
    all: bool,
    config: str,
    layout: str,
    content: str,
    output: str,
    overwrite_output: bool,
) -> None:
    """Build a site while preserving the original script-level API."""
    paths = SitePaths(
        config=config,
        layout=layout,
        content=content,
        output=output,
    )
    options = BuildOptions(
        include_drafts=all,
        overwrite_output=overwrite_output,
    )
    SiteBuilder(paths, options).build()


@click.command()
@click.option("--all", is_flag=True, help="Generate all content, including drafts.")
@click.option(
    "--config",
    type=click.Path(dir_okay=False),
    default="site.json",
    help="Path to the configuration file.",
)
@click.option(
    "--layout",
    type=click.Path(file_okay=False, exists=True),
    default="layout",
    help="Path to the layout directory.",
)
@click.option(
    "--content",
    type=click.Path(file_okay=False, exists=True),
    default="content",
    help="Path to the content directory.",
)
@click.option(
    "--output",
    type=click.Path(file_okay=False),
    default="public",
    help="Path to the output directory.",
)
@click.option("--overwrite-output", is_flag=True, help="Overwrite output directory.")
def main(
    all: bool,
    config: str,
    layout: str,
    content: str,
    output: str,
    overwrite_output: bool,
) -> None:
    log_info("Generating site ...")
    make_site(all, config, layout, content, output, overwrite_output)


if __name__ == "__main__":
    main()
