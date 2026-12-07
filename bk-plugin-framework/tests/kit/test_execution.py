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
from unittest.mock import patch

import pytest
from django.core.exceptions import PermissionDenied

from bk_plugin_framework.constants import State
from bk_plugin_framework.kit.execution import get_execution, get_execution_state, require_execution_caller
from bk_plugin_framework.kit.sse import encode_sse, sse_response


def test_execution_snapshot_and_state_are_read_only():
    row = SimpleNamespace(
        trace_id="t1",
        plugin_version="v1",
        state=State.POLL.value,
        data=json.dumps({"context": {"storage": {"session": "s"}}, "caller_app_code": "sops"}),
    )
    with patch("bk_plugin_framework.kit.execution.Schedule") as schedule:
        query = schedule.objects.filter.return_value
        query.only.return_value.first.return_value = row
        query.values_list.return_value.first.return_value = State.SUCCESS.value
        execution = get_execution("t1")
        assert execution.state is State.POLL
        assert execution.storage == {"session": "s"}
        assert execution.caller_app_code == "sops"
        assert get_execution_state("t1") is State.SUCCESS
        query.update.assert_not_called()


@pytest.mark.parametrize(
    "caller, verified, owner, allowed",
    [
        ("sops", True, "sops", True),
        ("other", True, "sops", False),
        ("sops", False, "sops", False),
        ("", True, "", False),
        ("sops", True, "", False),
    ],
)
def test_only_verified_invoking_app_can_read(caller, verified, owner, allowed):
    request = SimpleNamespace(app=SimpleNamespace(verified=verified, bk_app_code=caller))
    execution = SimpleNamespace(caller_app_code=owner)
    if allowed:
        require_execution_caller(request, execution)
    else:
        with pytest.raises(PermissionDenied):
            require_execution_caller(request, execution)


def test_sse_closes_source_on_disconnect():
    closed = []

    def events():
        try:
            yield encode_sse("item", {"data": "正文"})
            yield encode_sse("item", {})
        finally:
            closed.append(True)

    response = sse_response(events(), trace_id="t1")
    assert "正文".encode() in next(iter(response.streaming_content))
    assert response["Cache-Control"] == "no-store"
    response.close()
    assert closed == [True]
