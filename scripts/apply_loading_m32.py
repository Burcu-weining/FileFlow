"""Apply non-destructive status improvements to FileFlow's web and extension UIs.

Run from the root of the FileFlow repository: python scripts/apply_loading_m32.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

WEB_HELPER = r'''
// M32: Stage-based progress messages. These are elapsed-time hints, not a fake percentage.
function startLoadingFeedback(element, initialMessage) {
    element.classList.add("is-loading");
    element.textContent = initialMessage;
    const timers = [
        setTimeout(() => {
            element.textContent = "Still processing… Larger files can take longer.";
        }, 8000),
        setTimeout(() => {
            element.textContent = "Still working… On free hosting, FileFlow may be waking up. Please keep this page open.";
        }, 20000),
    ];
    return () => {
        timers.forEach(clearTimeout);
        element.classList.remove("is-loading");
    };
}
// End M32 helper.
'''

EXT_HELPER = r'''
// M32: Elapsed-time hints; the backend does not provide live percentage progress.
function startLoadingFeedback(element, initialMessage) {
  element.classList.add("is-loading");
  element.textContent = initialMessage;
  const timers = [
    setTimeout(() => { element.textContent = "Still working… Larger files take longer."; }, 8000),
    setTimeout(() => { element.textContent = "Server may be waking up. Keep this popup open until the download is ready."; }, 20000),
  ];
  return () => {
    timers.forEach(clearTimeout);
    element.classList.remove("is-loading");
  };
}
// End M32 helper.
'''

CSS = r'''
/* M32: accessible indeterminate loading indicator (no fake progress percentage). */
.is-loading::before {
  content: "";
  display: inline-block;
  width: 0.85em;
  height: 0.85em;
  margin-right: 0.55em;
  border: 2px solid currentColor;
  border-top-color: transparent;
  border-radius: 50%;
  vertical-align: -0.12em;
  animation: fileflow-spin 0.9s linear infinite;
}
@keyframes fileflow-spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) {
  .is-loading::before { animation: none; }
}
/* End M32 styles. */
'''


def replace_once(content, before, after, title):
    count = content.count(before)
    if count != 1:
        raise RuntimeError(f"{title}: expected exactly one insertion point; found {count}. No files changed.")
    return content.replace(before, after, 1)


def apply():
    paths = [
        ROOT / "web/script.js", ROOT / "extension/popup.js",
        ROOT / "web/style.css", ROOT / "extension/popup.css",
    ]
    for path in paths:
        if not path.is_file():
            raise RuntimeError(f"Missing {path.relative_to(ROOT)}. Run this script inside your FileFlow project.")
    web, ext, web_css, ext_css = [p.read_text(encoding="utf-8") for p in paths]

    if "// M32: Stage-based progress messages." not in web:
        web = replace_once(web, "function clearResult() {", WEB_HELPER + "\nfunction clearResult() {", "web helper")
        # Single file: only start indicator after all client-side validation is finished.
        web = replace_once(web,
            '    const formData = new FormData();\n    formData.append("file", selectedFile);',
            '    const stopLoading = startLoadingFeedback(statusMessage, "Connecting and uploading…");\n'
            '    const formData = new FormData();\n    formData.append("file", selectedFile);',
            "single file start")
        web = replace_once(web,
            '    } finally {\n        converting = false;',
            '    } finally {\n        stopLoading();\n        converting = false;',
            "single file finish")
        # Batch and PDF tools share advancedUpload; don't replace the function wholesale.
        web = replace_once(web,
            '  const data=new FormData();\n  files.forEach(f=>data.append(\'files\',f));',
            '  const stopLoading = startLoadingFeedback(statusMessage, "Connecting and uploading files…");\n'
            '  const data=new FormData();\n  files.forEach(f=>data.append(\'files\',f));',
            "advanced start")
        web = replace_once(web,
            '  } catch(err) {statusMessage.textContent=err.message;} finally {button.disabled=false;}',
            '  } catch(err) {statusMessage.textContent=err.message;} finally {stopLoading(); button.disabled=false;}',
            "advanced finish")

    if "// M32: Elapsed-time hints;" not in ext:
        ext = replace_once(ext, "function clearResult() {", EXT_HELPER + "\nfunction clearResult() {", "extension helper")
        ext = replace_once(ext,
            '  setBusy(true);\n  status.textContent = "Converting… The free server may need to wake up.";',
            '  setBusy(true);\n  const stopLoading = startLoadingFeedback(status, "Connecting and uploading…");',
            "extension start")
        ext = replace_once(ext,
            '  } finally {\n    setBusy(false);',
            '  } finally {\n    stopLoading();\n    setBusy(false);',
            "extension finish")

    if "/* M32: accessible indeterminate loading indicator" not in web_css:
        web_css += "\n" + CSS
    if "/* M32: accessible indeterminate loading indicator" not in ext_css:
        ext_css += "\n" + CSS

    # Validate all replacement anchors before writing any file.
    for path, output in zip(paths, (web, ext, web_css, ext_css)):
        path.write_text(output, encoding="utf-8")
        print("Updated", path.relative_to(ROOT))
    print("Done. The updater is safe to run again (no duplicate inserts).")


if __name__ == "__main__":
    apply()
