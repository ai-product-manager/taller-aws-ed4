# 🤖 Mini Bot Conversacional con Claude (AWS Bedrock)

**Versión simplificada de chatbot que captura 3 datos del usuario usando Claude como orquestador**

---

## 📋 Descripción

Este es un bot conversacional **minimalista** implementado con:
- **AWS Lambda** (función serverless)
- **Amazon Lex V2** (interfaz conversacional)
- **Amazon Bedrock** (Claude 3 Haiku como motor de IA)

El bot captura únicamente **3 datos** del usuario de forma natural:
1. **Nombre completo**
2. **Email** (validado)
3. **Teléfono** (9 dígitos, formato peruano)

---

## 🏗️ Arquitectura

```
Usuario → Amazon Lex V2 → AWS Lambda → Amazon Bedrock (Claude)
                            ↓
                    Herramientas Python
                    (validaciones)
```

### Componentes principales:

1. **Amazon Lex V2**: Recibe mensajes del usuario
2. **AWS Lambda**: Orquesta la conversación
3. **Claude 3 Haiku**: Toma decisiones y decide cuándo usar herramientas
4. **Function Calling**: Claude llama a funciones Python para validar datos

---

## 🛠️ Herramientas Disponibles

Claude tiene acceso a 3 herramientas mediante **function calling**:

### 1. `validar_email(email)`
- **Propósito**: Valida formato de email
- **Entrada**: Email del usuario
- **Salida**: `{"valid": true/false, "email": "..."}`
- **Regex**: `^[^\s@]+@[^\s@]+\.[^\s@]+$`

### 2. `validar_telefono(telefono)`
- **Propósito**: Valida teléfono peruano (9 dígitos)
- **Entrada**: Número de teléfono
- **Salida**: `{"valid": true/false, "telefono": "..."}`
- **Regex**: `^9\d{8}$` (debe empezar con 9)

### 3. `confirmar_datos(datos)`
- **Propósito**: Genera resumen final para confirmación
- **Entrada**: Diccionario con nombre, email, teléfono
- **Salida**: Resumen formateado con emojis

---

## 🔄 Flujo de Conversación

```
┌─────────────────────────────────────────────────────────────┐
│ 1. USUARIO: "Hola"                                          │
│    BOT: "¡Hola! Soy tu asistente. ¿Cuál es tu nombre?"     │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. USUARIO: "Juan Pérez"                                    │
│    → collected_data['nombre'] = "Juan Pérez"               │
│    BOT: "Perfecto Juan. ¿Cuál es tu email?"                │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. USUARIO: "juan@gmail.com"                                │
│    → Claude llama: validar_email("juan@gmail.com")         │
│    → collected_data['email'] = "juan@gmail.com"            │
│    BOT: "Genial. ¿Cuál es tu teléfono?"                    │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 4. USUARIO: "987654321"                                     │
│    → Claude llama: validar_telefono("987654321")           │
│    → collected_data['telefono'] = "987654321"              │
│    → Claude llama: confirmar_datos({...})                  │
│    BOT: "📋 Resumen de tus datos:                          │
│         • Nombre: Juan Pérez                                │
│         • Email: juan@gmail.com                             │
│         • Teléfono: 987654321                               │
│         ¿Correcto?"                                         │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ 5. USUARIO: "Sí"                                            │
│    → collected_data['confirmado'] = True                   │
│    BOT: "¡Perfecto! Tus datos han sido registrados.        │
│         ¡Gracias!"                                          │
│    → Estado del intent: "Fulfilled" (fin de conversación)  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🧠 System Prompt

El comportamiento de Claude está guiado por el **SYSTEM_PROMPT**:

```python
"""
Eres un asistente virtual amigable.
Objetivo: recopilar 3 datos (nombre, email, teléfono)

REGLAS:
- Conversa naturalmente
- NO repitas datos ya proporcionados
- Usa herramientas para validar
- Al finalizar, muestra resumen

FLUJO:
1. Saluda y pide nombre
2. Pide email → validar
3. Pide teléfono → validar
4. Confirmar datos → despedida
"""
```

---

## 📊 Gestión de Estado

### Session Attributes (Amazon Lex)

Los datos se almacenan en `sessionAttributes` de Lex:

```json
{
  "history": "[{\"role\":\"user\",\"content\":\"Hola\"}...]",
  "collected_data": "{\"nombre\":\"Juan\",\"email\":\"juan@gmail.com\"}"
}
```

### Estructura de `collected_data`

```python
{
    "nombre": "Juan Pérez",
    "email": "juan@gmail.com",
    "telefono": "987654321",
    "confirmado": True  # Se activa al confirmar
}
```

---

## 🔁 Loop Agentic (Agentic Workflow)

Claude puede ejecutar **múltiples acciones** en un solo turno:

```python
max_iterations = 3

