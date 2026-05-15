"""
Servicio para leer archivos desde Google Drive.
Requiere autenticación OAuth2 y configuración de Google Cloud Console.
"""

import os
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
    from googleapiclient.errors import HttpError
    GOOGLE_API_AVAILABLE = True
except ImportError:
    GOOGLE_API_AVAILABLE = False


class GoogleDriveService:
    """Servicio para leer y procesar archivos de Google Drive."""
    
    # Scopes necesarios para acceder a Google Drive
    SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
    
    # MIME types soportados por Google Drive
    SUPPORTED_MIME_TYPES = {
        'text/plain': ['.txt'],
        'application/pdf': ['.pdf'],
        'application/vnd.google-apps.document': ['.gdoc'],  # Google Docs
        'application/vnd.google-apps.spreadsheet': ['.gsheet'],  # Google Sheets
        'application/vnd.google-apps.presentation': ['.gslide'],  # Google Slides
        'application/msword': ['.doc'],
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
        'application/vnd.google-apps.file': [],  # Archivo genérico
    }
    
    def __init__(self, credentials_file: str = None):
        """
        Inicializa el servicio de Google Drive.
        
        Args:
            credentials_file: Ruta al archivo de credenciales JSON de Google.
                             Si es None, busca en el directorio actual.
        """
        if not GOOGLE_API_AVAILABLE:
            raise ImportError(
                "Las librerías de Google no están instaladas. "
                "Ejecuta: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib"
            )
        
        self.credentials_file = credentials_file or 'credentials.json'
        self.token_file = 'token.json'  # Archivo donde se guarda el token de acceso
        self.service = None
        self._authenticated = False
    
    def authenticate(self) -> bool:
        """
        Autentica con Google Drive usando OAuth2.
        
        Returns:
            True si la autenticación fue exitosa, False en caso contrario.
        """
        creds = None
        
        # Verificar si existe un token guardado
        if os.path.exists(self.token_file):
            creds = Credentials.from_authorized_user_file(self.token_file, self.SCOPES)
        
        # Si no hay credenciales válidas, solicitar autenticación
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    print(f"Error refrescando credenciales: {e}")
                    creds = None
            
            if not creds:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(
                        f"No se encontró el archivo de credenciales: {self.credentials_file}\n"
                        "Descárgalo desde https://console.cloud.google.com/"
                    )
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, self.SCOPES
                )
                creds = flow.run_local_server(port=0)
            
            # Guardar las credenciales para futuras ejecuciones
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())
        
        # Construir el servicio de Drive
        try:
            self.service = build('drive', 'v3', credentials=creds)
            self._authenticated = True
            return True
        except Exception as e:
            print(f"Error construyendo el servicio: {e}")
            return False
    
    def list_files(self, 
                   query: str = None,
                   mime_types: List[str] = None,
                   page_size: int = 50,
                   max_results: int = 100) -> List[Dict]:
        """
        Lista archivos en Google Drive.
        
        Args:
            query: Consulta de búsqueda (ej: "name contains 'reporte'").
            mime_types: Lista de MIME types a filtrar.
            page_size: Número de resultados por página.
            max_results: Máximo número de resultados a retornar.
        
        Returns:
            Lista de diccionarios con información de los archivos.
        """
        if not self._authenticated:
            self.authenticate()
        
        files = []
        
        # Construir la consulta
        search_query = "trashed = false"
        
        if mime_types:
            mime_query = " or ".join([f"mimeType='{mt}'" for mt in mime_types])
            search_query += f" and ({mime_query})"
        
        if query:
            search_query += f" and {query}"
        
        try:
            results = []
            page_token = None
            
            while len(results) < max_results:
                response = self.service.files().list(
                    q=search_query,
                    pageSize=min(page_size, max_results - len(results)),
                    fields="nextPageToken, files(id, name, mimeType, size, createdTime, modifiedTime, webViewLink)",
                    pageToken=page_token,
                    spaces='drive'
                ).execute()
                
                items = response.get('files', [])
                results.extend(items)
                page_token = response.get('nextPageToken')
                
                if not page_token:
                    break
            
            # Convertir a formato estándar
            for item in results[:max_results]:
                file_info = {
                    'id': item['id'],
                    'name': item['name'],
                    'mime_type': item['mimeType'],
                    'size': int(item.get('size', 0)),
                    'created': item.get('createdTime'),
                    'modified': item.get('modifiedTime'),
                    'web_view_link': item.get('webViewLink'),
                    'source': 'google_drive'
                }
                files.append(file_info)
            
            return files
        
        except HttpError as error:
            print(f"Error listando archivos: {error}")
            return []
    
    def download_file(self, file_id: str, output_path: str = None) -> str:
        """
        Descarga un archivo de Google Drive.
        
        Args:
            file_id: ID del archivo en Google Drive.
            output_path: Ruta donde guardar el archivo. Si es None, usa un nombre temporal.
        
        Returns:
            Ruta del archivo descargado.
        """
        if not self._authenticated:
            self.authenticate()
        
        try:
            # Obtener información del archivo
            file_metadata = self.service.files().get(
                fileId=file_id,
                fields='name, mimeType'
            ).execute()
            
            file_name = file_metadata.get('name', 'unknown')
            mime_type = file_metadata.get('mimeType', '')
            
            # Determinar ruta de salida
            if output_path is None:
                output_path = f"/tmp/{file_name}"
            
            # Para documentos de Google, exportar a formato adecuado
            if mime_type == 'application/vnd.google-apps.document':
                request = self.service.files().export_media(
                    fileId=file_id,
                    mimeType='text/plain'
                )
                output_path = output_path.replace('.gdoc', '.txt')
            elif mime_type == 'application/vnd.google-apps.spreadsheet':
                request = self.service.files().export_media(
                    fileId=file_id,
                    mimeType='text/csv'
                )
                output_path = output_path.replace('.gsheet', '.csv')
            else:
                request = self.service.files().get_media(fileId=file_id)
            
            # Descargar archivo
            with open(output_path, 'wb') as out_file:
                downloader = MediaIoBaseDownload(out_file, request)
                done = False
                while not done:
                    status, done = downloader.next_chunk()
                    print(f"Descargando {file_name}: {int(status.progress() * 100)}%")
            
            return output_path
        
        except HttpError as error:
            print(f"Error descargando archivo: {error}")
            raise
    
    def read_file_content(self, file_id: str) -> str:
        """
        Lee el contenido de un archivo directamente sin guardarlo.
        
        Args:
            file_id: ID del archivo en Google Drive.
        
        Returns:
            Contenido del archivo como string.
        """
        import io
        
        if not self._authenticated:
            self.authenticate()
        
        try:
            # Obtener información del archivo
            file_metadata = self.service.files().get(
                fileId=file_id,
                fields='name, mimeType'
            ).execute()
            
            mime_type = file_metadata.get('mimeType', '')
            
            # Para documentos de Google, exportar a texto plano
            if mime_type == 'application/vnd.google-apps.document':
                request = self.service.files().export_media(
                    fileId=file_id,
                    mimeType='text/plain'
                )
            elif mime_type == 'application/vnd.google-apps.spreadsheet':
                request = self.service.files().export_media(
                    fileId=file_id,
                    mimeType='text/csv'
                )
            else:
                request = self.service.files().get_media(fileId=file_id)
            
            # Descargar contenido a memoria
            content = io.BytesIO()
            downloader = MediaIoBaseDownload(content, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            
            content.seek(0)
            return content.read().decode('utf-8', errors='ignore')
        
        except HttpError as error:
            print(f"Error leyendo archivo: {error}")
            raise
    
    def search_files(self, search_term: str, max_results: int = 50) -> List[Dict]:
        """
        Busca archivos por nombre o contenido.
        
        Args:
            search_term: Término de búsqueda.
            max_results: Máximo número de resultados.
        
        Returns:
            Lista de archivos encontrados.
        """
        query = f"fullText contains '{search_term}'"
        return self.list_files(query=query, max_results=max_results)
    
    def get_folder_structure(self, folder_id: str = 'root', recursive: bool = True) -> Dict:
        """
        Obtiene la estructura de carpetas de Google Drive.
        
        Args:
            folder_id: ID de la carpeta raíz (por defecto 'root').
            recursive: Si True, obtiene estructura recursiva.
        
        Returns:
            Diccionario con la estructura de carpetas.
        """
        if not self._authenticated:
            self.authenticate()
        
        try:
            # Obtener información de la carpeta
            folder = self.service.files().get(
                fileId=folder_id,
                fields='id, name, mimeType'
            ).execute()
            
            result = {
                'id': folder['id'],
                'name': folder['name'],
                'type': 'folder',
                'children': []
            }
            
            # Listar contenidos
            query = f"'{folder_id}' in parents and trashed = false"
            results = self.service.files().list(
                q=query,
                fields="files(id, name, mimeType, size)",
                spaces='drive'
            ).execute()
            
            for item in results.get('files', []):
                if item['mimeType'] == 'application/vnd.google-apps.folder':
                    if recursive:
                        child = self.get_folder_structure(item['id'], recursive=True)
                    else:
                        child = {
                            'id': item['id'],
                            'name': item['name'],
                            'type': 'folder',
                            'children': []
                        }
                    result['children'].append(child)
                else:
                    result['children'].append({
                        'id': item['id'],
                        'name': item['name'],
                        'type': 'file',
                        'size': int(item.get('size', 0))
                    })
            
            return result
        
        except HttpError as error:
            print(f"Error obteniendo estructura de carpetas: {error}")
            return {}
