"""离线验证网关协议、错误处理和配置边界，不依赖 Docker 或真实模型。"""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import Request

from personal_rag.cli import main
from personal_rag.config import LiteLLMSettings, load_litellm_settings
from personal_rag.gateway import GatewayError, GatewayModel, LiteLLMGateway
from personal_rag.gateway.litellm import _NoRedirect


class GatewayTests(unittest.TestCase):
    def setUp(self):
        patcher = patch("personal_rag.gateway.litellm.build_opener")
        self.opener = patcher.start().return_value
        self.addCleanup(patcher.stop)
        self.client = LiteLLMGateway(
            LiteLLMSettings(
                base_url="http://gateway.test/proxy/v1/", api_key="test-key"
            )
        )

    def response(self, payload):
        self.opener.open.return_value = io.BytesIO(json.dumps(payload).encode())

    def test_model_list_request_and_connection_normalization(self):
        self.response({"data": [{"id": "chat-demo"}, {"id": "embedding-demo"}]})
        self.assertEqual(
            self.client.list_models(),
            [GatewayModel("chat-demo"), GatewayModel("embedding-demo")],
        )
        args, kwargs = self.opener.open.call_args
        self.assertEqual(args[0].full_url, "http://gateway.test/proxy/v1/models")
        self.assertEqual(args[0].get_header("Authorization"), "Bearer test-key")
        self.assertEqual(args[0].get_method(), "GET")
        self.assertEqual(kwargs["timeout"], 10)

    def test_details_expose_only_selected_fields(self):
        self.response(
            {
                "data": [
                    {
                        "model_name": "embedding-demo",
                        "litellm_params": {
                            "model": "openai/embedding-demo-v1",
                            "api_key": "upstream-secret-sentinel",
                            "api_base": "https://private.invalid",
                        },
                        "model_info": {
                            "mode": "embedding",
                            "litellm_provider": "openai",
                        },
                    }
                ]
            }
        )
        models = self.client.list_models(details=True)
        self.assertEqual(
            models,
            [
                GatewayModel(
                    "embedding-demo", "openai/embedding-demo-v1", "embedding", "openai"
                )
            ],
        )
        self.assertNotIn("upstream-secret-sentinel", repr(models))
        self.assertNotIn("private.invalid", repr(models))
        self.assertTrue(
            self.opener.open.call_args.args[0].full_url.endswith("/model/info")
        )

    def test_bad_response_shapes_are_rejected(self):
        for payload in ([], {}, {"data": {}}, {"data": [None]}, {"data": [{"id": 12}]}):
            with self.subTest(payload=payload):
                self.response(payload)
                with self.assertRaises(GatewayError):
                    self.client.list_models()

    def test_invalid_json(self):
        self.opener.open.return_value = io.BytesIO(b"not-json")
        with self.assertRaisesRegex(GatewayError, "JSON"):
            self.client.list_models()

    def test_http_errors_do_not_expose_response_or_key(self):
        for status in (401, 403, 404, 500):
            with self.subTest(status=status):
                body = io.BytesIO(b"sensitive-response-sentinel")
                self.opener.open.side_effect = HTTPError(
                    "http://gateway.test",
                    status,
                    "sensitive-response-sentinel",
                    {},
                    body,
                )
                with self.assertRaises(GatewayError) as caught:
                    self.client.list_models()
                self.assertNotIn("sentinel", str(caught.exception))
                self.assertNotIn("test-key", str(caught.exception))
                self.assertTrue(body.closed)

    def test_network_errors_are_actionable(self):
        for error in (URLError("private-network-detail"), TimeoutError()):
            with self.subTest(error=type(error).__name__):
                self.opener.open.side_effect = error
                with self.assertRaisesRegex(GatewayError, "连接.*超时") as caught:
                    self.client.list_models()
                self.assertNotIn("private-network-detail", str(caught.exception))

    def test_lookup_handles_missing_and_multiple_deployments(self):
        self.response({"data": [{"id": "chat-demo"}]})
        self.assertEqual(self.client.get_model("chat-demo").name, "chat-demo")
        self.response({"data": []})
        with self.assertRaisesRegex(GatewayError, "未找到"):
            self.client.get_model("missing")
        self.response({"data": [{"id": "chat-demo"}, {"id": "chat-demo"}]})
        with self.assertRaisesRegex(GatewayError, "多个"):
            self.client.get_model("chat-demo")

    def test_redirects_do_not_forward_authorization(self):
        handler = _NoRedirect()
        request = Request(
            "http://gateway.test", headers={"Authorization": "Bearer test"}
        )
        self.assertIsNone(
            handler.redirect_request(request, None, 302, "", {}, "https://other.test")
        )


class SettingsAndCliTests(unittest.TestCase):
    @patch("personal_rag.config.load_dotenv")
    def test_query_key_precedence_and_master_key_fallback(self, _load_dotenv):
        with patch.dict(
            "os.environ", {"LITELLM_MASTER_KEY": "test-master"}, clear=True
        ):
            self.assertEqual(load_litellm_settings().api_key, "test-master")
        with patch.dict(
            "os.environ",
            {"LITELLM_API_KEY": "test-query", "LITELLM_MASTER_KEY": "test-master"},
            clear=True,
        ):
            settings = load_litellm_settings()
            self.assertEqual(settings.api_key, "test-query")
            self.assertNotIn("test-query", repr(settings))

    def test_invalid_settings_are_rejected_without_echoing_values(self):
        for url in (
            "ftp://host",
            "http://user:secret@host",
            "http://host?key=secret",
            "http://host:bad",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError) as caught:
                    LiteLLMSettings(base_url=url, api_key="test")
                self.assertNotIn("secret", str(caught.exception))
        for timeout in (0, -1, float("nan"), float("inf")):
            with self.subTest(timeout=timeout):
                with self.assertRaises(ValueError):
                    LiteLLMSettings(api_key="test", timeout=timeout)
        with self.assertRaises(ValueError):
            LiteLLMSettings()

    @patch("personal_rag.config.load_settings")
    @patch("personal_rag.config.load_litellm_settings")
    @patch("personal_rag.gateway.LiteLLMGateway")
    def test_gateway_cli_does_not_load_rag_or_call_models(
        self, gateway, load_gateway, load_rag
    ):
        load_gateway.return_value = LiteLLMSettings(api_key="test")
        gateway.return_value.list_models.return_value = [
            GatewayModel("chat-demo"),
            GatewayModel("embedding-demo"),
        ]
        output = io.StringIO()
        with redirect_stdout(output):
            code = main(["gateway", "models", "--model", "chat-demo"])
        self.assertEqual(code, 0)
        self.assertIn("chat-demo", output.getvalue())
        self.assertNotIn("embedding-demo", output.getvalue())
        load_rag.assert_not_called()

    @patch("personal_rag.config.load_litellm_settings")
    def test_empty_filter_is_rejected_before_connecting(self, load_gateway):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main(["gateway", "models", "--model", " "]), 1)
        load_gateway.assert_not_called()


if __name__ == "__main__":
    unittest.main()
