"""Command-line entry point for RowanMolecularModelingAgent."""

from __future__ import annotations

from .server import main as server_main


def main() -> None:
    server_main()
