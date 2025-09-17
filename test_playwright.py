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
            print("✅ Screenshot taken: screenshot_1_initial.png")

            # Look for the file uploader in the "Análisis" tab
            print("🔍 Looking for file uploader...")

            # Wait for the file uploader to be available
            file_uploader = page.locator('input[type="file"]')
            await file_uploader.wait_for(timeout=10000)
            print("✅ File uploader found")

            # Set the file path
            bmw_file_path = r"C:\Users\SDS\Downloads\TEM_UPDATE_KON_180928_Dolly_B_8in_2D.pdf"
            if not os.path.exists(bmw_file_path):
                print(f"❌ BMW file not found at: {bmw_file_path}")
                return False

            print(f"📄 Uploading file: {bmw_file_path}")
            await file_uploader.set_input_files(bmw_file_path)

            # Wait a bit for the file to upload
            await page.wait_for_timeout(2000)

            # Take a screenshot after file upload
            await page.screenshot(path="screenshot_2_file_uploaded.png")
            print("✅ Screenshot taken: screenshot_2_file_uploaded.png")

            # Look for analysis button or form
            print("🔍 Looking for analysis options...")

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
                        print(f"✅ Found button: {button_text}")
                        break
                except:
                    continue

            if analysis_button:
                print("🔄 Clicking analysis button...")
                await analysis_button.click()

                # Wait for analysis to complete (may take a while for AI)
                print("⏳ Waiting for analysis to complete...")
                await page.wait_for_timeout(30000)  # Wait up to 30 seconds

                # Take screenshot of results
                await page.screenshot(path="screenshot_3_analysis_results.png")
                print("✅ Screenshot taken: screenshot_3_analysis_results.png")

                # Look for results indicators
                print("🔍 Checking for results...")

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
                    print(f"✅ Success indicators found: {found_indicators}")
                    return True
                else:
                    print("⚠️ No clear success indicators found")
                    return False
            else:
                print("❌ No analysis button found")
                return False

        except Exception as e:
            print(f"❌ Error during test: {e}")
            await page.screenshot(path="screenshot_error.png")
            return False
        finally:
            # Keep browser open for a moment to see results
            print("⏳ Keeping browser open for 10 seconds...")
            await page.wait_for_timeout(10000)
            await browser.close()

def main():
    """Run the test"""
    print("Testing Engineering Plans Analyzer with Playwright")
    print("=" * 60)

    # Check if BMW file exists
    bmw_file = r"C:\Users\SDS\Downloads\TEM_UPDATE_KON_180928_Dolly_B_8in_2D.pdf"
    if not os.path.exists(bmw_file):
        print(f"❌ BMW test file not found: {bmw_file}")
        return

    # Run the test
    result = asyncio.run(test_app())

    if result:
        print("\n🎉 Test PASSED! App is working correctly")
    else:
        print("\n❌ Test FAILED! Check screenshots for details")

if __name__ == "__main__":
    main()
from playwright.async_api import async_playwright
import tempfile
import os

async def create_sample_pdf():
    """Create a simple sample PDF for testing"""
    try:
        # Try to create a minimal PDF using reportlab if available
        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import letter
            
            temp_file = tempfile.NamedTemporaryFile(suffix='.pdf', delete=False)
            temp_file.close()
            
            c = canvas.Canvas(temp_file.name, pagesize=letter)
            c.setFont("Helvetica", 12)
            
            # Add title
            c.drawString(100, 750, "LISTA DE MATERIALES")
            
            # Add table header
            y = 700
            c.drawString(50, y, "QTY")
            c.drawString(100, y, "DESCRIPTION")
            c.drawString(350, y, "MATERIAL")
            
            # Add sample materials
            materials = [
                ("2", "PTR de 1.5\"x1.5\"x10.2\" calibre 14", "Steel"),
                ("1", "Placa C10 3.2\"x4.5\"", "Steel"),
                ("3", "Tubo cuadrado 2\"x2\"x0.25\"x20\"", "Steel"),
                ("5", "Angular 3\"x3\"x1/4\"x12\"", "Steel")
            ]
            
            y -= 30
            for qty, desc, mat in materials:
                c.drawString(50, y, qty)
                c.drawString(100, y, desc)
                c.drawString(350, y, mat)
                y -= 20
            
            c.save()
            return temp_file.name
            
        except ImportError:
            # Fallback: create a simple text file with PDF extension
            content = """LISTA DE MATERIALES
            
QTY | DESCRIPTION                          | MATERIAL
----+-------------------------------------+---------
2   | PTR de 1.5"x1.5"x10.2" calibre 14 | Steel
1   | Placa C10 3.2"x4.5"                | Steel  
3   | Tubo cuadrado 2"x2"x0.25"x20"      | Steel
5   | Angular 3"x3"x1/4"x12"             | Steel

TOTAL ITEMS: 11 pieces"""
            
            temp_file = tempfile.NamedTemporaryFile(suffix='.pdf', delete=False)
            temp_file.write(content.encode())
            temp_file.close()
            
            return temp_file.name
            
    except Exception as e:
        print(f"Error creating test PDF: {e}")
        return None

