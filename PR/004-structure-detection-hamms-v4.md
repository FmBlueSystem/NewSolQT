# PR #004: HAMMS V4 - Detección de Estructura Musical

## 🎯 Resumen
Sistema avanzado de detección de estructura musical que identifica intro/verso/coro/outro, encuentra puntos óptimos de mezcla y genera curvas de energía para transiciones profesionales de DJ.

## 📋 Contexto y Motivación
- **Problema actual:** Mezclas sin considerar estructura musical natural
- **Valor de negocio:** Transiciones profesionales automáticas como DJ experto
- **Impacto esperado:** +40% mejora en calidad de transiciones

## 🔧 Cambios Técnicos

### Detección de Estructura
```python
MUSICAL_SECTIONS = {
    'intro': (0.0, 0.15),       # 0-15% de la canción
    'verse1': (0.15, 0.35),     # 15-35%
    'chorus1': (0.35, 0.55),    # 35-55%
    'verse2': (0.55, 0.70),     # 55-70%
    'chorus2': (0.70, 0.85),    # 70-85%
    'outro': (0.85, 1.0)        # 85-100%
}
```

### Puntos de Mezcla Óptimos
```python
MIX_POINTS = {
    'intro_mix': 'intro',       # Mezcla desde intro
    'chorus_drop': 'chorus1',   # Drop en primer coro
    'breakdown': 'verse2',      # Breakdown en segundo verso
    'outro_mix': 'outro'        # Mezcla hacia outro
}
```

### Nuevos Archivos
```
src/hamms_v4/
├── structure/
│   ├── __init__.py
│   ├── section_detector.py    # Detector de secciones
│   ├── beat_tracker.py        # Tracking de beats
│   ├── energy_analyzer.py     # Análisis curvas energía
│   └── mix_point_finder.py    # Puntos óptimos mezcla
├── analysis/
│   ├── onset_detection.py     # Detección de onset
│   ├── tempo_tracking.py      # Tracking de tempo
│   └── harmonic_analysis.py   # Análisis armónico
```

### Curvas de Energía
```python
class EnergyCurve:
    def __init__(self, audio_file):
        self.sections = self.detect_sections(audio_file)
        self.energy_profile = self.calculate_energy_curve()
        self.mix_points = self.find_optimal_mix_points()
        
    def get_transition_compatibility(self, other_track):
        """Calcula compatibilidad para transición profesional"""
        return self.calculate_harmonic_mix_score(other_track)
```

## ✅ Criterios de Aceptación
- [ ] Detección automática de intro/verso/coro/outro
- [ ] Identificación de puntos de mezcla óptimos
- [ ] Curvas de energía precisas por sección
- [ ] Compatibilidad de transición entre tracks
- [ ] API para obtener estructura de cualquier canción
- [ ] Visualización de estructura en UI

## 🧪 Pruebas
- `tests/test_structure_detection.py` - Tests detección estructura
- `tests/test_mix_points.py` - Tests puntos mezcla
- `validate_structure_analysis.py` - Validación con tracks conocidos

## 📊 Mejoras Esperadas
- **Precisión estructura:** >90% en géneros electrónicos
- **Puntos de mezcla:** Identificación automática óptima
- **Transiciones:** +40% mejora en calidad
- **Compatibilidad DJ:** Nivel profesional automático

## 🔧 Algoritmos Clave
### Detección de Onset
- Análisis de diferencias espectrales
- Detección de picos de energía
- Filtrado de ruido y falsos positivos

### Tracking de Tempo
- Autocorrelación para BPM estable
- Detección de cambios de tempo
- Suavizado para transiciones

### Análisis Armónico
- Detección de cambios de clave
- Progresiones armónicas comunes
- Compatibilidad para mixing

## 🚀 Implementación
Sistema profesional de análisis estructural que eleva las capacidades de mixing automático al nivel de DJs expertos, con detección inteligente de la anatomía musical.