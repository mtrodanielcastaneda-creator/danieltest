"""
Servicio para sincronizar análisis con GitHub.
Permite guardar resultados en repositorios y crear issues.
"""

import os
from typing import List, Dict, Optional
from datetime import datetime

try:
    from github import Github, GithubException
    GITHUB_AVAILABLE = True
except ImportError:
    GITHUB_AVAILABLE = False


class GitHubService:
    """Servicio para interactuar con GitHub."""
    
    def __init__(self, token: str = None, repo_name: str = None):
        """
        Inicializa el servicio de GitHub.
        
        Args:
            token: Token de acceso personal de GitHub.
            repo_name: Nombre del repositorio (usuario/repo).
        """
        if not GITHUB_AVAILABLE:
            raise ImportError(
                "PyGithub no está instalada. Ejecuta: pip install PyGithub"
            )
        
        self.token = token or os.getenv('GITHUB_TOKEN')
        self.repo_name = repo_name or os.getenv('GITHUB_REPO')
        self.github = None
        self.repo = None
        
        if self.token:
            self.github = Github(self.token)
            if self.repo_name:
                try:
                    self.repo = self.github.get_repo(self.repo_name)
                except GithubException as e:
                    print(f"Error accediendo al repositorio: {e}")
                    self.repo = None
    
    def is_authenticated(self) -> bool:
        """Verifica si hay autenticación válida."""
        return self.github is not None
    
    def create_analysis_file(self, 
                            content: str, 
                            filename: str = None,
                            branch: str = "main",
                            commit_message: str = None) -> Dict:
        """
        Crea o actualiza un archivo con el análisis en GitHub.
        
        Args:
            content: Contenido del análisis.
            filename: Nombre del archivo (por defecto usa timestamp).
            branch: Rama donde guardar el archivo.
            commit_message: Mensaje del commit.
        
        Returns:
            Información del archivo creado/actualizado.
        """
        if not self.repo:
            return {"success": False, "error": "Repositorio no configurado"}
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"analyses/analysis_{timestamp}.md"
        
        if commit_message is None:
            commit_message = f"Add analysis: {filename}"
        
        try:
            # Verificar si el archivo ya existe
            try:
                file = self.repo.get_contents(filename, ref=branch)
                # Actualizar archivo existente
                self.repo.update_file(
                    path=filename,
                    message=commit_message,
                    content=content,
                    sha=file.sha,
                    branch=branch
                )
                action = "updated"
            except GithubException:
                # Crear nuevo archivo
                self.repo.create_file(
                    path=filename,
                    message=commit_message,
                    content=content,
                    branch=branch
                )
                action = "created"
            
            return {
                "success": True,
                "action": action,
                "filename": filename,
                "branch": branch,
                "url": f"https://github.com/{self.repo_name}/blob/{branch}/{filename}"
            }
        
        except GithubException as e:
            return {"success": False, "error": str(e)}
    
    def create_issue_from_analysis(self,
                                   title: str,
                                   body: str,
                                   labels: List[str] = None) -> Dict:
        """
        Crea un issue en GitHub con el análisis.
        
        Args:
            title: Título del issue.
            body: Cuerpo del issue (contenido del análisis).
            labels: Lista de etiquetas.
        
        Returns:
            Información del issue creado.
        """
        if not self.repo:
            return {"success": False, "error": "Repositorio no configurado"}
        
        try:
            issue = self.repo.create_issue(
                title=title,
                body=body,
                labels=labels or ["analysis"]
            )
            
            return {
                "success": True,
                "issue_number": issue.number,
                "url": issue.html_url,
                "title": issue.title
            }
        
        except GithubException as e:
            return {"success": False, "error": str(e)}
    
    def create_discussion(self,
                         title: str,
                         body: str,
                         category_id: str = None) -> Dict:
        """
        Crea una discusión en GitHub (si el repositorio lo soporta).
        
        Args:
            title: Título de la discusión.
            body: Cuerpo de la discusión.
            category_id: ID de la categoría (opcional).
        
        Returns:
            Información de la discusión creada.
        """
        if not self.repo:
            return {"success": False, "error": "Repositorio no configurado"}
        
        try:
            # Nota: Las discusiones requieren GraphQL API
            # Esta es una implementación básica que puede necesitar ajustes
            return {
                "success": False,
                "error": "Las discusiones requieren configuración adicional de GraphQL"
            }
        
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def list_repository_files(self, 
                             path: str = "analyses/",
                             branch: str = "main") -> List[Dict]:
        """
        Lista archivos en el repositorio.
        
        Args:
            path: Ruta dentro del repositorio.
            branch: Rama a consultar.
        
        Returns:
            Lista de archivos encontrados.
        """
        if not self.repo:
            return []
        
        try:
            contents = self.repo.get_contents(path, ref=branch)
            
            if not isinstance(contents, list):
                contents = [contents]
            
            files = []
            for item in contents:
                files.append({
                    "name": item.name,
                    "path": item.path,
                    "type": item.type,
                    "size": item.size,
                    "url": item.html_url
                })
            
            return files
        
        except GithubException as e:
            print(f"Error listando archivos: {e}")
            return []
    
    def get_user_info(self) -> Optional[Dict]:
        """
        Obtiene información del usuario autenticado.
        
        Returns:
            Información del usuario o None si no hay autenticación.
        """
        if not self.github:
            return None
        
        try:
            user = self.github.get_user()
            return {
                "login": user.login,
                "name": user.name,
                "public_repos": user.public_repos,
                "followers": user.followers,
                "url": user.html_url
            }
        except GithubException as e:
            print(f"Error obteniendo información del usuario: {e}")
            return None
