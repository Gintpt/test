FROM python:3.12-slim

WORKDIR /app

# config/scoring.yaml ships inside the package (src/regression_selector/
# config/), so it is installed with the code -- no separate COPY, and no
# dependency on the source tree's directory layout at runtime.
COPY pyproject.toml ./
COPY src ./src

RUN pip install --no-cache-dir .

EXPOSE 8000
CMD ["uvicorn", "regression_selector.main:app", "--host", "0.0.0.0", "--port", "8000"]
