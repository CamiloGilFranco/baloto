import asyncio
from playwright.async_api import async_playwright
import re
import csv
import os

CSV_FILE = "revancha.csv"

# Definimos las columnas del CSV
HEADERS = [
    "Sorteo", "Fecha", "Acumulado", "Total_Ganadores", "Total_Premiacion",
    "Balota1", "Balota2", "Balota3", "Balota4", "Balota5", "SuperBalota",
    "Premio_5_SB", "Ganadores_5_SB",
    "Premio_5", "Ganadores_5",
    "Premio_4_SB", "Ganadores_4_SB", 
    "Premio_4", "Ganadores_4",
    "Premio_3_SB", "Ganadores_3_SB",
    "Premio_3", "Ganadores_3",
    "Premio_2_SB", "Ganadores_2_SB",
    "Premio_0_SB", "Ganadores_0_SB"
]

def init_csv():
    # Eliminamos el archivo si existe para empezar limpio o lo mantenemos si queremos añadir
    # En este caso, si queremos empezar de 2081, quizás sea mejor limpiar
    # if os.path.exists(CSV_FILE): os.remove(CSV_FILE)
    
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(HEADERS)
        print(f"Creado archivo CSV: {CSV_FILE}")

def save_to_csv(data):
    row = []
    # Datos básicos
    row.append(data.get("Sorteo", ""))
    row.append(data.get("Fecha", ""))
    row.append(data.get("Acumulado", ""))
    row.append(data.get("Total_Ganadores", ""))
    row.append(data.get("Total_Premiacion", ""))
    
    # Balotas
    balotas = data.get("Balotas", [])
    for i in range(5):
        row.append(balotas[i] if i < len(balotas) else "")
    row.append(data.get("SuperBalota", ""))
    
    # Tabla de premios
    prizes = data.get("Premios", {})
    keys = ["5 + SB", "5", "4 + SB", "4", "3 + SB", "3", "2 + SB", "0 + SB"]
    
    for k in keys:
        info = prizes.get(k, {"premio": "0", "ganadores": "0"})
        row.append(info["premio"])
        row.append(info["ganadores"])
        
    with open(CSV_FILE, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(row)
    print(f"✅ Datos guardados para sorteo {data.get('Sorteo')}")

async def scrape_baloto_results():
    init_csv() # Asegurar que existe el CSV

    async with async_playwright() as p:
        # Lanzar el navegador
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        # Rango de sorteos
        start_draw = 2081
        end_draw = 2619
        
        for draw_number in range(start_draw, end_draw + 1):
            try:
                url = f"https://baloto.com/resultados-revancha/{draw_number}"
                print(f"\n--- Procesando Sorteo {draw_number} ({draw_number-start_draw+1}/{end_draw-start_draw+1}) ---")
                
                # Ir a la URL (timeout de 60s por si carga muy lento)
                try:
                    await page.goto(url, timeout=60000)
                except Exception as e:
                    print(f"Timeout o error cargando {url}: {e}")
                    continue

                # Esperar a que cargue la información principal
                try:
                    await page.wait_for_selector("text=SORTEO", timeout=10000)
                except:
                    print(f"⚠️ No se encontró indicador de sorteo para {draw_number}. Posible página 404 o estructura diferente.")
                    continue
                
                # --- 1. Información del Sorteo y Fecha ---
                sorteo_el = await page.query_selector("text=SORTEO")
                numero_sorteo = str(draw_number) 
                fecha_sorteo = "No encontrada"
                
                if sorteo_el:
                    padre = await sorteo_el.evaluate_handle('el => el.parentElement')
                    texto_padre = await padre.inner_text()
                    lineas = [l.strip() for l in texto_padre.split('\n') if l.strip()]
                    
                    for i, linea in enumerate(lineas):
                        if "SORTEO" in linea:
                            meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", 
                                    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
                            for j in range(i+1, min(i+5, len(lineas))):
                                if any(mes in lineas[j] for mes in meses) and "de" in lineas[j]:
                                    fecha_sorteo = lineas[j]
                                    break
                            break

                if fecha_sorteo == "No encontrada" and sorteo_el:
                    try:
                        abuelo = await sorteo_el.evaluate_handle('el => el.parentElement.parentElement')
                        texto_abuelo = await abuelo.inner_text()
                        match_fecha = re.search(r"(\d{1,2}\s+de\s+[A-Za-z]+\s+de\s+\d{4})", texto_abuelo, re.IGNORECASE)
                        if match_fecha:
                            fecha_sorteo = match_fecha.group(1)
                    except:
                        pass

                print(f"📅 Fecha: {fecha_sorteo}")

                # --- 2. Acumulado y Totales ---
                full_text = await page.inner_text('body')
                normalized_text = " ".join(full_text.split())

                # Acumulado
                acumulado = "No encontrado"
                match_acum = re.search(r"ACUMULADO DEL SORTEO:?\s*(\$[\d\.\s]+MILLONES|[\d\.\s]+MILLONES)", normalized_text, re.IGNORECASE)
                if match_acum:
                    acumulado = match_acum.group(1)
                else:
                    match_acum_simple = re.search(r"ACUMULADO.*?:?\s*(\$[\d\.]+)", normalized_text, re.IGNORECASE)
                    if match_acum_simple:
                        acumulado = match_acum_simple.group(1)

                # Total Ganadores
                total_ganadores = "No encontrado"
                match_gan = re.search(r"TOTAL GANADORES\s+([\d\.]+)", normalized_text, re.IGNORECASE)
                if match_gan:
                    total_ganadores = match_gan.group(1)

                # Total Premiación
                total_premiacion = "No encontrado"
                match_prem = re.search(r"TOTAL PREMIACIÓN\s+(\$[\d\.]+)", normalized_text, re.IGNORECASE)
                if match_prem:
                    total_premiacion = match_prem.group(1)
                
                # --- 3. Balotas ---
                balotas_data = await page.evaluate("""() => {
                    const candidates = document.querySelectorAll('div[class*="bola"], span[class*="bola"], div[class*="ball"], .circle');
                    const numbers = [];
                    candidates.forEach(el => {
                        const txt = el.innerText.trim();
                        if (/^\\d{2}$/.test(txt)) { 
                            numbers.push(txt);
                        }
                    });
                    return numbers;
                }""")
                
                balotas = []
                super_balota = ""
                if balotas_data and len(balotas_data) >= 6:
                    balotas = balotas_data[:5]
                    super_balota = balotas_data[5]
                else:
                    print(f"⚠️ Balotas irregulares: {balotas_data}")

                # --- 4. Tabla de Premios ---
                prizes_summary = {}
                rows = await page.query_selector_all("table tr")
                if rows:
                    for row in rows:
                        cells = await row.query_selector_all("td")
                        row_text = [await cell.inner_text() for cell in cells]
                        
                        if row_text and len(row_text) == 4:
                            aciertos = row_text[0].replace("\n", " ").strip()
                            premio_total = row_text[1].strip()
                            ganadores = row_text[2].strip()
                            key = " ".join(aciertos.split()) # Normalizar espacios
                            prizes_summary[key] = {
                                "premio": premio_total,
                                "ganadores": ganadores
                            }
                
                # Guardar datos
                data_to_store = {
                    "Sorteo": str(draw_number),
                    "Fecha": fecha_sorteo,
                    "Acumulado": acumulado,
                    "Total_Ganadores": total_ganadores,
                    "Total_Premiacion": total_premiacion,
                    "Balotas": balotas,
                    "SuperBalota": super_balota,
                    "Premios": prizes_summary
                }
                save_to_csv(data_to_store)
                
                # Pausa para cortesía
                await page.wait_for_timeout(500)

            except Exception as e:
                print(f"❌ Error fatal en sorteo {draw_number}: {e}")
                continue

        await browser.close()

if __name__ == "__main__":
    asyncio.run(scrape_baloto_results())
