import os
from typing import List, Dict
# agents/llm.py (top of file)
# Disable telemetry for Chroma for this process
os.environ.setdefault("CHROMADB_ALLOW_TELEMETRY", "false")
os.environ.setdefault("CHROMA_TELEMETRY_DISABLED", "1")

# rest of file follows...

def build_messages(system_prompt: str, user_prompt: str) -> List[Dict[str, str]]:
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": user_prompt},
    ]

def call_llm(messages, model: str, temperature: float = 0.2, max_tokens: int = 400) -> str:
    """
    Call LLM API. Supports both Groq and Gemini.
    Set LLM_PROVIDER environment variable to 'gemini' or 'groq' (default: groq)
    """
    provider = os.environ.get("LLM_PROVIDER", "groq").lower()
    
    if provider == "gemini":
        return _call_gemini(messages, model, temperature, max_tokens)
    else:
        return _call_groq(messages, model, temperature, max_tokens)

def _call_groq(messages, model: str, temperature: float, max_tokens: int) -> str:
    """Call Groq API"""
    from groq import Groq
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY not set in environment.")
    client = Groq(api_key=api_key)
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return (resp.choices[0].message.content or "").strip()

def _call_gemini(messages, model: str, temperature: float, max_tokens: int) -> str:
    """Call Gemini API"""
    import google.generativeai as genai
    
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set in environment.")
    
    genai.configure(api_key=api_key)
    
    # Map common model names to Gemini models
    model_mapping = {
        "llama-3.1-8b-instant": "gemini-1.5-flash",
        "llama3-70b-8192": "gemini-1.5-pro",
        "gemini-flash": "gemini-1.5-flash",
        "gemini-pro": "gemini-1.5-pro",
    }
    gemini_model = model_mapping.get(model, "gemini-1.5-flash")
    
    # Combine system and user messages for Gemini
    # Gemini doesn't have separate system role, so we prepend it to user message
    combined_prompt = ""
    for msg in messages:
        if msg["role"] == "system":
            combined_prompt = msg["content"] + "\n\n"
        elif msg["role"] == "user":
            combined_prompt += msg["content"]
    
    # Create Gemini model
    model_instance = genai.GenerativeModel(
        model_name=gemini_model,
        generation_config={
            "temperature": temperature,
            "max_output_tokens": max_tokens,
        }
    )
    
    # Generate response
    response = model_instance.generate_content(combined_prompt)
    return response.text.strip()
