import logging
from typing import List, Optional, Dict, Any
import base64
import config

logger = logging.getLogger(__name__)


class LLMError(Exception):
    pass


class LLMRouter:
    def __init__(self):
        self.providers = self._init_providers()

    def _init_providers(self) -> Dict[str, Any]:
        providers = {}

        if config.OLLAMA_CLOUD_API_KEY:
            providers["ollamacloud"] = {
                "key": config.OLLAMA_CLOUD_API_KEY,
                "fn": self._call_ollama_cloud
            }

        if config.GEMINI_API_KEY:
            providers["gemini"] = {
                "key": config.GEMINI_API_KEY,
                "fn": self._call_gemini
            }

        if config.NVIDIA_NIM_API_KEY:
            providers["nim"] = {
                "key": config.NVIDIA_NIM_API_KEY,
                "fn": self._call_nim
            }

        if config.ANTHROPIC_API_KEY:
            providers["anthropic"] = {
                "key": config.ANTHROPIC_API_KEY,
                "fn": self._call_anthropic
            }

        if not providers:
            raise ValueError("No LLM providers configured")

        return providers

    def get_response(self, content: str, system_prompt: str,
                     images: Optional[List[str]] = None) -> str:
        images = images or []
        last_error = None

        for model_name in config.PREFERRED_MODELS:
            if model_name not in self.providers:
                logger.warning(f"Provider {model_name} not configured, skipping")
                continue

            provider = self.providers[model_name]
            try:
                logger.info(f"Trying {model_name}")
                response = provider["fn"](content, system_prompt, images)
                logger.info(f"{model_name} succeeded")
                return response
            except Exception as e:
                logger.warning(f"{model_name} failed: {e}")
                last_error = e
                continue

        raise LLMError(f"All providers failed. Last error: {last_error}")

    def _call_gemini(self, content: str, system_prompt: str, images: List[str]) -> str:
        from google import genai
        from google.genai.types import Content, GenerateContentConfig, Part

        client = genai.Client(api_key=config.GEMINI_API_KEY)
        full_content = f"{system_prompt}\n\n{content}"

        content_parts = [Part.from_text(text=full_content)]
        for img_b64 in images:
            content_parts.append(
                Part.from_bytes(data=base64.b64decode(img_b64), mime_type="image/jpeg")
            )

        last_error = None
        for model_name in config.GEMINI_MODELS:
            try:
                logger.info(f"Trying Gemini model: {model_name}")
                response = client.models.generate_content(
                    model=model_name,
                    contents=[Content(role="user", parts=content_parts)],
                    config=GenerateContentConfig(system_instruction=system_prompt),
                )
                if response.text:
                    return response.text
                raise LLMError(f"Gemini model {model_name} returned empty response")
            except Exception as e:
                last_error = e
                logger.warning(f"Gemini model {model_name} failed: {e}")

        raise LLMError(f"All Gemini models failed. Last error: {last_error}")

    def _call_anthropic(self, content: str, system_prompt: str, images: List[str]) -> str:
        import anthropic
        client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

        if images:
            content_parts = []
            for i, img_b64 in enumerate(images):
                content_parts.append({
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": img_b64
                    }
                })
            content_parts.append({
                "type": "text",
                "text": content
            })
            message = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=config.MAX_TOKENS,
                system=system_prompt,
                content=content_parts
            )
        else:
            message = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=config.MAX_TOKENS,
                system=system_prompt,
                content=content
            )

        return message.content[0].text

    def _call_ollama_cloud(self, content: str, system_prompt: str, images: List[str]) -> str:
        import openai

        client = openai.OpenAI(
            base_url=getattr(config, "OLLAMA_CLOUD_BASE_URL", "https://ollama.com/v1"),
            api_key=config.OLLAMA_CLOUD_API_KEY
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": content}
        ]

        if images:
            messages[1]["content"] = [
                {"type": "text", "text": content},
                *[{"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img}"}} for img in images]
            ]

        response = client.chat.completions.create(
            model=config.OLLAMA_CLOUD_MODEL,
            messages=messages,
            max_tokens=config.MAX_TOKENS,
            temperature=config.TEMPERATURE
        )

        return response.choices[0].message.content

    def _call_nim(self, content: str, system_prompt: str, images: List[str]) -> str:
        import openai

        client = openai.OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=config.NVIDIA_NIM_API_KEY
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": content}
        ]

        if images:
            messages[1]["content"] = [
                {"type": "text", "text": content},
                *[{"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img}"}} for img in images]
            ]

        last_error = None
        for model_name in config.NIM_MODELS:
            try:
                logger.info(f"Trying NIM model: {model_name}")
                response = client.chat.completions.create(
                    model=model_name,
                    messages=messages,
                    max_tokens=config.MAX_TOKENS,
                    temperature=config.TEMPERATURE
                )
                return response.choices[0].message.content
            except Exception as e:
                last_error = e
                logger.warning(f"NIM model {model_name} failed: {e}")

        raise LLMError(f"All NIM models failed. Last error: {last_error}")


if __name__ == "__main__":
    router = LLMRouter()
    try:
        resp = router.get_response("Hello, say hello back in one word", "You are a helpful assistant.")
        print(resp)
    except Exception as e:
        print(f"Error: {e}")
