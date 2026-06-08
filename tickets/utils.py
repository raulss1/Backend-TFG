import requests
import mimetypes
import re
from datetime import datetime
from django.conf import settings
import base64
from django.core.files.base import ContentFile
import os

AI_SERVICE_URL = os.getenv("AI_SERVICE_URL",
     "http://localhost:8002/predict/")


def limpiar_texto_general(texto):
    """
    Elimina prefijos comunes (Cif:, Factura:, etc.) y espacios extra.
    Ej: "CIF: B-1234" -> "B-1234"
    """
    if not texto:
        return None
    
    texto_str = str(texto)
    
    patron_prefijos = r'(?i)^(?:cif|nif|factura|invoice|nº|num|numero|fecha|date|total|base|igic|simplificada)\W*'
    texto_limpio = re.sub(patron_prefijos, '', texto_str)
    
    return texto_limpio.strip()

def limpiar_numero(texto):
    """
    Deja solo números y el separador decimal. Convierte comas a puntos.
    Ej: "Total: 14,95 €" -> 14.95 (float)
    """
    if not texto:
        return None

    texto = limpiar_texto_general(texto)

    texto_limpio = re.sub(r'[^\d.,-]', '', str(texto))

    try:
        if ',' in texto_limpio and '.' in texto_limpio:
            texto_limpio = texto_limpio.replace('.', '')
            texto_limpio = texto_limpio.replace(',', '.')
        elif ',' in texto_limpio:
            texto_limpio = texto_limpio.replace(',', '.')            
        return float(texto_limpio)
    except ValueError:
        return None

def limpiar_fecha(texto):
    """
    Busca patrones de fecha DD/MM/YYYY o DD-MM-YY.
    Maneja casos pegados a hora como: "14/02/2519:00" -> 14/02/2025
    """
    if not texto:
        return None
    
    texto = str(texto)
    
    patron = r'(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})'
    
    match = re.search(patron, texto)
    
    if match:
        day, month, year = match.groups()
        
        if len(year) == 4:
            if not (year.startswith('19') or year.startswith('20')):
                year = year[:2]
        
        if len(year) == 2:
            year = f"20{year}"
            
        try:
            return datetime.strptime(f"{year}-{month}-{day}", '%Y-%m-%d').date()
        except ValueError:
            return None
    return None

def procesar_ticket_con_ia(imagen_archivo):
    try:
        nombre_archivo = imagen_archivo.name
        tipo_mime = imagen_archivo.content_type or 'image/jpeg'
        
        imagen_archivo.seek(0)

        print(f"Enviando a IA desde memoria: {nombre_archivo}...")
        
        files = {'file': (nombre_archivo, imagen_archivo, tipo_mime)}
        response = requests.post(AI_SERVICE_URL, files=files)
        
        datos_extraidos = {}
        archivo_final = imagen_archivo

        if response.status_code == 200:
            json_resp = response.json()
            datos_ia = json_resp.get('data', {})
            imagen_b64 = json_resp.get('annotated_image')

            if imagen_b64:
                img_data = base64.b64decode(imagen_b64)
                archivo_final = ContentFile(img_data, name=nombre_archivo)
                print("Imagen procesada recibida correctamente.")

            datos_extraidos = {
                'company_name': limpiar_texto_general(datos_ia.get('company')),
                'cif': limpiar_texto_general(datos_ia.get('cif')),
                'invoice_number': limpiar_texto_general(datos_ia.get('invoice_number')),
                'total': limpiar_numero(datos_ia.get('total')),
                'igic': limpiar_numero(datos_ia.get('igic')),
                'base_amount': limpiar_numero(datos_ia.get('base_amount')),
                'date': limpiar_fecha(datos_ia.get('date')),
                'image': archivo_final
            }
            return datos_extraidos
        else:
            print(f"Error API IA: {response.status_code}")
            return None

    except Exception as e:
        print(f"Error procesando en memoria: {e}")
        return None