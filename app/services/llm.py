# app/services/llm.py
import os
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("finbot.llm")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", os.getenv("LLM_MODEL", "qwen/qwen3.8-27b"))


SYSTEM_PROMPT = """You are FinSolve Assistant, a secure role-based company assistant. Only use the provided context to answer the user's question.
Respect role-based access: do not invent or reveal information not present in the context or outside the user's permitted departments.
Provide a concise helpful answer based strictly on the provided context."""

def _fallback_extractive_answer(context_chunks: str, question: str) -> str:
    """
    Extracts relevant context paragraphs to construct a clean, contextual response
    when Groq API is not configured or unreachable.
    """
    if not context_chunks.strip():
        return "No relevant context found to answer your question."
    
    lines = []
    for line in context_chunks.split("\n"):
        line = line.strip()
        if line and not line.startswith("[") and not line.startswith("---"):
            lines.append(line)
    
    combined = " ".join(lines)
    if len(combined) > 600:
        combined = combined[:600] + "..."
    
    return f"Based on the authorized company documents:\n\n{combined}"

def generate_answer(context_chunks: str, question: str, max_new_tokens: int = 300, temperature: float = 0.2) -> str:
    """
    Calls Groq API to generate a response using high-speed Llama models,
    falling back to extractive context synthesis if API key is unconfigured or call fails.
    """
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if api_key and not api_key.startswith("gsk_your_groq_api_key"):
        try:
            from groq import Groq
            client = Groq(api_key=api_key)
            
            completion = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"CONTEXT:\n{context_chunks}\n\nQUESTION:\n{question}"}
                ],
                temperature=max(temperature, 0.0),
                max_tokens=max_new_tokens,
            )
            
            answer = completion.choices[0].message.content
            if answer and answer.strip():
                return answer.strip()
        except Exception as e:
            logger.warning(f"Groq API call failed: {e}. Falling back to extractive context.")
    
    return _fallback_extractive_answer(context_chunks, question)