while iteration < max_iterations:
    # 1. Llamar a Claude
    claude_response = call_claude(conversation_history, collected_data)

    # 2. Si Claude quiere usar herramientas (stop_reason = "tool_use")
    if stop_reason == "tool_use":
        tool_results = process_tools(tool_uses)
        conversation_history.append(tool_results)
        continue  # Claude procesa los resultados

    # 3. Si Claude terminó (stop_reason = "end_turn")
    else:
        bot_response = extract_text(assistant_content)
        return response_to_lex(bot_response)
```

**Ejemplo de ejecución:**

```
Turno 1:
  Usuario: "Mi email es juan@gmail.com y mi teléfono es 987654321"

  Iteración 1:
    → Claude llama: validar_email("juan@gmail.com")
    → Resultado: {"valid": true, "email": "juan@gmail.com"}

  Iteración 2:
    → Claude llama: validar_telefono("987654321")
    → Resultado: {"valid": true, "telefono": "987654321"}

  Iteración 3:
    → Claude genera respuesta final: "Perfecto, tengo tu email y teléfono"
    → FIN (stop_reason = "end_turn")
```

---

## 🔍 Extracción Automática de Datos

Antes de que Claude analice el mensaje, se ejecuta **extracción automática con regex**:

```python
def extract_data_from_message(message, collected_data):
    # Email: buscar patrón @
    if 'email' not in collected_data:
        email_match = re.search(r'[^\s@]+@[^\s@]+\.[^\s@]+', message)
        if email_match:
            collected_data['email'] = email_match.group(0)

    # Teléfono: 9 dígitos empezando con 9
    if 'telefono' not in collected_data:
        telefono_match = re.search(r'9\d{8}', message.replace(' ', ''))
        if telefono_match:
            collected_data['telefono'] = telefono_match.group(0)

    # Nombre: si no hay @ ni 9 dígitos, asumir que es nombre
    if 'nombre' not in collected_data:
        words = message.split()
        if len(words) >= 2 and all(w.isalpha() for w in words[:2]):
            collected_data['nombre'] = ' '.join(words[:2]).title()

    return collected_data
```

**Beneficios:**
- **Acelera la conversación** (Claude recibe datos pre-procesados)
- **Reduce llamadas** a Claude (menos tokens)
- **Backup robusto** si Claude no extrae algo

---

## 📦 Estructura del Código

```
lambda_mini.py (300 líneas)
│
├── Inicialización
│   ├── Cliente Bedrock
│   └── Modelo Claude (Haiku)
│
├── Herramientas (TOOLS)
│   ├── validar_email()
│   ├── validar_telefono()
│   └── confirmar_datos()
│
├── System Prompt (SYSTEM_PROMPT)
│   └── Instrucciones para Claude
│
├── Gestión de Estado
│   ├── get_history() / save_history()
│   └── get_collected_data() / save_collected_data()
│
├── Orquestador Claude
│   ├── call_claude() → Bedrock API
│   ├── process_tools() → Ejecuta herramientas
│   └── extract_data_from_message() → Regex
│
└── Handler Principal
    └── lambda_handler() → Lex V2
