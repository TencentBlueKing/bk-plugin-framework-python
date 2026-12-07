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

import re

from blueapps.account.decorators import login_exempt
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View

from bk_plugin_framework.hub import VersionHub
from bk_plugin_framework.kit.execution import (
    InvalidExecutionRecord,
    get_execution,
    require_execution_caller,
    verified_caller_app_code,
)


_TRACE_ID_PATTERN = re.compile(r"[a-zA-Z0-9_-]{1,64}")
_ERROR_MESSAGES = {
    "not_found": "Plugin execution not found",
    "unsupported": "Plugin execution does not support output streaming",
}


def _error(request, reason, status):
    return JsonResponse(
        {
            "result": False,
            "data": None,
            "message": _ERROR_MESSAGES[reason],
            "trace_id": getattr(request, "trace_id", ""),
            "reason": reason,
        },
        status=status,
    )


@method_decorator(login_exempt, name="dispatch")
class Stream(View):
    """Dispatch the output stream to the version that ran the execution."""

    http_method_names = ["get"]

    def get(self, request, trace_id):
        if not _TRACE_ID_PATTERN.fullmatch(trace_id) or not verified_caller_app_code(request):
            return _error(request, "not_found", 404)

        try:
            execution = get_execution(trace_id)
            if execution is None:
                return _error(request, "not_found", 404)
            require_execution_caller(request, execution)
        except PermissionDenied:
            return _error(request, "not_found", 404)
        except InvalidExecutionRecord:
            return _error(request, "unsupported", 409)

        plugin = VersionHub.all_plugins().get(execution.plugin_version)
        if plugin is None or not getattr(plugin.Meta, "output_stream", None):
            return _error(request, "unsupported", 404)

        response = plugin.stream_output(request, execution)
        return _error(request, "unsupported", 404) if response is None else response
