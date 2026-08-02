
import json
import time
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.ai_channel import AiChannel
from app.models.ai_model import AiModel


class AIClient:
    def __init__(self, db: Session = None):
        self.db = db
        self.retry_count = getattr(settings, "AI_RETRY_COUNT", 2)
        self.retry_delay = getattr(settings, "AI_RETRY_DELAY", 3)

    def _get_db(self) -> Session:
        return self.db or SessionLocal()

    def _resolve_model(self, model_id: Optional[str]) -> Optional[AiModel]:
        db = self._get_db()
        try:
            if model_id:
                model = db.query(AiModel).filter(
                    AiModel.model_id == model_id,
                    AiModel.is_active == True
                ).first()
                if not model:
                    try:
                        model = db.query(AiModel).filter(
                            AiModel.id == int(model_id),
                            AiModel.is_active == True
                        ).first()
                    except (ValueError, TypeError):
                        app_logger.warning(f"Model ID '{model_id}' is not a valid integer and no matching model_id found")
                        return None
                return model

            model = db.query(AiModel).filter(
                AiModel.is_default == True,
                AiModel.is_active == True
            ).first()
            if not model:
                model = db.query(AiModel).filter(AiModel.is_active == True).first()
            return model
        except Exception as e:
            app_logger.error(f"Resolve model failed: {e}")
            return None

    def _get_keys(self, channel: AiChannel) -> List[str]:
        keys = [k.strip() for k in channel.api_key.split(",") if k.strip()]
        if not keys:
            raise ValueError("No API key configured")
        return keys

    def _create_openai_client(self, channel: AiChannel, key_index: int = 0):
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError("openai library is required")

        keys = self._get_keys(channel)
        api_key = keys[key_index % len(keys)]
        return OpenAI(base_url=channel.base_url, api_key=api_key)

    def _call_with_retry(
        self,
        model: AiModel,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
        response_format: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        channel = model.channel
        if not channel:
            raise ValueError("Model has no associated channel")

        keys = self._get_keys(channel)
        last_error = None

        for attempt in range(min(self.retry_count + 1, len(keys))):
            try:
                client = self._create_openai_client(channel, key_index=attempt)
                kwargs = {
                    "model": model.model_id,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                }
                if response_format:
                    kwargs["response_format"] = response_format

                response = client.chat.completions.create(**kwargs)
                content = response.choices[0].message.content or ""
                usage = response.usage
                tokens_used = usage.total_tokens if usage else 0
                return {
                    "success": True,
                    "content": content,
                    "model": model.model_id,
                    "channel": channel.name,
                    "tokens_used": tokens_used,
                    "error": None,
                }
            except Exception as e:
                last_error = e
                app_logger.warning(f"AI call attempt {attempt + 1} failed: {e}")
                if attempt < self.retry_count:
                    time.sleep(self.retry_delay)

        return {
            "success": False,
            "content": "",
            "model": model.model_id,
            "channel": channel.name,
            "tokens_used": 0,
            "error": str(last_error),
        }

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        model_id: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        start = time.time()
        model = self._resolve_model(model_id)
        if not model:
            return {
                "success": False,
                "content": "",
                "model": model_id or "default",
                "channel": "",
                "tokens_used": 0,
                "latency_ms": 0,
                "error": "未找到可用模型",
            }

        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
            result = self._call_with_retry(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens or model.max_tokens or 4096,
                response_format=response_format,
            )
            result["latency_ms"] = int((time.time() - start) * 1000)
            return result
        except Exception as e:
            app_logger.error(f"AI chat failed: {e}")
            return {
                "success": False,
                "content": "",
                "model": model.model_id,
                "channel": model.channel.name if model.channel else "",
                "tokens_used": 0,
                "latency_ms": int((time.time() - start) * 1000),
                "error": str(e),
            }

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        model_id: Optional[str] = None,
        temperature: float = 0.3
    ) -> Dict[str, Any]:
        model = self._resolve_model(model_id)
        if not model:
            return {
                "success": False,
                "content": {},
                "model": model_id or "default",
                "channel": "",
                "tokens_used": 0,
                "latency_ms": 0,
                "error": "未找到可用模型",
            }

        response_format = None
        try:
            from openai import __version__
            major = int(__version__.split(".")[0])
            if major >= 1:
                response_format = {"type": "json_object"}
        except Exception:
            pass

        result = self.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model_id=model_id,
            temperature=temperature,
            max_tokens=model.max_tokens or 4096,
            response_format=response_format,
        )

        if not result["success"]:
            result["content"] = {}
            return result

        content = result["content"]
        try:
            parsed = json.loads(content)
            result["content"] = parsed
            return result
        except json.JSONDecodeError:
            try:
                json_str = self._extract_json(content)
                parsed = json.loads(json_str)
                result["content"] = parsed
                return result
            except Exception as e:
                app_logger.error(f"JSON parse failed: {e}, content={content[:200]}")
                result["success"] = False
                result["content"] = {}
                result["error"] = f"JSON 解析失败: {e}"
                return result

    @staticmethod
    def _extract_json(text: str) -> str:
        """从文本中提取 JSON 字符串，支持嵌套结构"""
        # Try to find a balanced JSON object
        for start_char, end_char in [("{", "}"), ("[", "]")]:
            start = text.find(start_char)
            if start == -1:
                continue
            depth = 0
            in_string = False
            escape = False
            for i in range(start, len(text)):
                ch = text[i]
                if escape:
                    escape = False
                    continue
                if ch == "\\":
                    escape = True
                    continue
                if ch == '"' and not escape:
                    in_string = not in_string
                    continue
                if in_string:
                    continue
                if ch == start_char:
                    depth += 1
                elif ch == end_char:
                    depth -= 1
                    if depth == 0:
                        return text[start:i + 1]
        raise ValueError("No JSON found in response")

    def test_connection(self, channel_id: int, model_id: Optional[str] = None) -> Dict[str, Any]:
        db = self._get_db()
        try:
            channel = db.query(AiChannel).filter(AiChannel.id == channel_id).first()
            if not channel:
                return {"success": False, "message": "渠道不存在", "models_found": 0}

            if not channel.api_key:
                return {"success": False, "message": "API Key 未配置", "models_found": 0}

            client, _ = self._create_openai_client(channel)
            models = client.models.list()
            model_list = []
            for m in models.data:
                mid = getattr(m, "id", None)
                if mid:
                    model_list.append({
                        "id": mid,
                        "display_name": mid,
                        "provider": "",
                    })

            return {
                "success": True,
                "message": "连接成功",
                "models_found": len(model_list),
                "models": model_list,
            }
        except Exception as e:
            app_logger.error(f"Test connection failed: {e}")
            return {"success": False, "message": "连接测试失败，请检查配置", "models_found": 0}

    def discover_models(self, channel_id: int) -> Dict[str, Any]:
        return self.test_connection(channel_id)
