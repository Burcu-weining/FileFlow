# FileFlow — Security Audit Part 2: Request Body Limits

This small patch is designed for the `security/fileflow-audit` branch **after** the first M29 security patch. It does not replace your entire `api/server.py` or any of your conversion code.

## Files in this ZIP

- `api/request_limits.py`: Pure ASGI request-size middleware.
- `tests/test_request_limits.py`: Eight targeted regression tests.
- `scripts/apply_request_limit.py`: Idempotent script that makes two small edits to `api/server.py`.

## Install on Mac

```bash
cd ~/fileflow
git branch --show-current
git status
# Confirm security/fileflow-audit and a clean working tree.
unzip -o ~/Downloads/FileFlow-Security-Phase2.zip -d ~/fileflow
python scripts/apply_request_limit.py
git diff -- api/server.py
python -m pytest tests/test_request_limits.py -v
python -m pytest tests/ -q
```

## Behavior

The middleware handles POST requests to:

- `/convert`, `/convert-advanced`: 11 MiB raw HTTP body maximum.
- `/convert-batch`, `/pdf-tools`: 22 MiB raw HTTP body maximum.

The slight margin above the file budgets allows for multipart form headers and fields. Existing per-file and per-batch upload limits remain intact. Invalid or oversized bodies receive JSON HTTP 413. The middleware checks Content-Length and independently counts bytes received, then spools accepted request bodies to a temporary disk file before FastAPI's multipart parser starts. This bounds memory use by the middleware, but it creates extra temporary disk I/O and does not stop slow-upload / request flooding or reverse-proxy buffering by itself.

## Proxy and per-user rate limit: unresolved

The current SlowAPI limiter uses `get_remote_address` (ASGI `scope['client']`). This avoids blindly trusting spoofed `X-Forwarded-For`, but multiple visitors may appear as the same reverse-proxy IP and share a rate limit. **Do not change to `get_ipaddr`, read the first `X-Forwarded-For` address, or use `--forwarded-allow-ips='*'` without verifying Render's trusted proxy network and forwarding behavior.** For stronger abuse prevention use a trusted platform/edge proxy rate limiter. Per-user limits are not guaranteed by this patch.

## Advanced worker limits: verified by code inspection, not load testing

The existing `api/advanced_worker.py` calls `apply_resource_limits()`, `api/resource_limits.py` configures `RLIMIT_AS` and `RLIMIT_CPU` on Linux, and `api/server.py` applies a 25-second subprocess timeout, a shared conversion semaphore, output size checks, and cleanup via temporary directories. These controls do not guarantee that Render's whole service cannot run out of RAM; subprocess and infrastructure limits still need real Linux stress tests. Keep `FILEFLOW_MAX_CONVERSIONS=1` and `FILEFLOW_USE_SUBPROCESS=1` configured on Render.

## Before merging to main

1. Confirm existing tests and new request-size tests pass. If there were 36 before installing this patch, expected count is 44, assuming no test changes.
2. Verify the website locally: `/web/`, JPG to PNG, batch, PDF tools.
3. `git add api/server.py api/request_limits.py tests/test_request_limits.py scripts/apply_request_limit.py`
4. Commit and push the **security branch only**.
5. Review the Pull Request before merging and monitor Render after deployment.

Do not claim the website is fully security-audited: request rate, request duration, proxy metadata, dependency patching, and memory-exhaustion threats require ongoing safeguards.