```

---

## 🚀 Deployment

### Requisitos

```
Python 3.9+
boto3
```

### Variables de Entorno

```bash
AWS_REGION=us-east-1  # Región de Bedrock
```

### Permisos IAM

La función Lambda necesita:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel"
      ],
      "Resource": [
        "arn:aws:bedrock:*::foundation-model/anthropic.claude-3-haiku-20240307-v1:0"
      ]
    }
  ]
}
```

### Configuración de Lex V2

1. **Bot**: Crear bot en Lex V2
2. **Intent**: Crear intent (ej: `CapturarDatos`)
3. **Code Hook**: Configurar ambos hooks:
   - ✅ **DialogCodeHook**: Activado
   - ✅ **FulfillmentCodeHook**: Activado
4. **Lambda**: Vincular función Lambda

---

## 🎯 Casos de Uso

### ✅ Conversación Normal

```
Usuario: Hola
Bot: ¡Hola! ¿Cuál es tu nombre?

Usuario: María López
Bot: Perfecto María. ¿Cuál es tu email?

Usuario: maria@empresa.com
Bot: Genial. ¿Y tu teléfono?

Usuario: 912345678
Bot: 📋 Resumen:
     • Nombre: María López
     • Email: maria@empresa.com
     • Teléfono: 912345678
     ¿Correcto?

Usuario: Sí
Bot: ¡Perfecto! Tus datos han sido registrados. ¡Gracias!
```

### ✅ Usuario da todo de una vez

```
Usuario: Hola, soy Carlos Ruiz, mi email es carlos@mail.com y mi teléfono es 998765432
Bot: Perfecto Carlos, tengo tus datos. Déjame confirmar:
     📋 Resumen:
     • Nombre: Carlos Ruiz
     • Email: carlos@mail.com
     • Teléfono: 998765432
     ¿Todo correcto?
```

### ❌ Validación de Email Inválido

```
Usuario: Mi email es juan@@gmail
Bot: El formato del email no es válido. ¿Podrías proporcionarlo nuevamente?

Usuario: juan@gmail.com
Bot: Perfecto. ¿Cuál es tu teléfono?
```

### ❌ Validación de Teléfono Inválido

```
Usuario: 12345678
Bot: El teléfono debe tener 9 dígitos y empezar con 9. Inténtalo de nuevo.

Usuario: 987654321
Bot: Excelente. Déjame confirmar tus datos...
```

---

## 🔧 Personalización

### Cambiar los datos a capturar

**En SYSTEM_PROMPT:**
```python
SYSTEM_PROMPT = """
**DATOS A RECOPILAR:**
1. Nombre
2. Email
3. Edad  # ← Cambiar aquí
"""
```

**En confirmar_datos():**
```python
def confirmar_datos(datos):
    resumen = f"""
    • Nombre: {datos['nombre']}
    • Email: {datos['email']}
    • Edad: {datos['edad']}  # ← Agregar aquí
    """
```

### Cambiar modelo de Claude

```python
# Más rápido y barato (actual)
ORCHESTRATOR_MODEL = 'anthropic.claude-3-haiku-20240307-v1:0'

# Más capaz pero más caro
ORCHESTRATOR_MODEL = 'anthropic.claude-3-5-sonnet-20240620-v1:0'
```

### Cambiar estilo de conversación

Modificar `SYSTEM_PROMPT`:

```python
# Estilo formal
"""Eres un asistente profesional. Use lenguaje formal y cortés."""

# Estilo casual
"""Eres un amigo cercano. Habla de forma relajada y usa emojis."""

# Estilo técnico
"""Eres un asistente técnico. Sé preciso y conciso."""
```

---

## 📊 Métricas y Logs

### Logs en CloudWatch

