"""Dispatch an authenticated execution's output stream to its plugin version."""

from blueapps.account.decorators import login_exempt
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from bk_plugin_framework.hub import VersionHub
from bk_plugin_framework.kit.execution import (
    InvalidExecutionRecord,
    get_execution,
    require_execution_caller,
    verified_caller_app_code,
)


def _error(reason, status):
    return JsonResponse({"result": False, "reason": reason}, status=status)


@login_exempt
@require_GET
def plugin_stream(request, trace_id):
    if not verified_caller_app_code(request):
        return _error("not_found", 404)

    try:
        execution = get_execution(trace_id)
        if execution is None:
            return _error("not_found", 404)
        require_execution_caller(request, execution)
    except PermissionDenied:
        return _error("not_found", 404)
    except InvalidExecutionRecord:
        return _error("unsupported", 409)

    plugin = VersionHub.all_plugins().get(execution.plugin_version)
    if plugin is None or not getattr(plugin.Meta, "output_stream", None):
        return _error("unsupported", 404)

    response = plugin.stream_output(request, execution)
    return _error("unsupported", 404) if response is None else response
