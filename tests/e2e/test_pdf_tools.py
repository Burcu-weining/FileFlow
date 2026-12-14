
from playwright.sync_api import sync_playwright


BASE_URL = "http://127.0.0.1:8000/web/"


def test_pdf_tools_tab():
    """Check that PDF tools are available."""

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        try:
            page = browser.new_page()
            page.goto(BASE_URL)

            page.get_by_role(
                "button", name="PDF Tools"
            ).click()

            assert page.get_by_text(
                "PDF Tools", exact=True
            ).first.is_visible()

            print("PASS: PDF Tools tab opens")

        finally:
            browser.close()


def test_invalid_file_upload():
    """Check that unsupported files are rejected."""

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        try:
            page = browser.new_page()
            page.goto(BASE_URL)

            page.locator("#fileInput").set_input_files({
                "name": "invalid.txt",
                "mimeType": "text/plain",
                "buffer": b"This is not a valid image."
            })

            page.locator("#convertButton").click()

            # Conversion must not produce a successful
            # download for an unsupported file.
            page.wait_for_timeout(1000)

            assert not page.locator(
                "#downloadButton"
            ).is_visible()

            print("PASS: Invalid file rejected")

        finally:
            browser.close()
