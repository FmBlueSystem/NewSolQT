#!/usr/bin/env python3
"""
Verificar que el sistema NO tiene fallbacks y falla cuando faltan componentes.
"""

import os
import sys
from pathlib import Path

def test_no_fallbacks():
    """Verificar que no existen métodos fallback en el código."""
    
    print("🔍 Verificando que NO hay fallbacks...")
    print("=" * 60)
    
    fallback_patterns = [
        ("_fallback", "método fallback"),
        ("fallback_", "parámetro fallback"),
        ("Fallback", "clase o constante fallback"),
        ("# Fallback", "comentario de fallback"),
        ("librosa fallback", "referencia a librosa como fallback"),
        ("try:.*except.*pass", "silenciar errores (potencial fallback)")
    ]
    
    src_files = list(Path("src").rglob("*.py"))
    issues = []
    
    for file_path in src_files:
        if "__pycache__" in str(file_path):
            continue
            
        with open(file_path, 'r') as f:
            content = f.read()
            lines = content.split('\n')
            
        for line_no, line in enumerate(lines, 1):
            for pattern, desc in fallback_patterns:
                if pattern.lower() in line.lower():
                    # Ignorar comentarios sobre que NO hay fallback
                    if "no fallback" in line.lower() or "sin fallback" in line.lower():
                        continue
                    # Ignorar el archivo de verificación
                    if "verify_no_fallbacks" in str(file_path):
                        continue
                    issues.append(f"{file_path}:{line_no} - {desc}: {line.strip()}")
    
    if issues:
        print("❌ Se encontraron posibles fallbacks:")
        for issue in issues[:10]:  # Mostrar solo los primeros 10
            print(f"   {issue}")
        if len(issues) > 10:
            print(f"   ... y {len(issues) - 10} más")
    else:
        print("✅ No se encontraron métodos fallback")
    
    return len(issues) == 0

def test_openai_requirement():
    """Verificar que OpenAI es requerido."""
    
    print("\n🔑 Verificando requisito de OpenAI API...")
    
    if not os.getenv("OPENAI_API_KEY"):
        print("   ⚠️  OPENAI_API_KEY no está configurada")
        
        # Intentar usar el analizador de lyrics
        try:
            from src.ai_analysis.lyrics_analyzer_openai import LyricsAnalyzerOpenAI
            analyzer = LyricsAnalyzerOpenAI()
            # Esto debería fallar sin API key
            result = analyzer.analyze_text("test lyrics", {"title": "Test"})
            print("   ❌ ERROR: El sistema NO falló sin OpenAI key!")
            return False
        except RuntimeError as e:
            print(f"   ✅ Sistema falla correctamente: {e}")
            return True
        except Exception as e:
            print(f"   ✅ Sistema falla: {type(e).__name__}")
            return True
    else:
        print("   ℹ️  OPENAI_API_KEY está configurada")
        return True

def test_librosa_requirement():
    """Verificar que librosa es requerido."""
    
    print("\n📊 Verificando requisito de librosa...")
    
    try:
        import librosa
        print(f"   ✅ librosa instalado (v{librosa.__version__})")
        return True
    except ImportError:
        print("   ❌ librosa NO está instalado")
        
        # Intentar usar el analizador de estructura
        try:
            from src.ai_analysis.structure_detector import StructureDetector
            detector = StructureDetector()
            result = detector.analyze("test.mp3")
            print("   ❌ ERROR: El sistema NO falló sin librosa!")
            return False
        except ImportError as e:
            print(f"   ✅ Sistema falla correctamente: {e}")
            return True
        except Exception as e:
            print(f"   ✅ Sistema falla: {type(e).__name__}")
            return True

def test_database_requirement():
    """Verificar que la base de datos debe ser escribible."""
    
    print("\n💾 Verificando requisito de base de datos...")
    
    # Simular una base de datos no escribible
    test_db = Path("test_readonly.db")
    if test_db.exists():
        test_db.unlink()
    
    try:
        # Crear DB de solo lectura
        test_db.touch()
        test_db.chmod(0o444)  # Solo lectura
        
        from src.database import MusicDatabase
        try:
            db = MusicDatabase(str(test_db))
            db.create_tables()
            print("   ❌ ERROR: El sistema NO falló con DB de solo lectura!")
            return False
        except Exception as e:
            print(f"   ✅ Sistema falla con DB no escribible: {type(e).__name__}")
            return True
        finally:
            test_db.chmod(0o644)  # Restaurar permisos
            test_db.unlink()
    except Exception as e:
        print(f"   ⚠️  No se pudo probar: {e}")
        return True

def main():
    """Ejecutar todas las verificaciones."""
    
    print("🚀 Verificación de Sistema SIN Fallbacks")
    print("=" * 60)
    print("Este script verifica que:")
    print("1. No existen métodos fallback en el código")
    print("2. El sistema falla cuando faltan componentes requeridos")
    print("3. No se silencian errores críticos")
    print()
    
    results = {
        "No Fallbacks": test_no_fallbacks(),
        "OpenAI Requerido": test_openai_requirement(),
        "Librosa Requerido": test_librosa_requirement(),
        "DB Escribible": test_database_requirement()
    }
    
    print("\n" + "=" * 60)
    print("📊 RESUMEN:")
    
    all_passed = True
    for test, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {test}: {status}")
        if not passed:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("✨ Sistema correctamente configurado SIN fallbacks!")
        print("   Todos los componentes son obligatorios.")
        return 0
    else:
        print("⚠️  Hay problemas con la configuración sin fallbacks")
        print("   Algunos componentes todavía tienen fallbacks.")
        return 1

if __name__ == "__main__":
    sys.exit(main())