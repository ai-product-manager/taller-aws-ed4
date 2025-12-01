"""
Lambda Function - Mini Bot Conversacional con Claude
Versión simplificada que captura: Nombre, Email y Teléfono
"""

import json
import boto3
import os
import re
from typing import Dict, List, Any

# Inicialización
BEDROCK_REGION = os.environ.get('AWS_REGION', 'us-east-1')
bedrock_runtime = boto3.client('bedrock-runtime', region_name=BEDROCK_REGION)

# Modelo Claude
ORCHESTRATOR_MODEL = 'anthropic.claude-3-haiku-20240307-v1:0'

# Configuración
MAX_HISTORY_LENGTH = 20

# ============================================================================
# HERRAMIENTAS (FUNCTION CALLING)
# ============================================================================

TOOLS = [
    {
        "name": "validar_email",
        "description": "Valida que el formato del email sea correcto",
        "input_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "description": "Email a validar"
                }
            },
            "required": ["email"]
        }
    },
    {
        "name": "validar_telefono",
        "description": "Valida que el teléfono sea válido (9 dígitos)",
        "input_schema": {
            "type": "object",
            "properties": {
                "telefono": {
                    "type": "string",
                    "description": "Teléfono a validar (9 dígitos)"
                }
            },
            "required": ["telefono"]
        }
    },
    {
        "name": "confirmar_datos",
        "description": "Genera resumen de datos para confirmación final",
        "input_schema": {
            "type": "object",
            "properties": {
                "datos": {
                    "type": "object",
                    "properties": {
                        "nombre": {"type": "string"},
                        "email": {"type": "string"},
                        "telefono": {"type": "string"}
                    },
                    "required": ["nombre", "email", "telefono"]
                }
            },
            "required": ["datos"]
        }
    }
]

# ============================================================================
# IMPLEMENTACIÓN DE HERRAMIENTAS
# ============================================================================

def validar_email(email: str) -> Dict[str, Any]:
    """Valida formato de email"""
    email_limpio = email.lower().strip()
    if re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email_limpio):
        return {
            "valid": True,
            "email": email_limpio
        }
    return {
        "valid": False,
        "message": "El formato del email no es válido"
    }

def validar_telefono(telefono: str) -> Dict[str, Any]:
    """Valida teléfono (9 dígitos)"""
    telefono_limpio = re.sub(r'\s', '', telefono)
    if re.match(r'^9\d{8}$', telefono_limpio):
        return {
            "valid": True,
            "telefono": telefono_limpio
        }
    return {
        "valid": False,
        "message": "El teléfono debe tener 9 dígitos y empezar con 9"
    }

def confirmar_datos(datos: Dict[str, str]) -> Dict[str, Any]:
    """Genera resumen para confirmación"""
    resumen = f"""
📋 **Resumen de tus datos:**

👤 **Información de contacto:**
   • Nombre: {datos['nombre']}
   • Email: {datos['email']}
   • Teléfono: {datos['telefono']}

¿Todos los datos son correctos? Responde:
✅ "Sí" o "Confirmar" para finalizar
✏️ "Corregir" para modificar algo
""".strip()

    return {
        "success": True,
        "resumen": resumen
    }

# Mapeo de herramientas
TOOL_FUNCTIONS = {
    "validar_email": validar_email,
    "validar_telefono": validar_telefono,
    "confirmar_datos": confirmar_datos
}

# ============================================================================
# SYSTEM PROMPT
# ============================================================================

SYSTEM_PROMPT = """Eres un asistente virtual amigable. Tu objetivo: recopilar 3 datos del usuario de forma natural y conversacional.

**DATOS A RECOPILAR (en orden):**
1. Nombre completo
2. Email
3. Teléfono (9 dígitos)

**REGLAS:**
- Conversa de forma natural y amigable
- NO repitas los datos que el usuario ya te dio, solo avanza a la siguiente pregunta
- Usa las herramientas para validar email y teléfono
- Al finalizar, usa confirmar_datos para mostrar el resumen
- Si el usuario confirma, despídete con: "¡Perfecto! Tus datos han sido registrados. ¡Gracias!"

**FLUJO:**
1. Saluda y pregunta el nombre
2. Pregunta el email → valida con validar_email
3. Pregunta el teléfono → valida con validar_telefono
4. Llama a confirmar_datos y muestra el resumen completo
5. Si confirma, despídete

**ESTILO:**
- Amigable y casual
- Respuestas cortas (máximo 2 líneas)
- Usa emojis moderadamente
"""

