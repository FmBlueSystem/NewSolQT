# Sistema de Análisis y Reparación Modular para Aplicaciones

## 🎯 Objetivo

Este sistema está diseñado para analizar y reparar aplicaciones grandes de manera incremental, evitando la fatiga de Claude CLI al dividir el trabajo en sesiones cortas y enfocadas.

## 🚀 Instalación

1. **Requisitos previos:**
   ```bash
   # Instalar Claude CLI
   npm install -g @anthropic-ai/claude-cli
   
   # Instalar dependencias de Python
   pip install pyyaml
   ```

2. **Configurar el proyecto:**
   ```bash
   # Clonar o crear la estructura de archivos
   cd "/Users/freddymolina/Desktop/New MAP"
   
   # Los archivos ya están configurados:
   # - orchestrator.py
   # - prompts/analyzer.md
   # - prompts/fixer.md
   # - .claude-cli-config.yaml
   ```

3. **Configurar Claude CLI:**
   ```bash
   claude-cli auth login
   ```

## 📖 Uso Básico

### Análisis inicial completo:
```bash
python orchestrator.py /ruta/a/tu/aplicacion
```

### Continuar desde donde quedaste:
```bash
python orchestrator.py /ruta/a/tu/aplicacion --resume
```

### Analizar solo un módulo:
```bash
python orchestrator.py /ruta/a/tu/aplicacion --only authentication
```

### Generar solo el reporte final:
```bash
python orchestrator.py /ruta/a/tu/aplicacion --report
```

## 📊 Estructura de Salida

```
analysis/
├── app-structure.md      # Mapa de la aplicación
├── modules.json          # Lista de módulos detectados
├── progress.json         # Progreso actual
├── reports/              # Reportes por módulo
│   ├── auth.md
│   ├── auth.json
│   └── ...
├── fixes/                # Logs de correcciones
│   └── auth_20240101_120000.log
└── FINAL_REPORT_*.md     # Reporte consolidado
```

## 🔧 Personalización

### Modificar detección de módulos:
Edita la función `detect_modules_automatically()` en `orchestrator.py`

### Ajustar límites de análisis:
Modifica `.claude-cli-config.yaml`:
- `max_context_size`: Tokens por análisis
- `pause_between_calls`: Tiempo entre llamadas
- `max_issues_per_module`: Issues antes de parar

### Agregar nuevos tipos de archivo:
En `.claude-cli-config.yaml`, actualiza `focus_patterns`

## 🎯 Mejores Prácticas

1. **Para aplicaciones muy grandes (>10,000 líneas):**
   - Ejecuta primero con `--only` en módulos críticos
   - Usa checkpoints frecuentes (cada 5 módulos)
   - Considera ejecutar en horarios de baja actividad

2. **Para maximizar efectividad:**
   - Revisa manualmente módulos marcados como "needs_deep_review"
   - Valida fixes en módulos críticos antes de continuar
   - Mantén backups antes de aplicar correcciones

3. **Para optimizar rendimiento:**
   - Ajusta `pause_between_calls` según límites de tu API
   - Reduce `max_context_size` si encuentras timeouts
   - Excluye archivos grandes o generados

## 🐛 Solución de Problemas

### "Claude CLI se agota/timeout frecuente"
- Reduce `max_context_size` en config
- Aumenta `pause_between_calls`
- Divide módulos grandes manualmente

### "No detecta todos los módulos"
- Revisa `focus_patterns` en config
- Ajusta `detect_modules_automatically()`
- Crea `modules.json` manualmente

### "Las correcciones rompen el código"
- Reduce `max_fixes_per_session`
- Activa `rollback_on_test_failure`
- Revisa manualmente fixes críticos

## 📈 Monitoreo

Ver progreso en tiempo real:
```bash
tail -f analysis/orchestrator.log
```

Ver estado actual:
```bash
cat analysis/progress.json | python -m json.tool
```

## 🤝 Contribuciones

Para mejorar el sistema:
1. Agrega nuevos patrones de detección
2. Mejora los prompts en `prompts/`
3. Extiende el orquestador con nuevas funciones

## 📄 Licencia

MIT - Úsalo libremente en tus proyectos