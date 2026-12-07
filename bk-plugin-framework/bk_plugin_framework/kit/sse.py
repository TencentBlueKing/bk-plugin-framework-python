"""
Tencent is pleased to support the open source community by making 蓝鲸智云 - PaaS平台 (BlueKing - PaaS System) available.
Copyright (C) 2022 THL A29 Limited, a Tencent company. All rights reserved.
Licensed under the MIT License (the "License"); you may not use this file except in compliance with the License.
You may obtain a copy of the License at
http://opensource.org/licenses/MIT
Unless required by applicable law or agreed to in writing, software distributed under the License is distributed on
an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.

Django response helpers for server-sent events.
"""

import json
import logging
from typing import Iterable, Optional

from django.http import StreamingHttpResponse

logger = logging.getLogger(__name__)


def encode_sse(event: str, data: dict) -> str:
    if not event or "\r" in event or "\n" in event:
        raise ValueError("invalid SSE event name")
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def sse_response(events: Iterable[str], *, trace_id: str, error_event: Optional[str] = None) -> StreamingHttpResponse:
    def stream():
        iterator = iter(events)
        try:
            yield from iterator
        except Exception:
            logger.exception("Plugin SSE stream failed (trace_id=%s)", trace_id)
            if error_event is not None:
                yield error_event
        finally:
            logger.info("Plugin SSE stream closed (trace_id=%s)", trace_id)

    response = StreamingHttpResponse(stream(), content_type="text/event-stream; charset=utf-8")
    response["Cache-Control"] = "no-store"
    response["X-Accel-Buffering"] = "no"
    return response
