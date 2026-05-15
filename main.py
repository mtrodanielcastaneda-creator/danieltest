#!/usr/bin/env python3
"""
Document Analyzer - Aplicación principal

Analiza documentos desde Google Drive o archivos locales usando OpenRouter API.
"""

import os
import sys
import argparse
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Importar servicios y analizadores
from services.local_file_service import LocalFileService
from analyzers.openrouter_analyzer import OpenRouterAnalyzer
from utils.helpers import format_file_size, format_date, print_progress


def analyze_local_files(args):
    """Analiza archivos locales."""
    print(f"\n📁 Escaneando directorio: {args.path}")
    
    local_service = LocalFileService()
    
    # Escanear directorio
    files = local_service.scan_directory(
        directory=args.path,
        extensions=args.extensions.split(',') if args.extensions else None,
        recursive=not args.no_recursive,
        max_files=args.max_files
    )
    
    if not files:
        print("❌ No se encontraron archivos para analizar.")
        return
    
    print(f"✅ Encontrados {len(files)} archivos")
    
    # Inicializar analizador
    try:
        analyzer = OpenRouterAnalyzer(model=args.model)
    except ValueError as e:
        print(f"❌ Error: {e}")
        return
    
    # Leer y analizar archivos
    results = []
    for i, file_info in enumerate(files):
        print(f"\n[{i+1}/{len(files)}] Procesando: {file_info['name']}")
        
        try:
            content = local_service.read_file(file_info['path'])
            
            # Limitar tamaño del contenido si es necesario
            if args.max_content_length and len(content) > args.max_content_length:
                content = content[:args.max_content_length]
                print(f"   ⚠️  Contenido truncado a {args.max_content_length} caracteres")
            
            # Analizar
            result = analyzer.analyze_text(
                text=content,
                prompt=args.prompt,
                max_tokens=args.max_tokens
            )
            
            if result['success']:
                print(f"   ✅ Análisis completado")
                results.append({
                    'file': file_info['name'],
                    'path': file_info['path'],
                    'analysis': result['analysis'],
                    'model': result['model']
                })
                
                # Guardar resultado individual si se solicita
                if args.output_dir:
                    output_path = Path(args.output_dir)
                    output_path.mkdir(parents=True, exist_ok=True)
                    
                    analysis_file = output_path / f"{Path(file_info['name']).stem}_analysis.md"
                    with open(analysis_file, 'w', encoding='utf-8') as f:
                        f.write(f"# Análisis: {file_info['name']}\n\n")
                        f.write(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                        f.write(f"Modelo: {result['model']}\n\n")
                        f.write(result['analysis'])
                    print(f"   💾 Guardado en: {analysis_file}")
            else:
                print(f"   ❌ Error en análisis: {result.get('error', 'Unknown')}")
        
        except Exception as e:
            print(f"   ❌ Error procesando archivo: {e}")
    
    # Resumen final
    print(f"\n{'='*60}")
    print(f"📊 RESUMEN")
    print(f"{'='*60}")
    print(f"Archivos procesados: {len(results)}/{len(files)}")
    
    if args.output_dir:
        print(f"Resultados guardados en: {args.output_dir}")
    
    # Mostrar análisis de cada archivo
    if args.verbose:
        print(f"\n{'='*60}")
        print("📄 ANÁLISIS DETALLADOS")
        print(f"{'='*60}")
        
        for result in results:
            print(f"\n📁 {result['file']}")
            print(f"{'-'*40}")
            print(result['analysis'][:500] + "..." if len(result['analysis']) > 500 else result['analysis'])


def analyze_google_drive(args):
    """Analiza archivos desde Google Drive."""
    print("\n🔗 Conectando con Google Drive...")
    
    try:
        from services.google_drive_service import GoogleDriveService
        
        drive_service = GoogleDriveService(
            credentials_file=args.credentials_file
        )
        
        # Autenticar
        if not drive_service.authenticate():
            print("❌ Error de autenticación con Google Drive")
            return
        
        print("✅ Autenticación exitosa")
        
        # Listar archivos
        print(f"\n📂 Buscando archivos en Google Drive...")
        
        files = drive_service.list_files(
            query=args.query,
            max_results=args.max_files
        )
        
        if not files:
            print("❌ No se encontraron archivos coincidentes")
            return
        
        print(f"✅ Encontrados {len(files)} archivos")
        
        # Inicializar analizador
        try:
            analyzer = OpenRouterAnalyzer(model=args.model)
        except ValueError as e:
            print(f"❌ Error: {e}")
            return
        
        # Analizar archivos
        results = []
        for i, file_info in enumerate(files):
            print(f"\n[{i+1}/{len(files)}] Procesando: {file_info['name']}")
            
            try:
                content = drive_service.read_file_content(file_info['id'])
                
                # Limitar tamaño
                if args.max_content_length and len(content) > args.max_content_length:
                    content = content[:args.max_content_length]
                
                result = analyzer.analyze_text(
                    text=content,
                    prompt=args.prompt,
                    max_tokens=args.max_tokens
                )
                
                if result['success']:
                    print(f"   ✅ Análisis completado")
                    results.append({
                        'file': file_info['name'],
                        'id': file_info['id'],
                        'link': file_info.get('web_view_link', ''),
                        'analysis': result['analysis']
                    })
                else:
                    print(f"   ❌ Error: {result.get('error', 'Unknown')}")
            
            except Exception as e:
                print(f"   ❌ Error: {e}")
        
        # Resumen
        print(f"\n{'='*60}")
        print(f"📊 RESUMEN")
        print(f"{'='*60}")
        print(f"Archivos procesados: {len(results)}/{len(files)}")
        
        if args.output_file:
            with open(args.output_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            print(f"💾 Resultados guardados en: {args.output_file}")
    
    except ImportError as e:
        print(f"❌ Error: Librerías de Google no instaladas")
        print(f"   Ejecuta: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib")
    except FileNotFoundError as e:
        print(f"❌ {e}")
        print(f"   Descarga credenciales desde: https://console.cloud.google.com/")


def interactive_mode(args):
    """Modo interactivo para analizar documentos."""
    print("\n🤖 Document Analyzer - Modo Interactivo")
    print("="*60)
    print("Comandos disponibles:")
    print("  /local <ruta>     - Analizar archivos locales")
    print("  /drive            - Analizar Google Drive")
    print("  /models           - Listar modelos disponibles")
    print("  /model <nombre>   - Cambiar modelo")
    print("  /help             - Mostrar esta ayuda")
    print("  /quit             - Salir")
    print("="*60)
    
    # Inicializar analizador
    try:
        analyzer = OpenRouterAnalyzer(model=args.model)
        print(f"\n✅ Usando modelo: {analyzer.model}")
    except ValueError as e:
        print(f"⚠️  {e}")
        analyzer = None
    
    local_service = LocalFileService()
    
    while True:
        try:
            command = input("\n> ").strip()
            
            if not command:
                continue
            
            if command.startswith('/quit') or command.startswith('/exit'):
                print("👋 ¡Hasta luego!")
                break
            
            elif command.startswith('/local'):
                parts = command.split(maxsplit=1)
                path = parts[1] if len(parts) > 1 else '.'
                
                print(f"\n📁 Escaneando: {path}")
                files = local_service.scan_directory(directory=path, max_files=10)
                
                if not files:
                    print("❌ No se encontraron archivos")
                    continue
                
                print(f"✅ Encontrados {len(files)} archivos:")
                for i, f in enumerate(files):
                    print(f"   {i+1}. {f['name']} ({format_file_size(f['size'])})")
                
                # Preguntar cuál analizar
                try:
                    selection = input("\nSelecciona número de archivo (o 'todos'): ").strip()
                    
                    if selection.lower() == 'todos':
                        selected_files = files
                    else:
                        idx = int(selection) - 1
                        selected_files = [files[idx]] if 0 <= idx < len(files) else []
                    
                    for file_info in selected_files:
                        print(f"\n📄 Analizando: {file_info['name']}")
                        
                        if analyzer:
                            content = local_service.read_file(file_info['path'])
                            result = analyzer.analyze_text(content[:10000])
                            
                            if result['success']:
                                print(f"\n{result['analysis']}")
                            else:
                                print(f"❌ Error: {result.get('error')}")
                
                except (ValueError, IndexError):
                    print("❌ Selección inválida")
            
            elif command.startswith('/drive'):
                print("\n🔗 Para usar Google Drive, necesitas:")
                print("   1. Configurar credenciales en Google Cloud Console")
                print("   2. Descargar credentials.json")
                print("   3. Ejecutar: python main.py --source drive --credentials-file credentials.json")
            
            elif command.startswith('/models'):
                if analyzer:
                    print("\n📋 Modelos disponibles:")
                    for model in analyzer.list_models():
                        print(f"   • {model}")
            
            elif command.startswith('/model'):
                parts = command.split(maxsplit=1)
                if len(parts) > 1 and analyzer:
                    analyzer.set_model(parts[1])
            
            elif command.startswith('/help'):
                print("\nComandos:")
                print("  /local <ruta>     - Analizar archivos locales")
                print("  /drive            - Analizar Google Drive")
                print("  /models           - Listar modelos disponibles")
                print("  /model <nombre>   - Cambiar modelo")
                print("  /help             - Mostrar esta ayuda")
                print("  /quit             - Salir")
            
            else:
                print("❌ Comando no reconocido. Usa /help para ver comandos disponibles.")
        
        except KeyboardInterrupt:
            print("\n👋 ¡Hasta luego!")
            break
        except EOFError:
            break


def main():
    parser = argparse.ArgumentParser(
        description='Document Analyzer - Analiza documentos con IA usando OpenRouter',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python main.py --source local --path ./documentos
  python main.py --source drive --query "reportes"
  python main.py --interactive
        """
    )
    
    # Fuente de datos
    parser.add_argument('--source', choices=['local', 'drive', 'interactive'],
                       default='local', help='Fuente de documentos')
    
    # Opciones para archivos locales
    parser.add_argument('--path', '-p', default='.', 
                       help='Ruta del directorio a analizar')
    parser.add_argument('--extensions', '-e',
                       help='Extensiones a incluir (ej: .txt,.py,.md)')
    parser.add_argument('--no-recursive', action='store_true',
                       help='No buscar recursivamente en subdirectorios')
    
    # Opciones para Google Drive
    parser.add_argument('--query', '-q',
                       help='Consulta de búsqueda para Google Drive')
    parser.add_argument('--credentials-file',
                       help='Ruta al archivo de credenciales de Google')
    
    # Opciones generales
    parser.add_argument('--max-files', type=int, default=20,
                       help='Máximo número de archivos a procesar')
    parser.add_argument('--max-content-length', type=int, default=50000,
                       help='Máxima longitud de contenido por archivo')
    parser.add_argument('--model', '-m', default='anthropic/claude-3.5-sonnet',
                       help='Modelo de OpenRouter a usar')
    parser.add_argument('--max-tokens', type=int, default=2000,
                       help='Máximo de tokens en la respuesta')
    parser.add_argument('--prompt',
                       help='Prompt personalizado para el análisis')
    parser.add_argument('--output-dir', '-o',
                       help='Directorio para guardar resultados')
    parser.add_argument('--output-file',
                       help='Archivo JSON para guardar resultados')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Mostrar análisis detallados')
    
    args = parser.parse_args()
    
    # Ejecutar según la fuente
    if args.source == 'interactive':
        interactive_mode(args)
    elif args.source == 'drive':
        analyze_google_drive(args)
    else:
        analyze_local_files(args)


if __name__ == '__main__':
    main()
