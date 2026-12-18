"""Local, read-only preflight. Never print endpoints or credentials."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path)
    args = parser.parse_args()
    try:
        u = urlsplit(os.getenv("AGENT_WIKI_URL", ""))
        valid = bool(u.hostname and not (u.username or u.password or u.query or u.fragment)
                     and (u.scheme == "https" or (u.scheme == "http" and u.hostname == "127.0.0.1"))
                     and u.path.rstrip("/").endswith("/mcp") and u.port != 0)
    except ValueError:
        valid = False
    result = {"reader_cli_url_valid":valid, "reader_token_present":bool(os.getenv("AGENT_WIKI_TOKEN","").strip()), "network_tested":False}
    if args.repo:
        result["missing_files"] = [n for n in ("AGENTS.md","SECURITY.md","deploy.py","reader.py","suite.py","wiki_pages.py","docs/suite.md") if not (args.repo/n).is_file()]
    print(json.dumps(result))

if __name__ == "__main__":
    main()
