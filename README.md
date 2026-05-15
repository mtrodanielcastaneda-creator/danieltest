# Document Analyzer Application

Aplicación que permite leer y analizar documentos desde Google Drive o desde tu PC usando la API de OpenRouter.

## Características

- **Google Drive Integration**: Lee documentos directamente desde tu Google Drive
- **Local File Support**: Analiza archivos desde tu computadora
- **OpenRouter AI**: Utiliza modelos de IA para analizar el contenido
- **GitHub Integration**: Opcionalmente sincroniza resultados con GitHub

## Requisitos

- Python 3.8+
- Cuenta en OpenRouter (https://openrouter.ai/)
- (Opcional) Cuenta de Google con acceso a Google Drive API
- (Opcional) Cuenta de GitHub

## Instalación

```bash
pip install -r requirements.txt
```

## Configuración

1. Crea un archivo `.env` con tus credenciales:

```
OPENROUTER_API_KEY=tu_api_key_aqui
GOOGLE_CREDENTIALS_FILE=credentials.json
GITHUB_TOKEN=tu_token_aqui (opcional)
```

2. Para Google Drive:
   - Ve a https://console.cloud.google.com/
   - Crea un proyecto y habilita Google Drive API
   - Descarga las credenciales como `credentials.json`

## Uso

```bash
# Analizar archivos locales
python main.py --source local --path ./documentos

# Analizar Google Drive
python main.py --source drive --query "reportes"

# Interfaz interactiva
python main.py --interactive
```

## Estructura del Proyecto

- `main.py`: Punto de entrada principal
- `services/`: Servicios para diferentes fuentes de datos
- `analyzers/`: Lógica de análisis con OpenRouter
- `utils/`: Utilidades varias
