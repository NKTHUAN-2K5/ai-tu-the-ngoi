#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Small helper to (1) load API key from .env, env vars, or config, (2) try the installed
python client to list models, and (3) fall back to a REST call to list models.
Run: python test_gemini_env.py
"""
import os
import json
from dotenv import load_dotenv

load_dotenv()

# Accept several possible env var names
api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GENAI_API_KEY") or os.getenv("GENAI_KEY")
print("Detected env keys (showing masked):")
print("  GEMINI_API_KEY ->", (os.getenv('GEMINI_API_KEY')[:8] + '...') if os.getenv('GEMINI_API_KEY') else None)
print("  GENAI_API_KEY  ->", (os.getenv('GENAI_API_KEY')[:8] + '...') if os.getenv('GENAI_API_KEY') else None)
print("Resolved API key used ->", (api_key[:12] + '...') if api_key else None)

if not api_key:
    print("\nNo API key found. Create a .env file with GEMINI_API_KEY=your_key or set the env var and try again.")
    raise SystemExit(1)

# Try using google.generativeai python library if available
try:
    import google.generativeai as genai  # type: ignore
    print("\ngoogle.generativeai imported. Configuring client...")
    try:
        genai.configure(api_key=api_key)
    except Exception as e:
        print('Warning: configure() raised:', e)

    # Try common list models calls
    try:
        if hasattr(genai, 'list_models'):
            print('\nCalling genai.list_models()...')
            res = genai.list_models()
            print('OK — genai.list_models() response:')
            try:
                # genai.list_models() may return a generator; iterate it if so
                if hasattr(res, '__iter__') and not isinstance(res, (dict, list, str)):
                    for idx, m in enumerate(res):
                        print(f"\n--- model #{idx+1} ---")
                        try:
                            print(json.dumps(m, indent=2, ensure_ascii=False))
                        except Exception:
                            print(m)
                else:
                    print(json.dumps(res, indent=2, ensure_ascii=False))
            except Exception:
                print(res)
        elif hasattr(genai, 'Models') and hasattr(genai.Models, 'list'):
            print('\nCalling genai.Models.list()...')
            res = genai.Models.list()
            print('OK — genai.Models.list() response:')
            try:
                print(json.dumps(res, indent=2, ensure_ascii=False))
            except Exception:
                print(res)
        else:
            print('\ngoogle.generativeai present but no list_models()/Models.list(). dir(genai):')
            print(dir(genai))
    except Exception as e:
        print('Error calling client list models:', e)
        raise

except Exception as client_exc:
    print('\nCould not use google.generativeai client: ', client_exc)
    # Fall back to REST call
    try:
        import requests
    except Exception as e:
        print('requests not installed:', e)
        raise SystemExit(1)

    print('\nFALLBACK: calling REST endpoint to list models')
    url = 'https://generativelanguage.googleapis.com/v1/models'
    try:
        resp = requests.get(url, params={'key': api_key}, timeout=15)
        print('HTTP status code:', resp.status_code)
        try:
            j = resp.json()
            print('Response JSON:')
            print(json.dumps(j, indent=2, ensure_ascii=False))
        except Exception:
            print('Response text:\n', resp.text)
    except Exception as e:
        print('REST request failed:', e)

print('\nDone.')