```python
print(f"👤 USUARIO: {user_message}")
print(f"🤖 BOT: {bot_response}")
print(f"📊 Datos: {list(collected_data.keys())}")
print(f"🔧 Herramienta: {tool_name} - Input: {tool_input}")
```

### Ejemplo de logs:

```
👤 USUARIO: Hola, soy Ana
📊 Datos: ['nombre']
🤖 BOT: ¡Hola Ana! ¿Cuál es tu email?

👤 USUARIO: ana@mail.com
🔧 Herramienta: validar_email - Input: {'email': 'ana@mail.com'}
📊 Datos: ['nombre', 'email']
🤖 BOT: Perfecto. ¿Y tu teléfono?

👤 USUARIO: 987654321
🔧 Herramienta: validar_telefono - Input: {'telefono': '987654321'}
🔧 Herramienta: confirmar_datos - Input: {'datos': {...}}
📊 Datos: ['nombre', 'email', 'telefono', 'confirmado']
🤖 BOT: 📋 Resumen de tus datos...
```

---

## ⚠️ Limitaciones

1. **Historial limitado**: Solo guarda últimos 20 mensajes
2. **Sin persistencia**: Datos solo en memoria de sesión de Lex
3. **Sin integración**: No guarda en base de datos
4. **Validación básica**: Solo formato (no verifica si email existe)
5. **Sin autenticación**: No valida identidad del usuario
6. **Región fija**: Debe tener acceso a Bedrock en us-east-1

---

## 🆚 Comparación con Versión Completa

| Aspecto | Versión Mini | Versión Completa |
|---------|--------------|------------------|
| **Líneas de código** | ~300 | ~2,230 |
| **Datos capturados** | 3 (nombre, email, tel) | 14 (datos personales, vehículo, financiamiento, local) |
| **Herramientas** | 3 | 7 |
| **Integraciones** | Ninguna | Google Sheets, Oracle CRM |
| **Validaciones** | Formato básico | DNI, RUC, CE, Pasaporte |
| **Consentimiento** | No | Sí (GDPR compliance) |
| **Catálogo** | No | Sí (vehículos desde Sheets) |
| **Métricas** | No | Sí (CloudWatch) |
| **Throttling handling** | No | Sí (retry con backoff) |
| **Fuzzy matching** | No | Sí (marcas/modelos) |

---

## 💡 Próximos Pasos

### Mejoras sugeridas:

1. **Persistencia**: Guardar en DynamoDB
   ```python
   dynamodb.put_item(
       TableName='usuarios',
       Item={'email': email, 'nombre': nombre, ...}
   )
   ```

2. **Notificaciones**: Enviar email con SES
   ```python
   ses.send_email(
       Source='bot@empresa.com',
       Destination={'ToAddresses': [email]},
       Message={...}
   )
   ```

3. **Métricas**: Registrar en CloudWatch
   ```python
   cloudwatch.put_metric_data(
       Namespace='BotMetrics',
       MetricData=[{
           'MetricName': 'RegistrosCompletados',
           'Value': 1
       }]
   )
   ```

4. **Multi-idioma**: Detectar idioma con Amazon Comprehend

5. **Análisis de sentimiento**: Evaluar satisfacción del usuario

---

## 📚 Recursos

- [AWS Bedrock - Claude Models](https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html)
- [Anthropic - Function Calling](https://docs.anthropic.com/claude/docs/functions-external-tools)
- [Amazon Lex V2 - Lambda Integration](https://docs.aws.amazon.com/lexv2/latest/dg/lambda.html)
- [AWS Lambda - Python](https://docs.aws.amazon.com/lambda/latest/dg/lambda-python.html)

---

## 📝 Licencia

Código de ejemplo educativo - Libre uso y modificación

---

## 🤝 Contribuciones

¿Ideas para mejorar este mini bot? ¡Compártelas!

---

**Creado con ❤️ usando AWS + Claude**