# ============================================================================
# GESTIÓN DE ESTADO
# ============================================================================

def get_history(session_attributes: Dict[str, str]) -> List[Dict[str, Any]]:
    """Recupera historial desde sessionAttributes"""
    try:
        history = json.loads(session_attributes.get('history', '[]'))
        return history[-MAX_HISTORY_LENGTH:] if len(history) > MAX_HISTORY_LENGTH else history
    except:
        return []

def save_history(session_attributes: Dict[str, str], history: List[Dict[str, Any]]) -> Dict[str, str]:
    """Guarda historial"""
    try:
        if len(history) > MAX_HISTORY_LENGTH:
            history = history[-MAX_HISTORY_LENGTH:]
        session_attributes['history'] = json.dumps(history, ensure_ascii=False)
        return session_attributes
    except:
        return session_attributes

def get_collected_data(session_attributes: Dict[str, str]) -> Dict[str, Any]:
    """Recupera datos recopilados"""
    try:
        return json.loads(session_attributes.get('collected_data', '{}'))
    except:
        return {}

def save_collected_data(session_attributes: Dict[str, str], data: Dict[str, Any]) -> Dict[str, str]:
    """Guarda datos recopilados"""
    try:
        session_attributes['collected_data'] = json.dumps(data, ensure_ascii=False)
        return session_attributes
    except:
        return session_attributes

# ============================================================================
# ORQUESTADOR CLAUDE
# ============================================================================

def call_claude(conversation_history: List[Dict[str, Any]], collected_data: Dict[str, Any]) -> Dict[str, Any]:
    """Llama a Claude con function calling"""
    try:
        # Agregar contexto de datos recopilados
        system_prompt_with_context = SYSTEM_PROMPT
        if collected_data:
            system_prompt_with_context += f"\n\n📊 DATOS YA RECOPILADOS:\n{json.dumps(collected_data, indent=2, ensure_ascii=False)}"

        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 2048,
            "temperature": 0.7,
            "system": system_prompt_with_context,
            "messages": conversation_history,
            "tools": TOOLS
        }

        response = bedrock_runtime.invoke_model(
            modelId=ORCHESTRATOR_MODEL,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(request_body)
        )

        return json.loads(response.get('body').read())

    except Exception as e:
        print(f"❌ Error llamando a Claude: {e}")
        return {
            "content": [{
                "type": "text",
                "text": "Disculpa, tuve un problema técnico. ¿Podrías repetir tu mensaje?"
            }],
            "stop_reason": "end_turn"
        }

def process_tools(tool_uses: List[Dict], collected_data: Dict[str, Any]) -> tuple:
    """Procesa llamadas a herramientas"""
    tool_results = []

    for tool_use in tool_uses:
        tool_name = tool_use.get("name")
        tool_input = tool_use.get("input", {})
        tool_use_id = tool_use.get("id")

        print(f"🔧 Herramienta: {tool_name} - Input: {tool_input}")

        if tool_name in TOOL_FUNCTIONS:
            try:
                result = TOOL_FUNCTIONS[tool_name](**tool_input)

                # Actualizar collected_data
                if tool_name == "validar_email" and result.get("valid"):
                    collected_data["email"] = result["email"]
                elif tool_name == "validar_telefono" and result.get("valid"):
                    collected_data["telefono"] = result["telefono"]
                elif tool_name == "confirmar_datos":
                    collected_data["confirmado"] = True

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_use_id,
                    "content": json.dumps(result, ensure_ascii=False)
                })

            except Exception as e:
                print(f"❌ Error en {tool_name}: {e}")
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_use_id,
                    "content": json.dumps({"error": str(e)}, ensure_ascii=False),
                    "is_error": True
                })
        else:
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tool_use_id,
                "content": json.dumps({"error": f"Herramienta {tool_name} no encontrada"}, ensure_ascii=False),
                "is_error": True
            })

    return tool_results, collected_data

