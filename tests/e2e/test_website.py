
from io import BytesIO
from zipfile import ZipFile

from PIL import Image
from playwright.sync_api import sync_playwright


BASE_URL = "http://127.0.0.1:8000/web/"


def make_image(format_name, color):
    """Generate a small test image in memory."""
    buffer = BytesIO()

    Image.new(
        "RGB",
        (80, 80),
        color
    ).save(buffer, format=format_name)

    return buffer.getvalue()


def test_website_loads():
    """Check that FileFlow opens in Chrome."""

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        try:
            page = browser.new_page()
            page.goto(BASE_URL)

            assert page.locator("h1").inner_text() == (
                "Convert files effortlessly."
            )

            assert page.locator(
                "#convertButton"
            ).is_visible()

            print("PASS: FileFlow website opens")

        finally:
            browser.close()


def test_jpg_to_png_download(tmp_path):
    """Upload a JPG, convert it, and verify the PNG."""

    jpg_bytes = make_image("JPEG", "blue")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        try:
            page = browser.new_page(
                accept_downloads=True
            )

            page.goto(BASE_URL)

            # Upload without opening a file dialog
            page.locator("#fileInput").set_input_files({
                "name": "test.jpg",
                "mimeType": "image/jpeg",
                "buffer": jpg_bytes
            })

            page.locator("#outputFormat").select_option("PNG")

            # Click Convert and wait for success
            page.locator("#convertButton").click()

            page.locator("#resultSection").wait_for(
                state="visible",
                timeout=30000
            )

            # Download the result
            with page.expect_download() as download_info:
                page.locator("#downloadButton").click()

            download = download_info.value

            output_path = tmp_path / download.suggested_filename
            download.save_as(output_path)

            # Verify this is a real PNG
            with Image.open(output_path) as image:
                assert image.format == "PNG"
                assert image.size == (80, 80)

            print("PASS: JPG to PNG browser conversion")

        finally:
            browser.close()


def test_batch_conversion_download(tmp_path):
    """Upload two images and verify the resulting ZIP."""

    image1 = make_image("JPEG", "red")
    image2 = make_image("PNG", "green")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)

        try:
            page = browser.new_page(
                accept_downloads=True
            )

            page.goto(BASE_URL)

            # Switch to the Batch tab
            page.get_by_role(
                "button",
                name="Batch",
                exact=True
            ).click()

            # Upload two files
            page.locator("#batchFiles").set_input_files([
                {
                    "name": "first.jpg",
                    "mimeType": "image/jpeg",
                    "buffer": image1
                },
                {
                    "name": "second.png",
                    "mimeType": "image/png",
                    "buffer": image2
                }
            ])

            page.locator("#batchFormat").select_option("PNG")

            page.locator("#batchConvert").click()

            page.locator("#resultSection").wait_for(
                state="visible",
                timeout=30000
            )

            with page.expect_download() as download_info:
                page.locator("#downloadButton").click()

            download = download_info.value

            zip_path = tmp_path / "batch_result.zip"
            download.save_as(zip_path)

            # Verify ZIP contents
            with ZipFile(zip_path) as archive:
                names = archive.namelist()

                assert len(names) == 2
                assert archive.testzip() is None

                for name in names:
                    assert name.lower().endswith(".png")

                    with Image.open(
                        BytesIO(archive.read(name))
                    ) as image:
                        assert image.format == "PNG"
                        image.verify()

            print("PASS: Browser batch conversion")

        finally:
            browser.close()
