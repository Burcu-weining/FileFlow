# FileFlow Privacy Policy — installation

This patch adds `web/privacy.html` and a script to insert visible privacy-policy links into **your existing** website and Chrome popup without replacing their current HTML/JavaScript. It does not change your API.

1. Work from a new feature branch: `git switch -c feature/privacy-policy` (from updated `main`).
2. Extract this ZIP at the root of your existing `~/fileflow` folder.
3. Run `python scripts/add_privacy_links.py`. This edits `web/index.html` and `extension/popup.html`. Running it twice does not duplicate the links.
4. Review the draft privacy text. In particular, confirm the deployed Render logs, use of any analytics, how long data is retained, and a suitable private contact method before declaring it a final policy.
5. Run `python -m pytest tests/ -q` and `python -m uvicorn api.server:app --reload`.
6. Visit `http://127.0.0.1:8000/web/` and `http://127.0.0.1:8000/web/privacy.html` and check the footer link.
7. For the Chrome extension, test the link after deployment: its URL points to the **public** Render privacy page, not localhost.
8. Commit on your feature branch and push. Merge into `main` after the final copy and checks are approved. Render's latest deploy should then serve `/web/privacy.html`.

Note: Chrome Web Store publication requires accurate disclosures and a public privacy-policy URL. The policy is not a replacement for legal review where applicable.
