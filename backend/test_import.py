import traceback
try:
    from app.main import app
    print("Import successful.")
except Exception as e:
    print("IMPORT FAILED")
    traceback.print_exc()
