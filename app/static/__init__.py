from fastapi import HTTPException

def validate_image_extension(filename: str):
    allowed_extensions = {".jpg", ".jpeg", ".png", ".gif"}
    import os
    ext = os.path.splitext(filename)[1].lower()
    if ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Formato de imagen no permitido")
