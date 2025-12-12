from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import base64
import zipfile
from io import BytesIO
import os

app = FastAPI()

class DecodeRequest(BaseModel):
    # base64 string that represents a ZIP file
    data: str


@app.post("/decode-logs")
async def decode_logs(request: DecodeRequest):
    """
    Takes a Base64-encoded ZIP file, extracts the log files,
    and returns JSON: { "log1": "...content...", "log2": "...content..." }
    """

    base64_data = request.data.strip()

    # Optional: fix padding if needed
    padding = len(base64_data) % 4
    if padding:
        base64_data += "=" * (4 - padding)

    # Step 1: decode base64
    try:
        decoded_bytes = base64.b64decode(base64_data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid Base64 data: {e}")

    # Step 2: treat decoded bytes as ZIP
    logs_dict = {}
    try:
        with zipfile.ZipFile(BytesIO(decoded_bytes)) as z:
            for filename in z.namelist():
                # skip directories inside ZIP
                if filename.endswith("/"):
                    continue

                with z.open(filename) as logfile:
                    content = logfile.read().decode("utf-8", errors="ignore")

                # key in JSON = file name without path & extension (log1, log2, etc.)
                base_name = os.path.basename(filename)         # e.g. logs/log1.txt
                key, _ = os.path.splitext(base_name)           # -> "log1"
                logs_dict[key] = content

    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Decoded data is not a valid ZIP file")

    if not logs_dict:
        raise HTTPException(status_code=400, detail="ZIP archive contained no files")

    # Step 3: return JSON
    return logs_dict
