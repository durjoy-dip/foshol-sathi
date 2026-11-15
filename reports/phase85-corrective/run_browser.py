"""Fresh-process Phase 8.5 browser checks; preserves historical reports and real rate limits."""

import json
import os
import pathlib
import socket
import subprocess
import time
import urllib.request

root = pathlib.Path(__file__).resolve().parents[2]
results = []
groups = [("auto",spec,project) for spec in ["workflow.spec.ts","assistant.spec.ts","phase85.spec.ts","water-regressions.spec.ts"] for project in ["desktop","mobile"]] + [("lookup","water-regressions.spec.ts","desktop")]

for mode, spec, project in groups:
    # Do not run tests against or terminate an unrelated existing server.
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", 8766))
    env = dict(
        os.environ,
        ADVISORY_AI_MODE=mode,
        TEST_BASE_URL="http://127.0.0.1:8766",
        EXPECT_AI="1" if mode == "auto" else "0",
    )
    server = subprocess.Popen(
        [
            str(root / ".venv/bin/python"),
            "-m",
            "uvicorn",
            "services.api.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8766",
        ],
        cwd=root,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    label = mode + "-" + spec.split(".")[0] + "-" + (project or "both")
    try:
        for _ in range(80):
            if server.poll() is not None:
                raise RuntimeError("Owned QA server could not start")
            try:
                with urllib.request.urlopen(
                    env["TEST_BASE_URL"] + "/api/v1/options", timeout=1
                ) as response:
                    options = json.load(response)
                assert len(options["crops"]) == 3 and len(options["districts"]) == 64
                break
            except OSError:
                time.sleep(0.25)
        else:
            raise RuntimeError("QA startup timeout")
        command = [
            "node_modules/.bin/playwright",
            "test",
            spec,
            "--output",
            "test-results/" + label,
        ]
        if project:
            command += ["--project=" + project]
        print("FRESH", label, flush=True)
        run = subprocess.run(
            command,
            check=False,
            cwd=root / "apps/web",
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=300,
        )
        (root / "reports/phase85-corrective" / ("browser-" + label + ".txt")).write_text(run.stdout)
        print(run.stdout[-2000:], flush=True)
        results.append({"group": label, "exit_code": run.returncode, "output": run.stdout})
    finally:
        server.terminate()
        try:
            server.wait(timeout=8)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
(root / "reports/phase85-corrective/browser.json").write_text(
    json.dumps(results, ensure_ascii=False, indent=2) + "\n"
)
raise SystemExit(any(r["exit_code"] for r in results))
