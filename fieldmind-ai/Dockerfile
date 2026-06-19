FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

COPY requirements.txt requirements-optional.txt ./
RUN pip install -r requirements.txt
# Uncomment to bake in the OR-Tools / scikit-learn / Claude upgrades:
# RUN pip install -r requirements-optional.txt

COPY app ./app
COPY web ./web
COPY tests ./tests

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
