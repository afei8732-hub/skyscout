"""Entry point: python -m skyscout  ->  http://127.0.0.1:8760"""
from __future__ import annotations

import argparse
import webbrowser

import uvicorn

from .config import HOST, PORT


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the SkyScout local app")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    if not args.no_browser:
        try:
            webbrowser.open(f"http://{args.host}:{args.port}")
        except (OSError, webbrowser.Error):
            pass
    uvicorn.run("skyscout.api:app", host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
