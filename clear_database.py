#!/usr/bin/env python3
"""
Script para limpiar completamente la base de datos,
dejando las tablas vacías pero manteniendo la estructura.
"""

import sqlite3
from pathlib import Path

def clear_database():
    """Limpia todas las tablas de la base de datos"""
    
    db_path = Path("music_library.db")
    
    if not db_path.exists():
        print("❌ No se encontró la base de datos music_library.db")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Obtener todas las tablas
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        print("🗑️  Limpiando base de datos...")
        print("=" * 60)
        
        # Limpiar cada tabla
        for table in tables:
            table_name = table[0]
            if table_name != 'sqlite_sequence':  # No tocar tablas del sistema
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor.fetchone()[0]
                
                if count > 0:
                    cursor.execute(f"DELETE FROM {table_name}")
                    print(f"   ✓ Limpiada tabla '{table_name}' ({count} registros eliminados)")
                else:
                    print(f"   • Tabla '{table_name}' ya estaba vacía")
        
        # Resetear contadores de autoincremento
        cursor.execute("DELETE FROM sqlite_sequence WHERE name IN (SELECT name FROM sqlite_master WHERE type='table')")
        
        # Confirmar cambios primero
        conn.commit()
        conn.close()
        
        # VACUUM debe ejecutarse en una conexión separada
        conn2 = sqlite3.connect(db_path)
        conn2.execute("VACUUM")
        conn2.close()
        
        print("=" * 60)
        print("✅ Base de datos limpiada exitosamente")
        print("   • Todas las tablas están vacías")
        print("   • La estructura se mantiene intacta")
        print("   • Contadores reiniciados")
        
    except Exception as e:
        print(f"❌ Error al limpiar la base de datos: {e}")

if __name__ == "__main__":
    response = input("⚠️  ¿Estás seguro de que quieres borrar TODOS los datos? (s/n): ")
    if response.lower() == 's':
        clear_database()
    else:
        print("Operación cancelada")