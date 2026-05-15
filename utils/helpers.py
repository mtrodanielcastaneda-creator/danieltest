"""
Funciones utilitarias para la aplicación.
"""

from datetime import datetime
from typing import Union


def format_file_size(size_bytes: int) -> str:
    """
    Formatea un tamaño en bytes a una representación legible.
    
    Args:
        size_bytes: Tamaño en bytes.
    
    Returns:
        String con el tamaño formateado (ej: "1.5 MB").
    """
    if size_bytes < 0:
        return "0 B"
    
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    unit_index = 0
    size = float(size_bytes)
    
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    
    if unit_index == 0:
        return f"{int(size)} {units[unit_index]}"
    else:
        return f"{size:.2f} {units[unit_index]}"


def format_date(timestamp: Union[float, str, datetime], 
                format_string: str = "%Y-%m-%d %H:%M") -> str:
    """
    Formatea una fecha/timestamp a string legible.
    
    Args:
        timestamp: Timestamp (float), string ISO, o objeto datetime.
        format_string: Formato de salida (por defecto: "%Y-%m-%d %H:%M").
    
    Returns:
        String con la fecha formateada.
    """
    if timestamp is None:
        return "N/A"
    
    try:
        if isinstance(timestamp, datetime):
            dt = timestamp
        elif isinstance(timestamp, (int, float)):
            dt = datetime.fromtimestamp(timestamp)
        elif isinstance(timestamp, str):
            # Intentar parsear formato ISO
            if 'T' in timestamp:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            else:
                dt = datetime.strptime(timestamp, "%Y-%m-%d")
        else:
            return str(timestamp)
        
        return dt.strftime(format_string)
    
    except Exception:
        return str(timestamp)


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Trunca un texto a una longitud máxima.
    
    Args:
        text: Texto a truncar.
        max_length: Longitud máxima.
        suffix: Sufijo a añadir si se trunca.
    
    Returns:
        Texto truncado.
    """
    if not text or len(text) <= max_length:
        return text or ""
    
    return text[:max_length - len(suffix)] + suffix


def sanitize_filename(filename: str) -> str:
    """
    Sanitiza un nombre de archivo eliminando caracteres inválidos.
    
    Args:
        filename: Nombre de archivo original.
    
    Returns:
        Nombre de archivo sanitizado.
    """
    # Caracteres inválidos en Windows y Unix
    invalid_chars = '<>:"/\\|?*'
    
    sanitized = filename
    for char in invalid_chars:
        sanitized = sanitized.replace(char, '_')
    
    # Eliminar espacios al inicio/fin
    sanitized = sanitized.strip()
    
    # Limitar longitud
    if len(sanitized) > 255:
        name, ext = sanitized.rsplit('.', 1) if '.' in sanitized else (sanitized, '')
        max_name_length = 255 - len(ext) - 1 if ext else 255
        sanitized = name[:max_name_length] + ('.' + ext if ext else '')
    
    return sanitized or "unnamed_file"


def estimate_tokens(text: str) -> int:
    """
    Estima el número de tokens en un texto (aproximación).
    
    Args:
        text: Texto a analizar.
    
    Returns:
        Número estimado de tokens.
    """
    # Aproximación: ~4 caracteres por token en inglés
    # ~3-5 caracteres en español
    if not text:
        return 0
    
    return len(text) // 4


def print_progress(current: int, total: int, prefix: str = "Progreso", length: int = 50):
    """
    Imprime una barra de progreso en la consola.
    
    Args:
        current: Progreso actual.
        total: Total a completar.
        prefix: Texto antes de la barra.
        length: Longitud de la barra en caracteres.
    """
    percent = min(100, max(0, (current / total) * 100)) if total > 0 else 0
    filled_length = int(length * current // total) if total > 0 else 0
    bar = '█' * filled_length + '-' * (length - filled_length)
    
    print(f'\r{prefix}: |{bar}| {percent:.1f}% ({current}/{total})', end='', flush=True)
    
    if current >= total:
        print()  # Nueva línea al completar
