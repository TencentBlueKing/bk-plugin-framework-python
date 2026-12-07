"""
Tencent is pleased to support the open source community by making 蓝鲸智云 - PaaS平台 (BlueKing - PaaS System) available.
Copyright (C) 2022 THL A29 Limited, a Tencent company. All rights reserved.
Licensed under the MIT License (the "License"); you may not use this file except in compliance with the License.
You may obtain a copy of the License at
http://opensource.org/licenses/MIT
Unless required by applicable law or agreed to in writing, software distributed under the License is distributed on
an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.
"""

import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from django.test import RequestFactory
from django.urls import resolve

from bk_plugin_framework.constants import State
from bk_plugin_framework.hub import VersionHub
from bk_plugin_framework.kit.execution import Execution
from bk_plugin_framework.kit.sse import encode_sse, sse_response


@pytest.fixture
def stream_route(monkeypatch):
    monkeypatch.setenv("BK_APP_CONFIG_PATH", "tests.settings")
    return resolve("/stream/trace-id", urlconf="bk_plugin_framework.services.bpf_service.urls")


@pytest.fixture
def execution():
    return Execution("trace-id", "2.0.0", State.POLL, {}, "sops")


def _request(app="sops", verified=True):
    request = RequestFactory().get("/bk_plugin/stream/trace-id", HTTP_ACCEPT="text/event-stream")
    request.trace_id = "request-trace"
    request.app = SimpleNamespace(verified=verified, bk_app_code=app)
    return request


@patch("bk_plugin_framework.services.bpf_service.api.stream.get_execution")
def test_stream_dispatches_to_the_executed_plugin_version(get_execution, execution, stream_route):
    get_execution.return_value = execution
    ready = encode_sse("ready", {})
    plugin = Mock()
    plugin.stream_output.return_value = sse_response([ready], trace_id=execution.trace_id)
    request = _request()
    with patch.object(VersionHub, "all_plugins", return_value={"2.0.0": plugin, "2.0.1": Mock()}):
        response = stream_route.func(request, **stream_route.kwargs)

    get_execution.assert_called_once_with("trace-id")
    plugin.stream_output.assert_called_once_with(request, execution)
    assert response["Content-Type"].startswith("text/event-stream")
    assert list(response.streaming_content) == [ready.encode()]
    response.close()


@pytest.mark.parametrize("app,verified", [("other", True), ("sops", False)])
@patch("bk_plugin_framework.services.bpf_service.api.stream.VersionHub.all_plugins")
@patch("bk_plugin_framework.services.bpf_service.api.stream.get_execution")
def test_stream_is_only_available_to_the_verified_invoking_app(
    get_execution, all_plugins, execution, stream_route, app, verified
):
    get_execution.return_value = execution
    response = stream_route.func(_request(app, verified), **stream_route.kwargs)
    assert response.status_code == 404
    assert json.loads(response.content) == {
        "result": False,
        "data": None,
        "message": "Plugin execution not found",
        "trace_id": "request-trace",
        "reason": "not_found",
    }
    all_plugins.assert_not_called()
    if not verified:
        get_execution.assert_not_called()


@patch("bk_plugin_framework.services.bpf_service.api.stream.VersionHub.all_plugins")
@patch("bk_plugin_framework.services.bpf_service.api.stream.get_execution")
def test_stream_requires_the_plugin_version_to_advertise_support(get_execution, all_plugins, execution, stream_route):
    get_execution.return_value = execution
    plugin = Mock(Meta=SimpleNamespace())
    all_plugins.return_value = {execution.plugin_version: plugin}
    assert stream_route.func(_request(), **stream_route.kwargs).status_code == 404
    plugin.stream_output.assert_not_called()


@pytest.mark.parametrize("trace_id", ["invalid.trace", "x" * 65])
@patch("bk_plugin_framework.services.bpf_service.api.stream.get_execution")
def test_stream_rejects_invalid_trace_id_before_lookup(get_execution, stream_route, trace_id):
    assert stream_route.func(_request(), trace_id=trace_id).status_code == 404
    get_execution.assert_not_called()
