# Directrices del Proyecto Baloto

## Estilo de Código
- **Python**: Se recomienda seguir PEP 8.
- Utilizar *type hints* para mejorar la legibilidad y el análisis estático.

## Arquitectura
- Actualmente el entorno virtual está configurado en la raíz.
- Se recomienda estructurar el código fuente en un directorio `src/` o en un paquete con el nombre del proyecto si va a crecer.

## Construcción y Pruebas
- **Entorno**: Asegurarse de activar el entorno virtual (`Scripts/activate`).
- **Dependencias**: Mantener dependencias en `requirements.txt`.
- **Pruebas**: Se recomienda usar `pytest` para las pruebas unitarias.

## Convenciones del Proyecto
- Documentar las funciones complejas con *docstrings*.

## Seguridad
- No incluir secretos ni claves API directamente en el código; usar variables de entorno o un archivo `.env` (asegurándose de añadirlo a `.gitignore`).
