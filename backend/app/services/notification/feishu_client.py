
import re
import time
from typing import Any, Dict, Optional
from urllib.parse import urlparse
import requests
from app.core.config import settings
from app.core.logger import app_logger
from app.database.session import SessionLocal
from app.models.notification import Notification

# 飞书 webhook 域名白名单
_ALLOWED_WEBHOOK_HOSTS = {"open.feishu.cn", "open.larksuite.com"}
# 禁止的内部 IP 模式
_BLOCKED_IP_PATTERN = re.compile(
    r"^(127\.|10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.|169\.254\.|0\.|localhost)"
)


def _validate_webhook_url(url: str) -> bool:
    """验证 webhook URL 是否安全（防止 SSRF）"""
    if not url:
        return False
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        hostname = parsed.hostname or ""
        if hostname in _ALLOWED_WEBHOOK_HOSTS:
            return True
        if _BLOCKED_IP_PATTERN.match(hostname):
            app_logger.warning(f"Blocked SSRF attempt to internal host: {hostname}")
            return False
        return True
    except Exception:
        return False


class FeishuClient:
    def __init__(
        self,
        webhook_url: Optional[str] = None,
        enabled: Optional[bool] = None,
        retry_count: int = 2,
    ):
        self.webhook_url = webhook_url or getattr(settings, "FEISHU_WEBHOOK_URL", None) or getattr(settings, "FEISHU_WEBHOOK", None)
        self.enabled = enabled if enabled is not None else getattr(settings, "FEISHU_ENABLED", True)
        self.retry_count = retry_count

    def _record_notification(
        self,
        db: Any,
        ntype: str,
        title: str,
        content: str,
        status: str,
        error_msg: Optional[str] = None,
    ) -> Optional[Notification]:
        try:
            session = db or SessionLocal()
            record = Notification(
                type=ntype,
                title=title,
                content=content,
                status=status,
                error_msg=error_msg,
                webhook_url=self.webhook_url,
                sent_at=time.strftime("%Y-%m-%d %H:%M:%S") if status == "sent" else None,
            )
            session.add(record)
            session.commit()
            session.refresh(record)
            if db is None:
                session.close()
            return record
        except Exception as e:
            app_logger.error(f"Record notification failed: {e}")
            return None

    def _post(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not _validate_webhook_url(self.webhook_url):
            app_logger.error("Webhook URL validation failed (SSRF protection)")
            return {"success": False, "status_code": 0, "error": "Webhook URL validation failed"}
        try:
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=10,
                headers={"Content-Type": "application/json"},
            )
            return {
                "success": 200 <= response.status_code < 300,
                "status_code": response.status_code,
                "error": None,
            }
        except Exception as e:
            return {"success": False, "status_code": 0, "error": str(e)}

    def send_text(self, text: str, ntype: str = "manual") -> Dict[str, Any]:
        if not self.enabled:
            app_logger.info("Feishu notification skipped (disabled)")
            return {"success": True, "status_code": 0, "error": None}

        if not self.webhook_url:
            app_logger.warning("Feishu webhook URL not configured")
            return {"success": False, "status_code": 0, "error": "Webhook URL not configured"}

        payload = {"msg_type": "text", "content": {"text": text}}
        last_error = None

        for attempt in range(self.retry_count + 1):
            app_logger.info(f"Sending Feishu text message (attempt {attempt + 1})")
            result = self._post(payload)
            if result["success"]:
                self._record_notification(None, ntype, "文本通知", text, "sent")
                return result
            last_error = result.get("error")
            if attempt < self.retry_count:
                time.sleep(2 ** attempt)

        self._record_notification(None, ntype, "文本通知", text, "failed", error_msg=last_error)
        return {"success": False, "status_code": 0, "error": last_error}

    def send_card(
        self,
        title: str,
        elements: list,
        ntype: str = "manual",
        template: str = "blue",
    ) -> Dict[str, Any]:
        if not self.enabled:
            app_logger.info("Feishu notification skipped (disabled)")
            return {"success": True, "status_code": 0, "error": None}

        if not self.webhook_url:
            app_logger.warning("Feishu webhook URL not configured")
            return {"success": False, "status_code": 0, "error": "Webhook URL not configured"}

        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": template,
                },
                "elements": elements,
            },
        }
        content_preview = title + "\n" + "\n".join(str(e) for e in elements)
        last_error = None

        for attempt in range(self.retry_count + 1):
            app_logger.info(f"Sending Feishu card message (attempt {attempt + 1})")
            result = self._post(payload)
            if result["success"]:
                self._record_notification(None, ntype, title, content_preview, "sent")
                return result
            last_error = result.get("error")
            if attempt < self.retry_count:
                time.sleep(2 ** attempt)

        self._record_notification(None, ntype, title, content_preview, "failed", error_msg=last_error)
        return {"success": False, "status_code": 0, "error": last_error}

    def send_message(
        self,
        title: str,
        content: str,
        ntype: str = "manual",
        use_card: bool = True,
        template: str = "blue",
    ) -> Dict[str, Any]:
        if use_card:
            elements = [{"tag": "div", "text": {"tag": "lark_md", "content": content}}]
            return self.send_card(title=title, elements=elements, ntype=ntype, template=template)
        return self.send_text(text=f"{title}\n\n{content}", ntype=ntype)
