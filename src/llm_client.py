import os
from openai import OpenAI

class LLMClient:
    def __init__(self):
        self.base_url = os.getenv("LLM_BASE_URL", "http://127.0.0.1:8080/v1")
        self.api_key = os.getenv("LLM_API_KEY", "sk-no-key-required")
        self.model = os.getenv("LLM_MODEL", "local")
        self.client = OpenAI(base_url=self.base_url, api_key=self.api_key)

    def generate(self, prompt, system=None, temperature=0.2):
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            stream=False,
        )
        return resp.choices[0].message.content
