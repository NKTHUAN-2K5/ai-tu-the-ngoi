import os
from dotenv import load_dotenv

load_dotenv()

try:
    import google.generativeai as genai
except Exception as e:
    print("ERROR: could not import google.generativeai:", e)
    raise

api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY_OVERRIDE") or ""
if not api_key:
    print("WARNING: GEMINI_API_KEY not set in environment or .env; trying hardcoded config in config.py if present.")

try:
    genai.configure(api_key=api_key)
except Exception as e:
    print("ERROR: genai.configure failed:", e)

model_name = os.getenv("GEMINI_MODEL") or "models/gemini-2.5-flash"
print("Using model:", model_name)

try:
    gm = genai.GenerativeModel(model_name)
    resp = gm.generate_content("Xin chào! Hãy giới thiệu về Gemini API.")
    # Try several ways to print text
    if hasattr(resp, 'text') and resp.text:
        print(resp.text)
    elif isinstance(resp, str):
        print(resp)
    elif isinstance(resp, dict):
        print(resp)
    else:
        print("Response object:", resp)
except Exception as e:
    print("ERROR calling model.generate_content:", e)
    # try module-level fallback
    for fn in ("generate_text", "generate", "predict", "text"):
        if hasattr(genai, fn):
            try:
                print(f"Trying module-level function: {fn}")
                func = getattr(genai, fn)
                res = func(model=model_name, prompt="Xin chào! Hãy giới thiệu về Gemini API.")
                print("Result:", res)
                break
            except Exception as e2:
                print(f"  fallback {fn} failed:", e2)
                continue
