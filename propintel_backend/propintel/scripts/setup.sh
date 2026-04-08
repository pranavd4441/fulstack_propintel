#!/usr/bin/env bash
# =============================================================================
# PropIntel — project bootstrap script
# Run once after cloning: bash scripts/setup.sh
# =============================================================================
set -euo pipefail

echo "=== PropIntel Setup ==="

# 1. Python version check
PYTHON=$(command -v python3 || command -v python)
PYVER=$($PYTHON --version 2>&1)
echo "Python: $PYVER"

# 2. Virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON -m venv .venv
fi
source .venv/bin/activate
echo "Virtual environment: activated"

# 3. Install dependencies
echo "Installing requirements..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "Requirements installed."

# 4. Environment file
if [ ! -f ".env" ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "  ⚠  Edit .env and set SECRET_KEY, DB_* before running the server."
else
    echo ".env already exists — skipping."
fi

# 5. Logs directory
mkdir -p logs
echo "Logs directory: ready"

# 6. Database migrations
echo "Running migrations..."
python manage.py migrate --run-syncdb 2>/dev/null || python manage.py migrate
echo "Migrations complete."

# 7. Create superuser (interactive, optional)
read -rp "Create a superuser now? (y/n) " CREATE_SU
if [[ "$CREATE_SU" == "y" ]]; then
    python manage.py createsuperuser
fi

echo ""
echo "=== Setup complete ==="
echo "Start the dev server:  python manage.py runserver"
echo "Run tests:             pytest"
echo "API entry point:       POST http://localhost:8000/api/v1/process/"