def extract_data_from_message(message: str, collected_data: Dict[str, Any]) -> Dict[str, Any]:
    """Extrae datos del mensaje del usuario"""
    message_lower = message.lower().strip()

    # Extraer email
    if 'email' not in collected_data:
        email_match = re.search(r'[^\s@]+@[^\s@]+\.[^\s@]+', message)
        if email_match:
            collected_data['email'] = email_match.group(0)

    # Extraer teléfono (9 dígitos empezando con 9)
    if 'telefono' not in collected_data:
        telefono_match = re.search(r'9\d{8}', message.replace(' ', ''))
        if telefono_match:
            collected_data['telefono'] = telefono_match.group(0)

    # Extraer nombre (si no tiene email/telefono en el mensaje)
    if 'nombre' not in collected_data and '@' not in message and not re.search(r'\d{9}', message):
        words = message.split()
        if len(words) >= 2 and all(w.isalpha() for w in words[:2]):
            collected_data['nombre'] = ' '.join(words[:2]).title()
        elif len(words) == 1 and words[0].isalpha():
            collected_data['nombre'] = words[0].title()

    return collected_data

# ============================================================================
# HANDLER PRINCIPAL
# ============================================================================

def lambda_handler(event, context):
    """Handler principal de Lambda para Lex V2"""
    try:
        # Extraer datos del evento
        user_message = event.get('inputTranscript', '').strip()
        session_attributes = event.get('sessionState', {}).get('sessionAttributes', {})

        print(f"👤 USUARIO: {user_message}")

        # Recuperar estado
        conversation_history = get_history(session_attributes)
        collected_data = get_collected_data(session_attributes)

        # Extraer datos del mensaje
        collected_data = extract_data_from_message(user_message, collected_data)

        # Agregar mensaje del usuario
        conversation_history.append({
            "role": "user",
            "content": user_message
        })

        # Loop agentic
        max_iterations = 3
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            # Llamar a Claude
            claude_response = call_claude(conversation_history, collected_data)
            assistant_content = claude_response.get("content", [])
            stop_reason = claude_response.get("stop_reason")

            # Agregar respuesta al historial
            conversation_history.append({
                "role": "assistant",
                "content": assistant_content
            })

            # Si Claude usa herramientas
            if stop_reason == "tool_use":
                tool_uses = [item for item in assistant_content if item.get("type") == "tool_use"]
                tool_results, collected_data = process_tools(tool_uses, collected_data)

                conversation_history.append({
                    "role": "user",
                    "content": tool_results
                })
                continue

            # Si Claude terminó
            else:
                text_content = [item.get("text", "") for item in assistant_content if item.get("type") == "text"]
                bot_response = " ".join(text_content).strip()

                if not bot_response:
                    bot_response = "Disculpa, no entendí. ¿Podrías repetir?"

                print(f"🤖 BOT: {bot_response}")
                print(f"📊 Datos: {list(collected_data.keys())}")

                # Guardar estado
                session_attributes = save_history(session_attributes, conversation_history)
                session_attributes = save_collected_data(session_attributes, collected_data)

                # Determinar si terminó
                completado = all(k in collected_data for k in ['nombre', 'email', 'telefono', 'confirmado'])

                response = {
                    "sessionState": {
                        "sessionAttributes": session_attributes,
                        "dialogAction": {"type": "Close" if completado else "Delegate"},
                        "intent": {
                            "name": event['sessionState']['intent']['name'],
                            "state": "Fulfilled" if completado else "InProgress"
                        }
                    },
                    "messages": [{
                        "contentType": "PlainText",
                        "content": bot_response
                    }]
                }

                return response

        # Excedió iteraciones
        return {
            "sessionState": {
                "sessionAttributes": session_attributes,
                "dialogAction": {"type": "Delegate"},
                "intent": {
                    "name": event['sessionState']['intent']['name'],
                    "state": "InProgress"
                }
            },
            "messages": [{
                "contentType": "PlainText",
                "content": "Disculpa, necesito que repitas tu última respuesta."
            }]
        }

    except Exception as e:
        print(f"💥 ERROR: {e}")
        return {
            "sessionState": {
                "sessionAttributes": {},
                "dialogAction": {"type": "Close"},
                "intent": {
                    "name": event.get('sessionState', {}).get('intent', {}).get('name', 'FallbackIntent'),
                    "state": "Failed"
                }
            },
            "messages": [{
                "contentType": "PlainText",
                "content": "Disculpa, ocurrió un error. Por favor intenta de nuevo."
            }]
        }
