"""LiteLLM 只读管理：连接配置 → HTTP 查询 → 不包含密钥的模型信息。"""

import json
from dataclasses import dataclass
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from personal_rag.config import LiteLLMSettings


class GatewayError(RuntimeError):
    """网关访问或响应格式错误；消息不包含 Key 和原始响应正文。"""


@dataclass(frozen=True)
class GatewayModel:
    """网关暴露的模型别名，以及详情接口允许展示的少量字段。"""

    name: str
    upstream_model: str | None = None
    mode: str | None = None
    provider: str | None = None


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # 配置地址错误时直接报错，防止认证头随重定向发往其他地址。
        return None


class LiteLLMGateway:
    """按需查询运行中的网关；构造实例不会联网，不创建模型适配器。"""

    def __init__(self, settings: LiteLLMSettings) -> None:
        self.settings = settings
        self._opener = build_opener(_NoRedirect())

    def list_models(self, *, details: bool = False) -> list[GatewayModel]:
        """查询 /v1/models；details=True 时改查管理接口 /model/info。"""
        endpoint = "/model/info" if details else "/v1/models"
        data = self._get_data(endpoint)
        models = []
        for item in data:
            name = item.get("model_name" if details else "id")
            if not isinstance(name, str) or not name.strip():
                raise GatewayError("网关模型响应缺少有效的模型名称。")
            if not details:
                models.append(GatewayModel(name=name))
                continue
            params = item.get("litellm_params") or {}
            info = item.get("model_info") or {}
            if not isinstance(params, dict) or not isinstance(info, dict):
                raise GatewayError("网关模型详情的字段格式不正确。")
            # 管理接口可能包含敏感配置，只提取需要的模型描述字段。
            models.append(
                GatewayModel(
                    name=name,
                    upstream_model=self._text(params.get("model")),
                    mode=self._text(info.get("mode")),
                    provider=self._text(info.get("litellm_provider")),
                )
            )
        return models

    def get_model(self, name: str, *, details: bool = False) -> GatewayModel:
        """从本次查询的列表中按别名查找；同名多部署时要求调用方使用列表。"""
        if not name.strip():
            raise ValueError("模型别名不能为空。")
        matches = [
            model for model in self.list_models(details=details) if model.name == name
        ]
        if not matches:
            raise GatewayError("网关中未找到指定模型，请先查询模型列表。")
        if len(matches) > 1:
            raise GatewayError(
                "此别名对应多个模型部署，请使用 list_models 查看全部结果。"
            )
        return matches[0]

    @staticmethod
    def _text(value: object) -> str | None:
        return value if isinstance(value, str) and value else None

    def _get_data(self, endpoint: str) -> list[dict]:
        request = Request(
            self.settings.base_url + endpoint,
            headers={
                "Authorization": f"Bearer {self.settings.api_key}",
                "Accept": "application/json",
            },
            method="GET",
        )
        try:
            with self._opener.open(request, timeout=self.settings.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            status = error.code
            error.close()
            if status in {401, 403}:
                message = "网关鉴权失败，请检查 Key；/model/info 需要模型详情读取权限。"
            elif status == 404:
                message = "网关接口不存在，请检查 LITELLM_BASE_URL 和 LiteLLM 版本。"
            else:
                message = f"网关返回 HTTP {status}，请检查服务状态。"
            raise GatewayError(message) from None
        except (URLError, TimeoutError, OSError, HTTPException):
            raise GatewayError(
                "无法连接 LiteLLM 网关或请求超时，请检查服务、地址和网络。"
            ) from None
        except (UnicodeError, json.JSONDecodeError):
            raise GatewayError("网关未返回有效的 UTF-8 JSON。") from None
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            raise GatewayError("网关响应格式不正确，应包含 data 列表。")
        if any(not isinstance(item, dict) for item in payload["data"]):
            raise GatewayError("网关模型列表中存在无效条目。")
        return payload["data"]
