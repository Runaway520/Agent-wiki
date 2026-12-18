"""Windows login entry. Keep paths as argument values, never shell commands."""
import json
from pathlib import Path
import sys
from suite import main

if __name__=="__main__":
    cfg=Path.home()/".local/state/agent-wiki/windows.json"
    sys.argv=[sys.argv[0],*json.loads(cfg.read_text(encoding="utf-8"))]
    main()
