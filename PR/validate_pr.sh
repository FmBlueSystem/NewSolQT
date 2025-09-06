#!/bin/bash

# Validaciones locales antes de crear el PR
echo "🔍 Ejecutando validaciones pre-PR..."
echo "=================================="

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Contadores
ERRORS=0
WARNINGS=0

# 1. Verificar branch actual
echo -e "${YELLOW}1. Verificando branch...${NC}"
CURRENT_BRANCH=$(git branch --show-current)
if [[ "$CURRENT_BRANCH" != "feat/smart-grouping-interface" ]]; then
    echo -e "${RED}❌ No estás en la rama correcta${NC}"
    echo "   Rama actual: $CURRENT_BRANCH"
    echo "   Ejecuta: git checkout -b feat/smart-grouping-interface"
    ((ERRORS++))
else
    echo -e "${GREEN}✓ Branch correcto: $CURRENT_BRANCH${NC}"
fi

# 2. Verificar archivos modificados
echo -e "\n${YELLOW}2. Archivos modificados:${NC}"
git diff --stat
MODIFIED_COUNT=$(git diff --name-only | wc -l)
if [ $MODIFIED_COUNT -eq 0 ]; then
    echo -e "${YELLOW}⚠️  No hay archivos modificados${NC}"
    ((WARNINGS++))
else
    echo -e "${GREEN}✓ $MODIFIED_COUNT archivos modificados${NC}"
fi

# 3. Ejecutar linter
echo -e "\n${YELLOW}3. Ejecutando linter...${NC}"
if command -v flake8 &> /dev/null; then
    flake8 src/ --count --select=E9,F63,F7,F82 --show-source --statistics 2>/dev/null
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Linter pasó sin errores críticos${NC}"
    else
        echo -e "${RED}❌ Errores de linting encontrados${NC}"
        ((ERRORS++))
    fi
else
    echo -e "${YELLOW}⚠️  flake8 no instalado - saltando${NC}"
    ((WARNINGS++))
fi

# 4. Verificar tests
echo -e "\n${YELLOW}4. Ejecutando tests...${NC}"
if [ -f "pytest.ini" ] || [ -d "tests" ]; then
    # Ejecutar solo tests rápidos para validación
    python -m pytest tests/test_grouping*.py -q --tb=no 2>/dev/null
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Tests básicos pasaron${NC}"
    else
        echo -e "${RED}❌ Algunos tests fallaron${NC}"
        ((ERRORS++))
    fi
else
    echo -e "${YELLOW}⚠️  No se encontraron tests${NC}"
    ((WARNINGS++))
fi

# 5. Verificar secretos
echo -e "\n${YELLOW}5. Buscando posibles secretos...${NC}"
# Buscar patterns comunes de secretos
SECRET_PATTERNS=(
    "password.*=.*['\"].*['\"]"
    "api[_-]?key.*=.*['\"].*['\"]"
    "token.*=.*['\"].*['\"]"
    "secret.*=.*['\"].*['\"]"
)

SECRETS_FOUND=0
for pattern in "${SECRET_PATTERNS[@]}"; do
    if git diff --cached | grep -iE "$pattern" > /dev/null 2>&1; then
        SECRETS_FOUND=1
        break
    fi
done

if [ $SECRETS_FOUND -eq 1 ]; then
    echo -e "${RED}❌ Posibles secretos detectados en el código${NC}"
    ((ERRORS++))
else
    echo -e "${GREEN}✓ No se detectaron secretos${NC}"
fi

# 6. Verificar tamaño del PR
echo -e "\n${YELLOW}6. Verificando tamaño del PR...${NC}"
LINES_CHANGED=$(git diff --shortstat | awk '{print $4 + $6}')
if [ -z "$LINES_CHANGED" ]; then
    LINES_CHANGED=0
fi

if [ $LINES_CHANGED -gt 1000 ]; then
    echo -e "${YELLOW}⚠️  PR muy grande: $LINES_CHANGED líneas cambiadas${NC}"
    echo "   Considera dividir en PRs más pequeños"
    ((WARNINGS++))
else
    echo -e "${GREEN}✓ Tamaño razonable: $LINES_CHANGED líneas${NC}"
fi

# 7. Verificar documentación
echo -e "\n${YELLOW}7. Verificando documentación...${NC}"
if [ -f "README.md" ]; then
    if git diff README.md | grep -q "+"; then
        echo -e "${GREEN}✓ README.md actualizado${NC}"
    else
        echo -e "${YELLOW}⚠️  README.md no actualizado${NC}"
        ((WARNINGS++))
    fi
fi

# 8. Verificar configuración
echo -e "\n${YELLOW}8. Verificando archivos de configuración...${NC}"
if [ -f ".env.example" ]; then
    if [ -f ".env" ]; then
        # Verificar que .env no se está commiteando
        if git diff --cached --name-only | grep -q "^\.env$"; then
            echo -e "${RED}❌ .env está staged para commit!${NC}"
            echo "   Ejecuta: git reset .env"
            ((ERRORS++))
        else
            echo -e "${GREEN}✓ .env no será commiteado${NC}"
        fi
    fi
fi

# Resumen
echo -e "\n=================================="
echo -e "${YELLOW}📊 RESUMEN DE VALIDACIÓN${NC}"
echo -e "=================================="

if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo -e "${GREEN}✅ Todo perfecto! Listo para crear el PR${NC}"
    echo -e "\nEjecuta: ${GREEN}./PR/create_pr.sh${NC}"
elif [ $ERRORS -eq 0 ]; then
    echo -e "${YELLOW}⚠️  $WARNINGS advertencias encontradas${NC}"
    echo -e "Puedes proceder, pero revisa las advertencias"
    echo -e "\nEjecuta: ${YELLOW}./PR/create_pr.sh${NC}"
else
    echo -e "${RED}❌ $ERRORS errores y $WARNINGS advertencias encontradas${NC}"
    echo -e "Corrige los errores antes de crear el PR"
fi

# Sugerencias adicionales
echo -e "\n${YELLOW}💡 Comandos útiles:${NC}"
echo "• Ver diff completo:     git diff"
echo "• Agregar archivos:      git add ."
echo "• Commit con mensaje:    git commit -m 'feat(ui): add smart grouping'"
echo "• Ejecutar tests full:   pytest tests/ -v --cov"
echo "• Verificar GitHub CLI:  gh auth status"

exit $ERRORS