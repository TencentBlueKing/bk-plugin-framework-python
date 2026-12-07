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

from pathlib import Path

BASE_DIR = str(Path(__file__).parent)
RUN_VER = "open"
APP_CODE = "bk-plugin-test"
BK_LOGIN_URL = "http://login.test"
BK_LOGIN_INNER_URL = BK_LOGIN_URL

SECRET_KEY = "SECRET_KEY"
BK_APP_SECRET = "1" * 52
BK_PLUGIN_APIGW_BACKEND_HOST = ""
BK_API_URL_TMPL = "{api_name}.apigw.com"
BK_APIGW_NAME = "APP_CODE"
BK_PLUGIN_APIGW_STAGE_NAME = "stag"

INSTALLED_APPS = (
    "bk_plugin_framework.runtime.loghub",
    "bk_plugin_framework.runtime.schedule",
    "bk_plugin_framework.runtime.callback",
    "bk_plugin_framework.services.bpf_service",
)

CACHES = {
    "bk_plugin": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "bk_plugin_cache",
    },
}
