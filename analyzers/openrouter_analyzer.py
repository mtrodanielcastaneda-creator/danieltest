"""
Analizador de documentos usando la API de OpenRouter.
Permite analizar contenido de documentos con modelos de IA.
"""

import os
import json
import requests
from typing import List, Dict, Optional, Union
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()


class OpenRouterAnalyzer:
    """Analizador de documentos usando OpenRouter API."""
    
    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    
    # Modelos disponibles en OpenRouter
    AVAILABLE_MODELS = [
        "anthropic/claude-3.5-sonnet",
        "anthropic/claude-3-opus",
        "openai/gpt-4-turbo",
        "openai/gpt-4o",
        "google/gemini-pro-1.5",
        "meta-llama/llama-3-70b-instruct",
        "mistralai/mistral-large",
    ]
    
    def __init__(self, api_key: str = None, model: str = None):
        """
        Inicializa el analizador de OpenRouter.
        
        Args:
            api_key: API key de OpenRouter. Si es None, busca en OPENROUTER_API_KEY.
            model: Modelo a usar. Si es None, usa el modelo por defecto.
        """
        self.api_key = api_key or os.getenv('OPENROUTER_API_KEY')
        self.model = model or os.getenv('OPENROUTER_MODEL', 'anthropic/claude-3.5-sonnet')
        
        if not self.api_key:
            raise ValueError(
                "API key de OpenRouter no proporcionada. "
                "Configura OPENROUTER_API_KEY en tu archivo .env o pásala como parámetro."
            )
        
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/tu-usuario/document-analyzer",
            "X-Title": "Document Analyzer"
        }
    
    def analyze_text(self, 
                    text: str, 
                    prompt: str = None,
                    max_tokens: int = 2000,
                    temperature: float = 0.7) -> Dict:
        """
        Analiza un texto usando IA.
        
        Args:
            text: Texto a analizar.
            prompt: Prompt personalizado para el análisis.
            max_tokens: Máximo número de tokens en la respuesta.
            temperature: Temperatura para la generación (0.0 a 1.0).
        
        Returns:
            Diccionario con el análisis y metadata.
        """
        if not prompt:
            prompt = """Analiza el siguiente documento y proporciona:
1. Un resumen ejecutivo (2-3 párrafos)
2. Los puntos clave o temas principales
3. Conclusiones o insights relevantes
4. Cualquier acción recomendada basada en el contenido

Sé conciso pero completo en tu análisis."""
        
        messages = [
            {"role": "system", "content": "Eres un asistente experto en análisis de documentos. Proporciona análisis detallados y útiles."},
            {"role": "user", "content": f"{prompt}\n\n--- DOCUMENTO ---\n\n{text}"}
        ]
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        
        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self.headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code != 200:
                error_msg = f"Error en API: {response.status_code} - {response.text}"
                return {
                    "success": False,
                    "error": error_msg,
                    "analysis": None
                }
            
            result = response.json()
            
            return {
                "success": True,
                "analysis": result["choices"][0]["message"]["content"],
                "model": result.get("model", self.model),
                "usage": result.get("usage", {}),
                "metadata": {
                    "input_length": len(text),
                    "output_length": len(result["choices"][0]["message"]["content"])
                }
            }
        
        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error": "Timeout: La solicitud tardó demasiado",
                "analysis": None
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "analysis": None
            }
    
    def analyze_multiple_documents(self,
                                  documents: List[Dict[str, str]],
                                  prompt: str = None,
                                  batch_size: int = 5) -> List[Dict]:
        """
        Analiza múltiples documentos.
        
        Args:
            documents: Lista de diccionarios {'name': nombre, 'content': contenido}.
            prompt: Prompt personalizado.
            batch_size: Número de documentos a procesar en paralelo.
        
        Returns:
            Lista de resultados de análisis.
        """
        results = []
        
        for i, doc in enumerate(documents):
            print(f"Analizando documento {i+1}/{len(documents)}: {doc.get('name', 'Unknown')}")
            
            result = self.analyze_text(
                text=doc.get('content', ''),
                prompt=prompt
            )
            
            result['document_name'] = doc.get('name', 'Unknown')
            result['document_path'] = doc.get('path', None)
            results.append(result)
        
        return results
    
    def compare_documents(self,
                         documents: List[Dict[str, str]],
                         comparison_criteria: str = None) -> Dict:
        """
        Compara múltiples documentos entre sí.
        
        Args:
            documents: Lista de documentos a comparar.
            comparison_criteria: Criterios específicos para la comparación.
        
        Returns:
            Análisis comparativo de los documentos.
        """
        if len(documents) < 2:
            return {
                "success": False,
                "error": "Se necesitan al menos 2 documentos para comparar"
            }
        
        # Construir el contenido combinado
        combined_content = ""
        for i, doc in enumerate(documents):
            combined_content += f"\n\n=== DOCUMENTO {i+1}: {doc.get('name', 'Unknown')} ===\n"
            combined_content += doc.get('content', '')[:5000]  # Limitar longitud
        
        if not comparison_criteria:
            comparison_criteria = """Compara estos documentos y proporciona:
1. Temas comunes y diferencias principales
2. Patrones o tendencias observadas
3. Contradicciones o inconsistencias (si las hay)
4. Síntesis integrada del conocimiento"""
        
        return self.analyze_text(
            text=combined_content,
            prompt=f"{comparison_criteria}\n\nRealiza un análisis comparativo exhaustivo."
        )
    
    def extract_information(self,
                           text: str,
                           extraction_type: str = "key_points") -> Dict:
        """
        Extrae información específica de un documento.
        
        Args:
            text: Texto del documento.
            extraction_type: Tipo de extracción (key_points, entities, dates, actions, etc.)
        
        Returns:
            Información extraída.
        """
        prompts = {
            "key_points": "Extrae los puntos clave más importantes del documento en formato de lista.",
            "entities": "Identifica y lista todas las entidades mencionadas (personas, organizaciones, lugares).",
            "dates": "Extrae todas las fechas y eventos temporales mencionados.",
            "actions": "Lista todas las acciones, tareas o compromisos mencionados.",
            "questions": "Genera preguntas importantes que surgen del contenido del documento.",
            "summary": "Proporciona un resumen ejecutivo de máximo 150 palabras."
        }
        
        prompt = prompts.get(extraction_type, prompts["key_points"])
        return self.analyze_text(text=text, prompt=prompt, max_tokens=1000)
    
    def chat_with_document(self,
                          text: str,
                          question: str,
                          conversation_history: List[Dict] = None) -> Dict:
        """
        Permite hacer preguntas específicas sobre un documento.
        
        Args:
            text: Contenido del documento.
            question: Pregunta específica sobre el documento.
            conversation_history: Historial de conversación para contexto.
        
        Returns:
            Respuesta a la pregunta.
        """
        messages = [
            {"role": "system", "content": "Eres un asistente experto que responde preguntas basándose ÚNICAMENTE en el documento proporcionado. Si la información no está en el documento, indícalo claramente."},
            {"role": "user", "content": f"Basándote en el siguiente documento:\n\n--- DOCUMENTO ---\n{text}\n\n--- FIN DEL DOCUMENTO ---\n\nResponde a esta pregunta: {question}"}
        ]
        
        if conversation_history:
            messages.extend(conversation_history[-5:])  # Últimas 5 interacciones
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 1500,
            "temperature": 0.5  # Más determinista para respuestas precisas
        }
        
        try:
            response = requests.post(
                self.OPENROUTER_API_URL,
                headers=self.headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code != 200:
                return {
                    "success": False,
                    "error": f"Error en API: {response.status_code}",
                    "answer": None
                }
            
            result = response.json()
            answer = result["choices"][0]["message"]["content"]
            
            return {
                "success": True,
                "answer": answer,
                "question": question,
                "model": result.get("model", self.model)
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "answer": None
            }
    
    def list_models(self) -> List[str]:
        """
        Retorna la lista de modelos disponibles.
        
        Returns:
            Lista de nombres de modelos.
        """
        return self.AVAILABLE_MODELS.copy()
    
    def set_model(self, model: str):
        """
        Cambia el modelo a usar.
        
        Args:
            model: Nombre del modelo.
        """
        if model in self.AVAILABLE_MODELS:
            self.model = model
            print(f"Modelo cambiado a: {model}")
        else:
            print(f"Modelo '{model}' no está en la lista predefinida, pero puede ser válido en OpenRouter.")
            self.model = model
