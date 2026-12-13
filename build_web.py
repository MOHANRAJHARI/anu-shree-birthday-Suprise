"""Build the browser surprise with a portrait-friendly display."""

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web_surprise"
MOBILE_STYLE = """
        /* Keep the Pygame canvas portrait-shaped on phones and desktops. */
        #canvas {
            width: min(100vw, 66.666667vh) !important;
            height: min(150vw, 100vh) !important;
            touch-action: none;
        }
        @supports (height: 100dvh) {
            #canvas {
                width: min(100vw, 66.666667dvh) !important;
                height: min(150vw, 100dvh) !important;
            }
        }
        body { background: #f9e9ef !important; }
"""


def add_mobile_styles(html):
    marker = "    </style>"
    if html.count(marker) != 1:
        raise ValueError("Pygbag template changed: expected one closing style tag")
    return html.replace(marker, MOBILE_STYLE + marker, 1)


def main():
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    subprocess.run(
        [
            sys.executable, "-m", "pygbag", "--build", "--no_opt",
            "--width", "800", "--height", "1200", "--ume_block", "0",
            str(WEB_DIR),
        ],
        check=True,
        env=env,
    )
    index = WEB_DIR / "build" / "web" / "index.html"
    index.write_text(add_mobile_styles(index.read_text(encoding="utf-8")), encoding="utf-8")
    print("Mobile-friendly site ready in", index.parent)


if __name__ == "__main__":
    main()
