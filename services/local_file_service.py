"""
Servicio para leer archivos locales del sistema de archivos.
Soporta múltiples formatos de documentos.
"""

import os
from pathlib import Path
from typing import List, Dict, Optional
import chardet


class LocalFileService:
    """Servicio para leer y procesar archivos locales."""
    
    SUPPORTED_EXTENSIONS = {
        '.txt': 'text/plain',
        '.md': 'text/markdown',
        '.py': 'text/x-python',
        '.js': 'text/javascript',
        '.ts': 'text/typescript',
        '.json': 'application/json',
        '.xml': 'application/xml',
        '.csv': 'text/csv',
        '.html': 'text/html',
        '.css': 'text/css',
        '.yaml': 'application/x-yaml',
        '.yml': 'application/x-yaml',
        '.rst': 'text/x-rst',
        '.log': 'text/plain',
        '.pdf': 'application/pdf',  # Requiere procesamiento especial
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    }
    
    def __init__(self, base_path: str = None):
        """
        Inicializa el servicio de archivos locales.
        
        Args:
            base_path: Ruta base desde donde comenzar la búsqueda.
                      Si es None, usa el directorio actual.
        """
        self.base_path = Path(base_path) if base_path else Path.cwd()
    
    def scan_directory(self, 
                      directory: str = None, 
                      extensions: List[str] = None,
                      recursive: bool = True,
                      max_files: int = 100) -> List[Dict]:
        """
        Escanea un directorio en busca de archivos.
        
        Args:
            directory: Directorio a escanear. Si es None, usa base_path.
            extensions: Lista de extensiones a incluir (ej: ['.txt', '.py']).
                       Si es None, incluye todas las soportadas.
            recursive: Si True, escanea subdirectorios recursivamente.
            max_files: Máximo número de archivos a retornar.
        
        Returns:
            Lista de diccionarios con información de los archivos.
        """
        directory = Path(directory) if directory else self.base_path
        
        if not directory.exists():
            raise FileNotFoundError(f"El directorio {directory} no existe")
        
        if not directory.is_dir():
            raise NotADirectoryError(f"{directory} no es un directorio")
        
        files = []
        extensions = extensions or list(self.SUPPORTED_EXTENSIONS.keys())
        
        # Determinar el método de búsqueda (recursivo o no)
        glob_pattern = '**/*' if recursive else '*'
        
        for ext in extensions:
            for file_path in directory.glob(f"{glob_pattern}{ext}"):
                if file_path.is_file():
                    try:
                        file_info = self.get_file_info(file_path)
                        if file_info:
                            files.append(file_info)
                            if len(files) >= max_files:
                                return files
                    except Exception as e:
                        print(f"Error procesando {file_path}: {e}")
        
        return files
    
    def get_file_info(self, file_path: Path) -> Optional[Dict]:
        """
        Obtiene información detallada de un archivo.
        
        Args:
            file_path: Ruta del archivo.
        
        Returns:
            Diccionario con información del archivo o None si hay error.
        """
        try:
            stat = file_path.stat()
            return {
                'path': str(file_path.absolute()),
                'name': file_path.name,
                'extension': file_path.suffix.lower(),
                'size': stat.st_size,
                'modified': stat.st_mtime,
                'created': stat.st_ctime,
                'mime_type': self.SUPPORTED_EXTENSIONS.get(file_path.suffix.lower(), 'application/octet-stream')
            }
        except Exception as e:
            print(f"Error obteniendo información de {file_path}: {e}")
            return None
    
    def read_file(self, file_path: str, encoding: str = None) -> str:
        """
        Lee el contenido de un archivo.
        
        Args:
            file_path: Ruta del archivo.
            encoding: Codificación del archivo. Si es None, intenta detectarla automáticamente.
        
        Returns:
            Contenido del archivo como string.
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"El archivo {file_path} no existe")
        
        # Detectar codificación si no se especifica
        if encoding is None:
            with open(file_path, 'rb') as f:
                raw_data = f.read(10000)  # Leer primeros 10KB para detectar
                result = chardet.detect(raw_data)
                encoding = result['encoding'] or 'utf-8'
        
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError:
            # Si falla la codificación detectada, intentar con utf-8 y luego latin-1
            for fallback_encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    with open(file_path, 'r', encoding=fallback_encoding) as f:
                        return f.read()
                except UnicodeDecodeError:
                    continue
            raise
    
    def read_multiple_files(self, file_paths: List[str]) -> Dict[str, str]:
        """
        Lee múltiples archivos y retorna un diccionario con sus contenidos.
        
        Args:
            file_paths: Lista de rutas de archivos.
        
        Returns:
            Diccionario {ruta: contenido}.
        """
        contents = {}
        for file_path in file_paths:
            try:
                contents[file_path] = self.read_file(file_path)
            except Exception as e:
                print(f"Error leyendo {file_path}: {e}")
                contents[file_path] = f"ERROR: {str(e)}"
        return contents
    
    def get_directory_summary(self, directory: str = None) -> Dict:
        """
        Obtiene un resumen estadístico de un directorio.
        
        Args:
            directory: Directorio a analizar.
        
        Returns:
            Diccionario con estadísticas del directorio.
        """
        directory = Path(directory) if directory else self.base_path
        
        files = self.scan_directory(directory)
        
        if not files:
            return {'total_files': 0, 'total_size': 0, 'extensions': {}}
        
        total_size = sum(f['size'] for f in files)
        extensions_count = {}
        
        for f in files:
            ext = f['extension']
            extensions_count[ext] = extensions_count.get(ext, 0) + 1
        
        return {
            'total_files': len(files),
            'total_size': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'extensions': extensions_count,
            'directory': str(directory.absolute())
        }
