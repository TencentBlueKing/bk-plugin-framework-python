"""
Tencent is pleased to support the open source community by making 蓝鲸智云 - PaaS平台 (BlueKing - PaaS System) available.
Copyright (C) 2022 THL A29 Limited, a Tencent company. All rights reserved.
Licensed under the MIT License (the "License"); you may not use this file except in compliance with the License.
You may obtain a copy of the License at
http://opensource.org/licenses/MIT
Unless required by applicable law or agreed to in writing, software distributed under the License is distributed on
an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.

Read a persisted plugin execution without changing its schedule.
"""

import json
from dataclasses import dataclass
from typing import Any, Mapping, Optional

from django.core.exceptions import PermissionDenied

from bk_plugin_framework.constants import State
from bk_plugin_framework.runtime.schedule.models import Schedule


class InvalidExecutionRecord(ValueError):
    """The framework cannot interpret the stored execution data."""


@dataclass(frozen=True)
class Execution:
    trace_id: str
    plugin_version: str
    state: State
    storage: Mapping[str, Any]
    caller_app_code: str


def _state(value: int) -> State:
    try:
        return State(value)
    except ValueError as exc:
        raise InvalidExecutionRecord("invalid execution state") from exc


def get_execution(trace_id: str) -> Optional[Execution]:
    """Load the framework-owned record for server-side use."""
    schedule = Schedule.objects.filter(trace_id=trace_id).only("trace_id", "plugin_version", "state", "data").first()
    if schedule is None:
        return None
    try:
        data = json.loads(schedule.data)
        context = data["context"]
        storage = context.get("storage", {})
        caller = data.get("caller_app_code", "")
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise InvalidExecutionRecord("invalid execution data") from exc
    if not isinstance(storage, dict) or not isinstance(caller, str):
        raise InvalidExecutionRecord("invalid execution metadata")
    return Execution(schedule.trace_id, schedule.plugin_version, _state(schedule.state), storage, caller)


def get_execution_state(trace_id: str) -> Optional[State]:
    value = Schedule.objects.filter(trace_id=trace_id).values_list("state", flat=True).first()
    return None if value is None else _state(value)


def verified_caller_app_code(request) -> str:
    """Read the application identity established by APIGW authentication."""
    app = getattr(request, "app", None)
    if not getattr(app, "verified", False):
        return ""
    app_code = getattr(app, "bk_app_code", "")
    return app_code if isinstance(app_code, str) else ""


def require_execution_caller(request, execution: Execution) -> None:
    caller = verified_caller_app_code(request)
    if not caller or caller != execution.caller_app_code:
        raise PermissionDenied("execution is unavailable to this application")
