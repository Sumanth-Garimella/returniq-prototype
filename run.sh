#!/bin/bash
echo "🔄 Starting ReturnIQ prototype..."
cd "$(dirname "$0")"

if [ ! -f ".env" ] && [ -n "$ANTHROPIC_API_KEY" ]; then
    echo "✅ Using ANTHROPIC_API_KEY from environment"
elif [ -f ".env" ]; then
    export $(cat .env | xargs)
    echo "✅ Loaded .env"
else
    echo "⚠️  No ANTHROPIC_API_KEY found. Copy .env.example to .env and add your key."
    exit 1
fi

pip3 install -r requirements.txt -q
python3 -m streamlit run app.py --server.port 8501 --server.headless false
