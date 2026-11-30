"""Capture the frozen short/warm witness from an owner-managed loopback server."""

import argparse
import json
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

SHORT = "The product invoice records a quantity of seven and a unit price of"
DISTRACTOR = "A separate inventory session has products, lot numbers, and unrelated measurements. " * 24


def request(opener, port, route, body):
    data = json.dumps(body, ensure_ascii=False).encode()
    wire = Request(f"http://127.0.0.1:{port}" + route, data, {"Content-Type": "application/json"})
    with opener.open(wire, timeout=60) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=19313)
    parser.add_argument("--capture", type=Path, required=True)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        raise ValueError("An explicit unprivileged loopback port is required")
    opener = build_opener(ProxyHandler({}))
    with opener.open(f"http://127.0.0.1:{args.port}/props", timeout=10) as response:
        props = json.load(response)
    if props.get("model_alias") != "lfm3-ha" or "b1b770d90d94cad9e9ea5b993bdbc383a522fb28" not in props.get("build_info", ""):
        raise ValueError("Pinned runtime alias or source identity differs")
    with args.capture.open("x", encoding="utf-8", newline="\n") as out:
        for label, prompt, cache in (("short", SHORT, False), ("warm", DISTRACTOR * 4 + SHORT, True)):
            erase = request(opener, args.port, "/slots/0?action=erase", {})
            prefix = request(opener, args.port, "/tokenize", {"content": prompt, "add_special": True})["tokens"]
            for repeat in range(2):
                reply = request(opener, args.port, "/completion", {
                    "prompt": prefix, "n_predict": 4, "n_probs": 32, "temperature": -1.0,
                    "seed": 7107, "cache_prompt": cache, "post_sampling_probs": False, "return_tokens": True,
                })
                if len(reply.get("completion_probabilities", ())) != 4 or len(reply.get("tokens", ())) != 4:
                    raise ValueError("Frozen four-token native trace is incomplete")
                out.write(json.dumps({"mode": label, "repeat_index": repeat, "erase": erase,
                                      "prefix": prefix, "reply": reply}) + "\n")
                out.flush()


if __name__ == "__main__":
    main()