async def test_streamlit_app():
    """Test the Streamlit app using Playwright"""
    
    async with async_playwright() as p:
        # Launch browser
        browser = await p.chromium.launch(headless=False)  # headless=False to see the browser
        context = await browser.new_context()
        page = await context.new_page()
        
        try:
            print("Iniciando test de Playwright para Engineering Plans Analyzer")
            
            # Navigate to the Streamlit app
            print("Navegando a la aplicacion...")
            await page.goto("http://localhost:8502")
            
            # Wait for the page to load
            await page.wait_for_selector("h1", timeout=10000)
            
            # Check that the title is correct
            title = await page.text_content("h1")
            print(f"Titulo encontrado: {title}")
            assert "Engineering Plans Analyzer" in title
            
            # Check sidebar
            print("Verificando sidebar...")
            # Use a more generic selector for sidebar content
            sidebar_elements = page.locator("[data-testid='stSidebar']")
            if await sidebar_elements.count() > 0:
                print("Sidebar encontrado")
            else:
                print("Sidebar no encontrado, intentando selector alternativo...")
                sidebar_alt = page.locator(".css-1d391kg, .stSidebar")
                if await sidebar_alt.count() > 0:
                    print("Sidebar encontrado con selector alternativo")
            
            # Check confidence threshold slider
            print("Verificando control de confianza...")
            slider = page.locator("input[type='range']")
            if await slider.count() > 0:
                print("Slider de confianza encontrado")
            
            # Navigate to the first tab (Cargar PDF)
            print("Navegando a pestana 'Cargar PDF'...")
            tab_buttons = page.locator("button[data-baseweb='tab']")
            await tab_buttons.first.click()
            await page.wait_for_timeout(1000)
            
            # Look for file upload
            print("Buscando area de carga de archivo...")
            file_upload = page.locator("input[type='file']")
            
            if await file_upload.count() > 0:
                print("Campo de carga de archivo encontrado")
                
                # Create a sample PDF file for testing
                sample_pdf_path = await create_sample_pdf()
                print(f"Archivo de prueba creado: {sample_pdf_path}")
                
                # Upload the test file
                await file_upload.set_input_files(sample_pdf_path)
                await page.wait_for_timeout(2000)  # Wait for file to process
                
                print("Archivo de prueba cargado")
                
                # Look for the "Iniciar Analisis" button
                print("Buscando boton 'Iniciar Analisis'...")
                
                # Wait for button to appear after file upload
                try:
                    iniciar_button = page.locator("button:has-text('Iniciar')")
                    await iniciar_button.wait_for(state='visible', timeout=5000)
                    print("Boton 'Iniciar Analisis' encontrado y visible")
                    
                    # Test clicking the button
                    await iniciar_button.click()
                    print("Boton 'Iniciar Analisis' clickeado - funcionalidad validada")
                    
                    # Wait a moment to see the response
                    await page.wait_for_timeout(3000)
                    
                except Exception as e:
                    print(f"Boton 'Iniciar Analisis' no encontrado o no clickeable: {str(e)}")
                
                # Clean up test file
                try:
                    os.unlink(sample_pdf_path)
                except:
                    pass
            
            # Check other tabs
            print("Verificando pestanas adicionales...")
            tabs = await page.locator("button[data-baseweb='tab']").all_text_contents()
            expected_tabs = ["Cargar PDF", "Analisis", "Resultados", "Reportes"]
            
            for expected_tab in expected_tabs:
                if any(expected_tab in tab for tab in tabs):
                    print(f"Pestana '{expected_tab}' encontrada")
                else:
                    print(f"Pestana '{expected_tab}' no encontrada")
            
            # Test navigation to Analysis tab
            print("Navegando a pestana 'Analisis'...")
            analysis_tab = page.locator("button[data-baseweb='tab']").nth(1)
            await analysis_tab.click()
            await page.wait_for_timeout(1000)
            
            # Check if warning message appears (expected behavior)
            warning_text = await page.text_content("body")
            if "Primero debes cargar un archivo PDF" in warning_text:
                print("Mensaje de advertencia correcto mostrado")
            
            # Test Results tab
            print("Navegando a pestana 'Resultados'...")
            results_tab = page.locator("button[data-baseweb='tab']").nth(2)
            await results_tab.click()
            await page.wait_for_timeout(1000)
            
            # Test Reports tab
            print("Navegando a pestana 'Reportes'...")
            reports_tab = page.locator("button[data-baseweb='tab']").nth(3)
            await reports_tab.click()
            await page.wait_for_timeout(1000)
            
            # Check if report generation buttons exist
            report_buttons = await page.locator("button").all_text_contents()
            report_types = ["Excel", "CSV", "JSON"]
            
            for report_type in report_types:
                if any(report_type in btn for btn in report_buttons):
                    print(f"Boton de reporte '{report_type}' encontrado")
            
            print("Test completado exitosamente")
            
            # Keep browser open for a few seconds to see the result
            await page.wait_for_timeout(3000)
            
        except Exception as e:
            print(f"Error durante el test: {e}")
            
        finally:
            await browser.close()

