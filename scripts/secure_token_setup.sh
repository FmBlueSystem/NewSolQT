#!/bin/bash

# Secure Token Configuration Script
# This script safely configures your tokens without exposing them

set -e

echo "========================================="
echo "🔒 Secure Token Configuration"
echo "========================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Function to mask token display
mask_token() {
    local token=$1
    local length=${#token}
    if [ $length -gt 10 ]; then
        echo "${token:0:7}...${token: -4}"
    else
        echo "***hidden***"
    fi
}

# Check if .env exists
if [ ! -f .env ]; then
    cp .env.example .env
    echo -e "${GREEN}✓ Created .env from template${NC}"
fi

echo -e "${YELLOW}This script will help you configure tokens securely${NC}"
echo ""
echo "Instructions:"
echo "1. Have your new GitHub token ready"
echo "2. Have your new OpenAI API key ready"
echo "3. Paste them when prompted (input will be hidden)"
echo ""

# GitHub Token
echo -e "${YELLOW}GitHub Token Configuration${NC}"
echo "Create at: https://github.com/settings/tokens/new"
echo "Required scopes: repo, workflow (optional)"
echo ""
echo -n "Enter your NEW GitHub token (input hidden): "
read -s GITHUB_TOKEN
echo ""

if [ ! -z "$GITHUB_TOKEN" ]; then
    # Validate GitHub token
    response=$(curl -s -H "Authorization: token $GITHUB_TOKEN" https://api.github.com/user 2>/dev/null)
    
    if echo "$response" | grep -q "login"; then
        username=$(echo "$response" | grep -oP '"login":\s*"\K[^"]+' 2>/dev/null || echo "user")
        echo -e "${GREEN}✓ GitHub token valid for: $username${NC}"
        echo -e "  Token: $(mask_token "$GITHUB_TOKEN")"
        
        # Update .env
        sed -i.bak "s|GITHUB_TOKEN=.*|GITHUB_TOKEN=$GITHUB_TOKEN|" .env
    else
        echo -e "${RED}✗ Invalid GitHub token${NC}"
        exit 1
    fi
else
    echo -e "${YELLOW}⚠ Skipping GitHub token${NC}"
fi

echo ""

# OpenAI API Key
echo -e "${YELLOW}OpenAI API Key Configuration${NC}"
echo "Get from: https://platform.openai.com/api-keys"
echo ""
echo -n "Enter your NEW OpenAI API key (input hidden): "
read -s OPENAI_KEY
echo ""

if [ ! -z "$OPENAI_KEY" ]; then
    # Basic validation (check format)
    if [[ $OPENAI_KEY == sk-* ]]; then
        echo -e "${GREEN}✓ OpenAI key format valid${NC}"
        echo -e "  Key: $(mask_token "$OPENAI_KEY")"
        
        # Update .env
        sed -i.bak "s|OPENAI_API_KEY=.*|OPENAI_API_KEY=$OPENAI_KEY|" .env
    else
        echo -e "${RED}✗ Invalid OpenAI key format${NC}"
        exit 1
    fi
else
    echo -e "${YELLOW}⚠ Skipping OpenAI key${NC}"
fi

# Remove backup file
rm -f .env.bak

echo ""
echo "========================================="
echo "✅ Configuration Complete!"
echo "========================================="
echo ""
echo "Tokens have been securely saved to .env"
echo "This file is git-ignored and won't be committed"
echo ""

# Test git push capability
if [ ! -z "$GITHUB_TOKEN" ]; then
    echo "Testing GitHub connection..."
    if git ls-remote &>/dev/null; then
        echo -e "${GREEN}✓ GitHub connection successful${NC}"
        echo ""
        echo "You can now push your changes with:"
        echo "  git push origin main"
    else
        echo -e "${YELLOW}⚠ Could not verify GitHub connection${NC}"
    fi
fi

echo ""
echo "Security reminders:"
echo "  • Never share your .env file"
echo "  • Never commit tokens to git"
echo "  • Rotate tokens regularly"
echo ""