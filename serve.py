"""Start the converter API locally.

    python serve.py

Then open http://127.0.0.1:8000/docs, or:
    curl -X POST http://127.0.0.1:8000/convert --data-binary @data/sample/adt_a01.hl7
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("h2f.api:app", host="127.0.0.1", port=8000, reload=False)
