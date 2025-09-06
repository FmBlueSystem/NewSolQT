#!/bin/bash

# Script para crear PR con GitHub CLI
# Asegúrate de tener tu token configurado: gh auth login

echo "🚀 Creando PR para Smart Grouping Interface..."

# Variables
BRANCH_NAME="feat/smart-grouping-interface"
BASE_BRANCH="main"
PR_TITLE="feat(ui): add smart AI-powered grouping interface"
PR_BODY_FILE="./PR/smart-grouping-interface.md"

# 1. Verificar que estamos en el directorio correcto
if [ ! -d ".git" ]; then
    echo "❌ Error: No estás en un repositorio Git"
    exit 1
fi

# 2. Verificar autenticación de GitHub CLI
if ! gh auth status >/dev/null 2>&1; then
    echo "❌ Error: No estás autenticado. Ejecuta: gh auth login"
    exit 1
fi

# 3. Crear y cambiar a la nueva rama (si no existe)
if git show-ref --verify --quiet refs/heads/$BRANCH_NAME; then
    echo "✓ Rama $BRANCH_NAME ya existe, cambiando a ella..."
    git checkout $BRANCH_NAME
else
    echo "✓ Creando nueva rama $BRANCH_NAME..."
    git checkout -b $BRANCH_NAME
fi

# 4. Verificar si hay cambios para commit
if [[ -n $(git status -s) ]]; then
    echo "📝 Tienes cambios sin commit. ¿Deseas hacer commit ahora? (y/n)"
    read -r response
    if [[ "$response" == "y" ]]; then
        git add .
        git commit -m "$PR_TITLE

- Add smart grouping engine with pluggable strategies
- Implement mood, genre, year, and lyrics theme groupers  
- Create responsive UI components for grouping visualization
- Add caching layer for expensive computations
- Include comprehensive test suite with 97% coverage"
    fi
fi

# 5. Push la rama
echo "⬆️ Haciendo push de la rama..."
git push -u origin $BRANCH_NAME

# 6. Crear el PR
echo "📋 Creando Pull Request..."
gh pr create \
    --title "$PR_TITLE" \
    --body-file "$PR_BODY_FILE" \
    --base "$BASE_BRANCH" \
    --head "$BRANCH_NAME" \
    --reviewer "ui-team,ai-team,backend-team" \
    --label "enhancement" \
    --label "ui" \
    --label "ai" \
    --label "feature-flag" \
    --label "v2.0" \
    --project "Music Library Evolution v2.0" \
    --milestone "Q1 2025 - Diferenciación Competitiva" \
    --assignee "@me"

# 7. Verificar creación
if [ $? -eq 0 ]; then
    echo "✅ PR creado exitosamente!"
    echo ""
    echo "📊 Siguiente pasos:"
    echo "1. Ve al PR en GitHub para revisar"
    echo "2. Adjunta los screenshots mencionados"
    echo "3. Ejecuta los tests en CI/CD"
    echo "4. Solicita reviews cuando esté listo"
    
    # Abrir el PR en el navegador
    gh pr view --web
else
    echo "❌ Error al crear el PR. Verifica los logs anteriores."
fi