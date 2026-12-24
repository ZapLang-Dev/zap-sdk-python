# Publish zepa-sdk 0.2.0 to PyPI — Smith steps

Status 2026-12-24: prepared locally only. Nothing published, no PyPI
account/token created by Muse, nothing pushed. Tests pass against a
fake `zepa` CLI; a real-`zepa`-binary integration test is NOT done yet.
Name check 2026-12-24: `zepa-sdk` showed no PyPI package page in web
search (search-checked only, not an API 404 proof) — the first upload
is what claims it, and reserved/similarity filters can still block it.
Version 0.2.0 files can never be re-uploaded once published, so do the
TestPyPI rehearsal first if you want a practice run.

The workflow `.github/workflows/publish.yml` supports both routes and
picks automatically: **Trusted Publishing (OIDC, preferred, no stored
token)** when no token secret exists, or the **API-token fallback**
when the `PYPI_API_TOKEN` GitHub secret is set. It runs tests, builds
sdist + wheel, `twine check`, then publishes. Manual trigger only
(Actions → "Publish to PyPI" → Run workflow → target `pypi`/`testpypi`).

## Route A — Trusted Publishing (recommended, no token)

1. Create a PyPI account at https://pypi.org/account/register/ and
   verify the email. Use an email you control long-term.
2. Enable 2FA (mandatory for uploads): account settings → Two-factor
   authentication → authenticator app (TOTP) or security key. Save the
   recovery codes in your password manager / offline.
3. Register the *pending* publisher (works before the project exists):
   PyPI → your account → **Publishing** → "Add a new pending publisher":
   - PyPI project name: `zepa-sdk`
   - Owner: `ZepaLang-Dev`
   - Repository name: `zepa-sdk-python`
   - Workflow name: `publish.yml`
   - Environment name: `pypi`
4. Tell Muse "PyPI ရပြီ" — Muse uploads this tree (incl.
   `.github/workflows/`) to GitHub repo `ZepaLang-Dev/zepa-sdk-python`
   via Browser (repo must exist with exactly that owner/name, or the
   pending publisher in step 3 must be edited to match), then runs
   Actions → "Publish to PyPI" → Run workflow → target `pypi`.
   No token is created or stored anywhere.
5. After publish: verify https://pypi.org/project/zepa-sdk/ and smoke
   test in a clean venv: `pip install zepa-sdk`, then
   `python -c "from zepa_sdk import ZepaClient; print(ZepaClient().binary)"`
   (prints `zepa`; a real `zepa` binary is still needed for CLI calls).
   Tag `v0.2.0` in the repo.

## Route B — API token fallback (only if Trusted Publishing is blocked)

1. PyPI account + email + 2FA as in Route A steps 1–2.
2. PyPI → Account settings → API tokens → "Add API token": scope
   "Entire account" for the first upload (project-scoped is impossible
   before the project exists). Copy the token once.
3. GitHub repo `ZepaLang-Dev/zepa-sdk-python` → Settings → Secrets and
   variables → Actions → New repository secret:
   - Name: `PYPI_API_TOKEN`
   - Value: paste the token there only (never chat, never repo files).
4. Run Actions → "Publish to PyPI" → target `pypi`. The workflow sees
   the secret and uses the token instead of OIDC.
5. After the first publish: create a new token scoped to project
   `zepa-sdk`, replace the secret, delete the account-scoped token on
   PyPI. Better: switch to Route A (add the trusted publisher under the
   project's Publishing settings) and delete the secret + token.

## Optional rehearsal — TestPyPI first

1. Separate account at https://test.pypi.org/ (same steps: email, 2FA).
2. Add a pending publisher there with the same values as Route A
   step 3, except Environment name: `testpypi`.
   (Or token route: secret name `TEST_PYPI_API_TOKEN`.)
3. Run the workflow with target `testpypi`, check
   https://test.pypi.org/project/zepa-sdk/, then do the real PyPI run.
   TestPyPI does not claim the real PyPI name.

Notes: PyPI normalizes `-`/`_`/case, so `zepa-sdk` also reserves
`zepa_sdk`. First publish claims the name permanently. If the name is
blocked by a similarity filter, stop and tell Muse — do not rename
in a hurry; the fallback name choice is yours.
