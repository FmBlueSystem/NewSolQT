# PR #003: HAMMS V4 - Integración LLM (Claude)

## 🎯 Resumen
Integración de modelos de lenguaje grande (LLM) con Claude/OpenAI para análisis semántico de las dimensiones 13-15, incluyendo análisis de sentimiento lírico, cache Redis inteligente y monitoreo de costos.

## 📋 Contexto y Motivación
- **Problema actual:** Análisis semántico limitado sin comprensión de contexto
- **Valor de negocio:** Análisis musical inteligente con comprensión humana
- **Impacto esperado:** 90% reducción en costos LLM con cache inteligente

## 🔧 Cambios Técnicos

### Integración LLM
```python
# Proveedores soportados
LLM_PROVIDERS = {
    'claude': 'anthropic',      # Recomendado
    'openai': 'openai',         # Alternativo
    'local': 'ollama'           # Modo offline
}
```

### Cache Redis Inteligente
```python
CACHE_STRATEGY = {
    'ttl': 86400 * 7,           # 7 días
    'max_size': '512MB',         # Límite memoria
    'hit_ratio_target': 0.95,   # 95% hit rate
    'cost_threshold': 0.001      # $0.001 por análisis
}
```

### Nuevos Archivos
```
src/hamms_v4/
├── llm_integration/
│   ├── __init__.py
│   ├── claude_analyzer.py     # Integración Claude
│   ├── openai_analyzer.py     # Integración OpenAI
│   ├── cache_manager.py       # Cache Redis
│   ├── cost_monitor.py        # Monitoreo costos
│   └── prompt_templates.py    # Templates de prompts
├── semantic/
│   ├── sentiment_analyzer.py  # Análisis sentimiento
│   ├── structure_analyzer.py  # Análisis estructural
│   └── cultural_analyzer.py   # Análisis cultural
```

### Prompts Optimizados
```python
LYRIC_SENTIMENT_PROMPT = """
Analiza el sentimiento de estas letras musicales:
{lyrics}

Devuelve un valor entre -1.0 (muy negativo) y 1.0 (muy positivo).
Considera: emociones, energía, mensaje general.
Responde solo con el número decimal.
"""
```

## ✅ Criterios de Aceptación
- [ ] Integración Claude/OpenAI funcional
- [ ] Cache Redis con >95% hit rate
- [ ] Costos <$0.001 por análisis (con cache)
- [ ] Fallback a análisis básico si LLM falla
- [ ] Monitoreo de costos en tiempo real
- [ ] Rate limiting para evitar sobrecostos

## 🧪 Pruebas
- `tests/test_llm_integration.py` - Tests integración LLM
- `tests/test_cache_performance.py` - Performance del cache
- `test_cost_monitoring.py` - Tests monitoreo costos

## 📊 Performance y Costos
- **Con cache (95% hit):** <$0.001 por análisis
- **Sin cache:** ~$0.02 por análisis
- **Ahorro:** 90% reducción en costos
- **Latencia con cache:** <10ms
- **Latencia sin cache:** 200-500ms

## 🚀 Implementación
Sistema inteligente que combina la potencia de LLMs con cache agresivo para análisis semántico musical profesional a costo mínimo.