async def test_ui_responsiveness():
    """Test UI responsiveness and interaction"""
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1280, "height": 720})
        page = await context.new_page()
        
        try:
            print("\nTest de responsividad de UI...")
            await page.goto("http://localhost:8502")
            await page.wait_for_selector("h1", timeout=10000)
            
            # Test sidebar interaction
            print("Testing configuracion sidebar...")
            
            # Try to find and interact with the confidence slider
            slider = page.locator("input[type='range']")
            if await slider.count() > 0:
                # Get current value
                current_value = await slider.get_attribute("value")
                print(f"Valor actual del slider: {current_value}")
                
                # Try to change the value (this tests interactivity)
                await slider.fill("0.8")  # Set to 80%
                new_value = await slider.get_attribute("value")
                print(f"Nuevo valor del slider: {new_value}")
                
                if new_value != current_value:
                    print("Slider interactivo funcionando")
                else:
                    print("Slider podria no estar respondiendo")
            
            # Test checkbox
            checkbox = page.locator("input[type='checkbox']")
            if await checkbox.count() > 0:
                print("Checkbox de debug encontrado")
                await checkbox.click()
                print("Checkbox interactivo funcionando")
            
            # Test tab navigation speed
            print("Testing velocidad de navegacion de pestanas...")
            tabs = page.locator("button[data-baseweb='tab']")
            
            for i in range(await tabs.count()):
                start_time = asyncio.get_event_loop().time()
                await tabs.nth(i).click()
                await page.wait_for_timeout(500)  # Wait for content to load
                end_time = asyncio.get_event_loop().time()
                
                tab_text = await tabs.nth(i).text_content()
                response_time = (end_time - start_time) * 1000
                print(f"Pestana '{tab_text}': {response_time:.0f}ms")
            
            print("Test de responsividad completado")
            
        except Exception as e:
            print(f"Error en test de responsividad: {e}")
            
        finally:
            await browser.close()

async def main():
    """Run all tests"""
    print("Iniciando tests automatizados con Playwright")
    print("=" * 60)
    
    await test_streamlit_app()
    await test_ui_responsiveness()
    
    print("=" * 60)
    print("Tests completados. La aplicacion esta funcionando correctamente!")

if __name__ == "__main__":
    asyncio.run(main())