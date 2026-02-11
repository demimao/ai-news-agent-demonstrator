docker run -d --name ${LLM_CONTAINER} \
    --network ${DOCKER_NETWORK} \
    -p ${LLM_PORT}:${LLM_PORT} \
    -v "${LLM_PATH}:/app" \
    --restart unless-stopped \
    -e PYTHONPATH=/app/src:/app \
    -e CUDA_VISIBLE_DEVICES="" \
    -e OLLAMA_BASE_URL="http://localhost:11434" \
    -e OLLAMA_MODEL="${OLLAMA_MODEL}" \
    -e NLTK_DATA=/app/data/nltk_data \
    python:3.10-slim \
    bash -c "
        apt-get update && apt-get install -y gcc g++ socat && \
        socat TCP-LISTEN:11434,fork,bind=127.0.0.1 TCP:${OLLAMA_CONTAINER}:11434 & \
        cd /app && \
        echo 'Installing packages...' && \
        pip install --quiet --break-system-packages -r /app/requirements.txt && \
        echo 'Downloading NLTK data...' && \
        python -c \"import nltk; nltk.download('stopwords'); nltk.download('punkt'); print('NLTK data ready')\" && \
        echo 'Starting FastAPI server...' && \
        exec python -m uvicorn src.api.main:app --host 0.0.0.0 --port ${LLM_PORT} --log-level info
    "