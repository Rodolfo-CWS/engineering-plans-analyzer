"""
Test the Engineering Plans Analyzer app using Playwright
"""
import asyncio
from playwright.async_api import async_playwright
import os
from pathlib import Path
import time

async def test_app():
    """Test the app by uploading BMW PDF and running AI analysis"""
    print("Starting Playwright test...")

    async with async_playwright() as p:
        # Launch browser
        browser = await p.chromium.launch(headless=False)  # headless=False to see what's happening
        page = await browser.new_page()

        try:
            # Navigate to the app
            print("Navigating to http://localhost:8502")
            await page.goto("http://localhost:8502")

            # Wait for the page to load
            await page.wait_for_timeout(3000)

            # Take a screenshot of the initial state
            await page.screenshot(path="screenshot_1_initial.png")
            print("Screenshot taken: screenshot_1_initial.png")

            # Look for the file uploader in the "Análisis" tab
            print("Looking for file uploader...")

            # Wait for the file uploader to be available
            file_uploader = page.locator('input[type="file"]')
            await file_uploader.wait_for(timeout=10000)
            print("File uploader found")

            # Set the file path
            bmw_file_path = r"C:\Users\SDS\Downloads\TEM_UPDATE_KON_180928_Dolly_B_8in_2D.pdf"
            if not os.path.exists(bmw_file_path):
                print(f"BMW file not found at: {bmw_file_path}")
                return False

            print(f"Uploading file: {bmw_file_path}")
            await file_uploader.set_input_files(bmw_file_path)

            # Wait a bit for the file to upload
            await page.wait_for_timeout(2000)

            # Take a screenshot after file upload
            await page.screenshot(path="screenshot_2_file_uploaded.png")
            print("Screenshot taken: screenshot_2_file_uploaded.png")

            # Look for analysis button or form
            print("Looking for analysis options...")

            # Try to find any button that might start AI analysis
            # Common button texts that might appear
            possible_buttons = [
                "Analizar",
                "Extraer",
                "Procesar",
                "AI",
                "DeepSeek",
                "Siguiente"
            ]

            analysis_button = None
            for button_text in possible_buttons:
                try:
                    button = page.get_by_text(button_text).first
                    if await button.is_visible():
                        analysis_button = button
                        print(f"Found button: {button_text}")
                        break
                except:
                    continue

            if analysis_button:
                print("Clicking analysis button...")
                await analysis_button.click()

                # Wait for analysis to complete (may take a while for AI)
                print("Waiting for analysis to complete...")
                await page.wait_for_timeout(30000)  # Wait up to 30 seconds

                # Take screenshot of results
                await page.screenshot(path="screenshot_3_analysis_results.png")
                print("Screenshot taken: screenshot_3_analysis_results.png")

                # Look for results indicators
                print("Checking for results...")

                # Look for common success indicators
                success_indicators = [
                    "35 materiales",
                    "materiales encontrados",
                    "extracción completada",
                    "éxito"
                ]

                page_content = await page.content()
                found_indicators = []
                for indicator in success_indicators:
                    if indicator.lower() in page_content.lower():
                        found_indicators.append(indicator)

                if found_indicators:
                    print(f"Success indicators found: {found_indicators}")
                    return True
                else:
                    print("No clear success indicators found")
                    return False
            else:
                print("No analysis button found")
                return False

        except Exception as e:
            print(f"Error during test: {e}")
            await page.screenshot(path="screenshot_error.png")
            return False
        finally:
            # Keep browser open for a moment to see results
            print("Keeping browser open for 10 seconds...")
            await page.wait_for_timeout(10000)
            await browser.close()

def main():
    """Run the test"""
    print("Testing Engineering Plans Analyzer with Playwright")
    print("=" * 60)

    # Check if BMW file exists
    bmw_file = r"C:\Users\SDS\Downloads\TEM_UPDATE_KON_180928_Dolly_B_8in_2D.pdf"
    if not os.path.exists(bmw_file):
        print(f"BMW test file not found: {bmw_file}")
        return

    # Run the test
    result = asyncio.run(test_app())

    if result:
        print("\nTest PASSED! App is working correctly")
    else:
        print("\nTest FAILED! Check screenshots for details")

if __name__ == "__main__":
    main()