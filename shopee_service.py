import json
import logging
import os
import re
import time
import uuid
from base64 import b64encode
from typing import Any

from curl_cffi import requests as curl_requests
from dotenv import load_dotenv

load_dotenv()

OKHTTP_UA = os.getenv(
    "okhttpUA",
    "okhttp/3.12.4 app_type=1 platform=native_android os_ver=28 appver=37329",
)
OKHTTP_JA3 = os.getenv(
    "okhttpJa3",
    "771,4865-4866-4867-49195-49196-52393-49199-49200-52392-49171-49172-156-157-47-53,0-23-65281-10-11-35-16-5-13-51-45-43-21,29-23-24,0",
)
OKHTTP_AKAMAI = os.getenv("okhttpAkamai", "4:16777216|16711681|0|m,p,a,s")
SHOPEE_APP_VERSION = os.getenv("shopee_app_version", "37329")
SHOPEE_RN_VERSION = os.getenv("shopee_rn_version", "1777275836")
HEADER_SERVICE_URL = os.getenv("HEADER_SERVICE_URL", "http://104.234.195.132:3000")
HEADER_SERVICE_API_KEY = os.getenv("HEADER_SERVICE_API_KEY", "shopee_frida_api_key_2026")
SHOPEE_HTTP_VERSION = os.getenv("SHOPEE_HTTP_VERSION", "v3")

# curl_cffi documents this extra fingerprint block as the okhttp example.
OKHTTP_EXTRA_FP = {
    "tls_signature_algorithms": [
        "ecdsa_secp256r1_sha256",
        "rsa_pss_rsae_sha256",
        "rsa_pkcs1_sha256",
        "ecdsa_secp384r1_sha384",
        "rsa_pss_rsae_sha384",
        "rsa_pkcs1_sha384",
        "rsa_pss_rsae_sha512",
        "rsa_pkcs1_sha512",
        "rsa_pkcs1_sha1",
    ]
}

COUNTRIES = {
    "vn": {
        "name": "Vietnam",
        "code": "vn",
        "baseUrl": "https://shopee.vn",
        "apiUrl": "https://shopee.vn",
        "uploadApiUrl": "https://api-quic.mms.shopee.vn",
        "uploadUrl": "https://up-ws-vn.vod.susercontent.com",
        "reportUrl": "https://api-quic.mms.shopee.vn",
        "currency": "VND",
        "language": "vi",
        "timezone": "Asia/Ho_Chi_Minh",
    },
    "ph": {
        "name": "Philippines",
        "code": "ph",
        "baseUrl": "https://shopee.ph",
        "apiUrl": "https://shopee.ph",
        "uploadApiUrl": "https://api-quic.mms.shopee.ph",
        "uploadUrl": "https://up-ws-ph.vod.susercontent.com",
        "reportUrl": "https://api-quic.mms.shopee.ph",
        "currency": "PHP",
        "language": "en",
        "timezone": "Asia/Manila",
    },
    "sg": {
        "name": "Singapore",
        "code": "sg",
        "baseUrl": "https://shopee.sg",
        "apiUrl": "https://shopee.sg",
        "uploadApiUrl": "https://api-quic.mms.shopee.sg",
        "uploadUrl": "https://up-ws-sg.vod.susercontent.com",
        "reportUrl": "https://api-quic.mms.shopee.sg",
        "currency": "SGD",
        "language": "en",
        "timezone": "Asia/Singapore",
    },
    "my": {
        "name": "Malaysia",
        "code": "com.my",
        "baseUrl": "https://shopee.com.my",
        "apiUrl": "https://shopee.com.my",
        "uploadApiUrl": "https://api-quic.mms.shopee.com.my",
        "uploadUrl": "https://up-ws-my.vod.susercontent.com",
        "reportUrl": "https://api-quic.mms.shopee.com.my",
        "currency": "MYR",
        "language": "en",
        "timezone": "Asia/Kuala_Lumpur",
    },
    "th": {
        "name": "Thailand",
        "code": "co.th",
        "baseUrl": "https://shopee.co.th",
        "apiUrl": "https://shopee.co.th",
        "uploadApiUrl": "https://api-quic.mms.shopee.co.th",
        "uploadUrl": "https://up-ws-th.vod.susercontent.com",
        "reportUrl": "https://api-quic.mms.shopee.co.th",
        "currency": "THB",
        "language": "th",
        "timezone": "Asia/Bangkok",
    },
    "id": {
        "name": "Indonesia",
        "code": "co.id",
        "baseUrl": "https://shopee.co.id",
        "apiUrl": "https://shopee.co.id",
        "uploadApiUrl": "https://api-quic.mms.shopee.co.id",
        "uploadUrl": "https://up-ws-id.vod.susercontent.com",
        "reportUrl": "https://api-quic.mms.shopee.co.id",
        "currency": "IDR",
        "language": "id",
        "timezone": "Asia/Jakarta",
    },
    "tw": {
        "name": "Taiwan",
        "code": "tw",
        "baseUrl": "https://shopee.tw",
        "apiUrl": "https://shopee.tw",
        "uploadApiUrl": "https://api-quic.mms.shopee.tw",
        "uploadUrl": "https://up-ws-tw.vod.susercontent.com",
        "reportUrl": "https://api-quic.mms.shopee.tw",
        "currency": "TWD",
        "language": "zh-TW",
        "timezone": "Asia/Taipei",
    },
}


def escape_unicode_in_json(json_string: str) -> str:
    return re.sub(
        r"[\u0080-\uFFFF]",
        lambda match: f"\\u{ord(match.group(0)):04x}",
        json_string,
    )


def encode_request_body(body: dict[str, Any]) -> tuple[str, bytes, int]:
    raw_json = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
    escaped_json = escape_unicode_in_json(raw_json)
    payload = escaped_json.encode("utf-8")
    return escaped_json, payload, len(payload)


def create_okhttp_session(
    *,
    headers: dict[str, Any] | None = None,
    proxy: str | None = None,
    timeout: float = 30.0,
    http_version: str | None = None,
) -> curl_requests.Session:
    return curl_requests.Session(
        impersonate=None,
        ja3=OKHTTP_JA3,
        akamai=OKHTTP_AKAMAI,
        extra_fp=OKHTTP_EXTRA_FP,
        headers=headers,
        proxy=proxy,
        timeout=timeout,
        http_version=http_version,
    )


def normalize_response_headers(headers_input: Any) -> dict[str, Any]:
    flattened: list[tuple[str, Any]] = []

    def add_entry(key: Any, value: Any) -> None:
        if not key or value is None:
            return
        flattened.append((str(key), value))

    if headers_input is None:
        return {}

    if hasattr(headers_input, "multi_items"):
        for key, value in headers_input.multi_items():
            add_entry(key, value)
    elif hasattr(headers_input, "items"):
        for key, value in headers_input.items():
            if isinstance(value, list):
                for nested_value in value:
                    add_entry(key, nested_value)
            else:
                add_entry(key, value)
    elif isinstance(headers_input, list):
        for entry in headers_input:
            if isinstance(entry, (tuple, list)) and len(entry) >= 2:
                add_entry(entry[0], entry[1])

    normalized: dict[str, Any] = {}
    for key, value in flattened:
        if key not in normalized:
            normalized[key] = value
        elif isinstance(normalized[key], list):
            normalized[key].append(value)
        else:
            normalized[key] = [normalized[key], value]
    return normalized


def mask_proxy_value(proxy: str | None) -> str | None:
    if not proxy:
        return proxy
    return re.sub(r"://([^:@/]+):([^@/]+)@", r"://\1:***@", proxy)


def first_header_value(value: Any, default: str = "") -> str:
    if isinstance(value, list):
        return str(value[0]) if value else default
    if value is None:
        return default
    return str(value)


def normalize_cookie(
    cookie: str | None,
    shopee_app_version: str = SHOPEE_APP_VERSION,
    shopee_rn_version: str = SHOPEE_RN_VERSION,
) -> str | None:
    if not cookie:
        return cookie
    if "shopee_app_version" in cookie:
        return re.sub(
            r"shopee_app_version=\d+",
            f"shopee_app_version={shopee_app_version};shopee_rn_version={shopee_rn_version}",
            cookie,
        )
    return f"{cookie};shopee_app_version={shopee_app_version};shopee_rn_version={shopee_rn_version}"


def check_ip_proxy(proxy: str) -> dict[str, Any]:
    if not isinstance(proxy, str) or not proxy.strip():
        return {"status": False, "message": "Proxy must be a string"}

    normalized_proxy = proxy.strip()
    proxy_pattern = re.compile(
        r"^(?P<type>[a-z][a-z0-9+.-]*)://(?:(?P<username>[^:@/\s]+):(?P<password>[^@/\s]+)@)?(?P<host>(?:\d{1,3}\.){3}\d{1,3}):(?P<port>\d{1,5})$",
        re.IGNORECASE,
    )
    matched = proxy_pattern.match(normalized_proxy)
    if not matched:
        return {"status": False, "message": "Invalid proxy format"}

    host = matched.group("host")
    port = int(matched.group("port"))
    if not all(part.isdigit() and 0 <= int(part) <= 255 for part in host.split(".")):
        return {"status": False, "message": "Invalid IP or port"}
    if port < 1 or port > 65535:
        return {"status": False, "message": "Invalid IP or port"}

    session = create_okhttp_session(
        headers={
            "User-Agent": OKHTTP_UA,
            "Accept": "application/json, text/plain, */*",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        },
        proxy=normalized_proxy,
        timeout=10.0,
    )

    for attempt in range(2):
        try:
            response = session.get("https://api64.ipify.org?format=json")
            payload = response.json()
            public_ip = payload.get("ip")
            if public_ip:
                return {"status": True, "message": "Success", "ip": public_ip}
        except Exception as exc:
            logging.warning("Proxy check attempt %s failed: %s", attempt + 1, exc)

    return {"status": False, "message": "Proxy not working !"}


def send_shopee_precheck(url: str, body: dict[str, Any], server_header: str) -> dict[str, Any]:
    escaped_body, _, _ = encode_request_body(body)
    request_data = {
        "url": url,
        "body": b64encode(escaped_body.encode("utf-8")).decode("utf-8"),
    }

    for attempt in range(1, 11):
        try:
            logging.info("[GH] Attempt %s/10", attempt)
            response = curl_requests.post(
                f"{server_header}/generate",
                json=request_data,
                headers={
                    "Content-Type": "application/json",
                    "X-API-Key": HEADER_SERVICE_API_KEY,
                },
                timeout=30.0,
            )
            payload = response.json()
            result = payload.get("result") or {}
            if result.get("success"):
                return result
            time.sleep(5)
        except Exception as exc:
            logging.warning("[GH] Attempt %s/10 failed: %s", attempt, exc)
            if attempt < 10:
                time.sleep(5)

    raise RuntimeError("GHF: Server header khong phan hoi sau 10 lan thu")


def build_media_sdk_report(creation_id: str, user_id: str, video_duration: int) -> str:
    report = {
        "filter_info": [],
        "creation_basic_info": [
            {
                "creation_id": creation_id,
                "mainAccountID": 0,
                "subAccountID": int(user_id or 0),
                "shopID": "",
                "voice_effect_id": "0",
                "music_id": "",
                "camera_magic_id": [],
                "effect_id": [],
                "upload_sticker_rank_list": [],
                "upload_segment_sticker_rank_list": [],
                "is_use_beautify": 0,
                "is_exist_beautify": 1,
                "is_use_timer": 0,
                "is_use_voice_over": 0,
                "is_use_effect": 0,
                "is_use_trimmer": 0,
                "is_use_camera_magic": 0,
                "is_use_text": 0,
                "is_use_sticker": 0,
                "is_use_speed": 0,
                "is_use_timer_to_pause": 0,
                "is_use_text_to_speech": 0,
                "is_use_enhance": 0,
                "media_source": "camera",
                "is_create_from_multiple_videos": 1,
                "multiple_video_seg_cnt": 1,
                "multiple_video_seg_cnt_duration": f"1:{video_duration or 59966}ms",
                "post_type": "video",
                "seg_cnt": 1,
                "hashtag_name_list": [],
                "app_version": "3.73.29",
                "os": "Android",
                "is_use_trimmer_cut": False,
                "is_use_trimmer_speed": False,
                "is_use_trimmer_adjust": False,
                "is_add_clip": False,
                "is_delete_clip": False,
                "is_use_trimmer_freeze": False,
                "is_use_trimmer_ratio": False,
                "video_volume_value": 100,
                "is_use_camera_filter": 0,
                "is_use_edit_filter": 0,
                "is_use_product_clip": 0,
                "is_use_one_clip": 0,
                "video_time": "60s",
                "is_use_sdk_feature": 1,
            }
        ],
        "beautify_info": [
            {
                "creation_id": creation_id,
                "beautify_version": "normal",
                "smooth_score": 60,
                "whiten_score": 25,
                "face_score": 50,
                "eye_score": 25,
                "clear_score": 50,
                "small_head_score": 10,
                "nose_score": 40,
                "mouth_score": 20,
                "eyebrow_slanted_score": 0,
                "eyebrow_thickness_score": -30,
                "remove_dark_circles_score": 80,
                "remove_nasolabial_folds_score": 100,
                "bright_eyes_score": 0,
                "white_teeth_score": 0,
                "is_edit": 1,
                "rank": 0,
            }
        ],
        "music_info": [
            {
                "creation_id": creation_id,
                "music_id": "",
                "is_trimmed": 0,
                "music_start_time": 0,
                "trim_start": 0,
                "trim_end": 0,
                "music_md5": "",
                "music_volume_value": 0,
                "used_page": "",
            }
        ],
        "magic_info": [
            {
                "creation_id": creation_id,
                "magic_id": "",
                "magic_tab": "",
                "magic_creator_id": "",
                "rank": 0,
            }
        ],
        "effect_info": [],
        "speed_info": [{"creation_id": creation_id, "speed": "1X", "rank": 0}],
        "trimmer_info": [
            {
                "creation_id": creation_id,
                "begin_time": 0,
                "end_time": video_duration,
                "rank": 0,
                "speed_level": "1.0",
            }
        ],
        "timer_info": [{"creation_id": creation_id, "timer_type": "off", "rank": 0}],
        "text_info": [],
        "sticker_info": [],
        "timer_to_pause_info": [{"creation_id": creation_id, "rank": 0}],
        "one_clip_info": [],
    }
    return json.dumps(report, ensure_ascii=False, separators=(",", ":"))


def build_common_content(video: dict[str, Any], username: str, caption: str = "") -> dict[str, Any]:
    duration = video.get("duration", 0)
    return {
        "from_source": "",
        "caption": caption,
        "video": {
            "url": video.get("url"),
            "video_id": video.get("video_id"),
            "cover": video.get("cover"),
            "width": 720,
            "height": 1280,
            "size": video.get("size"),
            "duration": duration,
            "watermark_cover_url": video.get("watermark_cover_url"),
            "skip_cover_check": True,
            "is_ugc_cover": False,
        },
        "music": {
            "music_id": "",
            "type": 3,
            "title": "",
            "url": "",
            "original": True,
            "start": 0,
            "cover": "",
            "duration": duration,
            "author_name": username,
            "soundtracks": [],
        },
        "mentions": [],
        "hashtags": [],
        "post_attr": {"share_to_friends": False},
        "content_source": 0,
        "images": [],
        "content_type": 0,
    }


def parse_products(links: Any) -> list[dict[str, Any]]:
    links_array: list[str] = []
    if isinstance(links, list):
        links_array = [str(link).strip() for link in links if str(link).strip()]
    elif isinstance(links, str) and links.strip():
        links_array = [line.strip() for line in links.splitlines() if line.strip()]

    products = []
    for url in links_array:
        matched = re.search(r"product/(\d+)/(\d+)", url)
        if not matched:
            raise ValueError(f"Invalid product URL format: {url}")
        products.append(
            {
                "custom_name": "",
                "item_id": int(matched.group(2)),
                "shop_id": int(matched.group(1)),
                "source_tab": 2,
                "mcn_campaign_token": "",
                "free_sample_info": {
                    "free_sample_context": "",
                    "need_free_sample_proof": False,
                    "free_sample_proof_status": 0,
                },
            }
        )
    return products


def get_extra(params: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    user_id = str(params.get("user_id", ""))
    proxy = params.get("proxy")
    cookie = params.get("cookie")
    username = params.get("username", "")
    config_country = params.get("configCountry") or {}
    creation_id = str(params.get("creation_id", ""))
    video = params.get("video") or {}

    request_body = {
        "content": build_common_content(video, username, ""),
        "app_info": {
            "system_os": "Android",
            "system_version": "28",
            "app_version": "37329",
            "device_model": "Brand/samsung Model/SM-G950N OSVer/28 Manufacturer/samsung",
        },
        "media_sdk_info": {
            "camera": {"magic": [], "media_type": 2, "text": 0, "magic_type": [], "filter_id": []},
            "edit": [{"media_type": 2, "text": 0, "magic_type": [], "filter_id": []}],
            "effect_ids": [],
            "game_info": "",
            "cover_text_info": "",
            "game_magic_type": 1,
            "ug_reward_context_value": "",
            "use_product_clip": False,
        },
        "media_sdk_report": build_media_sdk_report(creation_id, user_id, int(video.get("duration", 0))),
    }

    url = f"https://sv.shopee.{config_country.get('code', 'ph')}/api/v2/biz/post/precheck"
    _, request_payload, content_length = encode_request_body(request_body)
    data_header = send_shopee_precheck(url, request_body, HEADER_SERVICE_URL)
    request_url = data_header.get("url", url)
    dynamic_headers = dict(data_header.get("headers") or {})

    headers = {
        "User-Agent": OKHTTP_UA,
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
        "host": f"sv.shopee.{config_country.get('code', 'ph')}",
        "content-length": str(content_length),
        "x-sap-type": "1",
        "language": config_country.get("language", "en"),
        "x-shopee-client-timezone": config_country.get("timezone", "Asia/Ho_Chi_Minh"),
        "cache-control": "no-cache, no-store",
        "content-type": "application/json; charset=UTF-8",
        "accept-encoding": "gzip, deflate, br",
        "cookie": normalize_cookie(cookie),
        "referer": "PublishVideoActivity",
        "x-request-id": "b11ba3af51aa8fe59174fb3e071a8b02:0000000000000000:0000000000000000",
        "x-requested-from": "rn",
        "sv-req-timestamp": str(int(time.time())),
    }

    dynamic_headers.pop("User-Agent", None)
    dynamic_headers.pop("x-shopee-client-timezone", None)
    if dynamic_headers:
        headers.update(dynamic_headers)

    session = create_okhttp_session(headers=headers, proxy=proxy, timeout=30.0)
    response = session.post(request_url, data=request_payload)
    payload = response.json()
    extra_context = (payload.get("data") or {}).get("extra_context") or {}
    headers_extra = normalize_response_headers(response.headers)
    return extra_context, headers_extra


def call_create_video(params: dict[str, Any]) -> dict[str, Any]:
    user_id = str(params.get("user_id", ""))
    creation_id = str(params.get("creationId", ""))
    username = params.get("username", "")
    video = params.get("video") or {}
    caption = params.get("caption", "")
    hashtags = params.get("hashtags") or []
    links = params.get("links")
    config_country = params.get("configCountry") or {}
    extra_context = params.get("extra_context") or {}
    cookie = params.get("cookie", "")
    proxy = params.get("proxy")
    headers_extra = params.get("headers_extra") or {}
    ip = params.get("ip")

    try:
        request_body_post = {
            "content": build_common_content(video, username, caption),
            "app_info": {
                "system_os": "Android",
                "system_version": "28",
                "app_version": "37329",
                "device_model": "Brand/samsung Model/SM-G950N OSVer/28 Manufacturer/samsung",
            },
            "media_sdk_info": {
                "camera": {"magic": [], "media_type": 2, "text": 0, "magic_type": [], "filter_id": []},
                "edit": [{"media_type": 2, "text": 0, "magic_type": [], "filter_id": []}],
                "effect_ids": [],
                "game_info": "",
                "cover_text_info": "",
                "game_magic_type": 1,
                "ug_reward_context_value": "",
                "use_product_clip": False,
            },
            "media_sdk_report": build_media_sdk_report(creation_id, user_id, int(video.get("duration", 0))),
            "allow_info": {"allow_stitch": True, "allow_duet": False},
            "extra_context": extra_context,
        }
        request_body_post["content"]["from_source"] = (
            f"creator_id={user_id}&pre_source=content_merge_tab&request_id={creation_id}"
            "&scene_code=merge_tab_for_you_create_button&video_id=LEQNomckCQBptqSCAQAAAA%3D%3D"
        )
        request_body_post["content"]["hashtags"] = hashtags

        products = parse_products(links)
        if products:
            request_body_post["content"]["products"] = products

        url = f"https://sv.shopee.{config_country.get('code', 'ph')}/api/v2/biz/post/create"
        _, request_payload, content_length = encode_request_body(request_body_post)
        data_header = send_shopee_precheck(url, request_body_post, HEADER_SERVICE_URL)
        request_url = data_header.get("url", url)
        dynamic_headers = dict(data_header.get("headers") or {})

        client_id_match = re.search(r"SPC_CLIENTID=([^;]+)", cookie or "")
        client_id = client_id_match.group(1) if client_id_match else "d2%2BvXnyJYKIRy44pv%2B9Uqxp0XjuR1gLjAcWk%2FYWGFf0%3D"
        x_request_id = first_header_value(headers_extra.get("x-request-id"))

        headers = {
            "user-agent": OKHTTP_UA,
            "x-sap-type": "1",
            "Accept": "application/json, text/plain, */*; charset=utf-8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "host": f"sv.shopee.{config_country.get('code', 'ph')}",
            "content-length": str(content_length),
            "language": config_country.get("language", "en"),
            "cache-control": "no-cache, no-store",
            "content-type": "application/json; charset=utf-8",
            "accept-encoding": "gzip, deflate, br",
            "cookie": normalize_cookie(cookie),
            "x-shopee-client-timezone": config_country.get("timezone", "Asia/Ho_Chi_Minh"),
            "x-request-id": x_request_id,
            "x-requested-from": "rn",
            "sv-req-timestamp": str(int(time.time())),
            "client-request-id": f"{uuid.uuid4()}.{int(time.time() * 1000) % 1000}",
            "x-csrftoken": "WxGEACsFQwtOCgE1pcVJ2bL9vFnKE637",
            "Accept-Charset": "utf-8",
        }

        dynamic_headers.pop("User-Agent", None)
        dynamic_headers.pop("x-shopee-client-timezone", None)
        if dynamic_headers:
            headers.update(dynamic_headers)

        client_info = headers.get("client-info")
        if isinstance(client_info, str) and "device_id=" in client_info:
            headers["client-info"] = re.sub(
                r"device_id=[^;]+",
                f"device_id={client_id}",
                client_info,
            )

        session = create_okhttp_session(
            headers=headers,
            proxy=proxy,
            timeout=30.0,
            http_version=SHOPEE_HTTP_VERSION,
        )
        try:
            response = session.post(request_url, data=request_payload)
        except curl_requests.exceptions.ProxyError as exc:
            logging.error(
                "call_create_video proxy failed: ip=%s url=%s proxy=%s error=%s",
                ip,
                request_url,
                mask_proxy_value(proxy),
                exc,
            )
            return {
                "status": 0,
                "message": "Proxy connection failed",
                "error": str(exc),
                "errorType": "proxy_error",
                "ip": ip,
            }
        except Exception as exc:
            logging.error(
                "call_create_video request failed: ip=%s url=%s proxy=%s error=%s",
                ip,
                request_url,
                mask_proxy_value(proxy),
                exc,
            )
            return {
                "status": 0,
                "message": "Request to Shopee failed",
                "error": str(exc),
                "errorType": "request_error",
                "ip": ip,
            }

        try:
            payload = response.json()
        except ValueError as exc:
            logging.error(
                "call_create_video invalid JSON response: ip=%s url=%s status=%s error=%s",
                ip,
                request_url,
                getattr(response, "status_code", None),
                exc,
            )
            return {
                "status": 0,
                "message": "Invalid JSON response from Shopee",
                "error": str(exc),
                "errorType": "invalid_json_response",
                "ip": ip,
            }

        headers_response = normalize_response_headers(response.headers)

        if not payload.get("data"):
            logging.error("[CreatePost] No data in response - IP: %s", ip)
            return {"status": 0, "message": "No data in response", "error": payload.get("data"), "ip": ip}
        if payload.get("code") == 90309999:
            return {
                "status": 0,
                "code": payload.get("code"),
                "message": "Authentication failed - check cookie and caption encoding",
                "error": payload.get("data"),
                "ip": ip,
            }
        if payload.get("code") == 98000300:
            return {
                "status": 0,
                "code": payload.get("code"),
                "message": "Co kha nang tai khoan bi mat gio, hay kiem tra lai",
                "error": payload.get("data"),
                "ip": ip,
            }
        if payload.get("code") == 98001002:
            return {
                "status": 0,
                "code": payload.get("code"),
                "message": "Link san pham khong ton tai",
                "error": payload.get("data"),
                "ip": ip,
            }
        if payload.get("code") == 400003:
            return {
                "status": 0,
                "code": payload.get("code"),
                "message": f"Error 400003: {json.dumps(payload.get('data'), ensure_ascii=False)}",
                "error": payload.get("data"),
                "ip": ip,
            }

        post_id = (payload.get("data") or {}).get("post_id")
        if not post_id:
            return {
                "status": 0,
                "code": payload.get("code"),
                "message": "Error when to post video",
                "error": payload.get("data"),
                "ip": ip,
            }

        return {
            "status": 1,
            "message": "Post created successfully",
            "data": payload.get("data"),
            "postId": post_id,
            "headers_response": headers_response,
            "ip": ip,
        }
    except ValueError as exc:
        return {"status": 0, "message": str(exc), "error": str(exc), "ip": ip}
    except Exception as exc:
        logging.error("call_create_video failed: ip=%s error=%s", ip, exc)
        return {"status": 0, "message": str(exc), "error": str(exc), "errorType": "internal_error", "ip": ip}


def call_api(body: dict[str, Any]) -> dict[str, Any]:
    proxy = body.get("proxy")
    cookie = body.get("cookie", "")
    username = body.get("username", "")
    country = body.get("country", "ph")

    config_country = COUNTRIES.get(country)
    if not config_country:
        return {"status": 0, "message": "Country not found !"}

    user_id_match = re.search(r"SPC_U=(\d+)", cookie)
    user_id = user_id_match.group(1) if user_id_match else None
    if not user_id:
        return {"status": 0, "message": "Cookie invalid !"}

    data_proxy = check_ip_proxy(proxy)
    if not data_proxy.get("status"):
        return {"status": 0, "message": data_proxy.get("message")}

    creation_id = uuid.uuid4().hex
    ip = data_proxy.get("ip")
    extra_context, headers_extra = get_extra(
        {
            "user_id": user_id,
            **body,
            "configCountry": config_country,
            "creation_id": creation_id,
        }
    )

    result: dict[str, Any] | None = None
    for _ in range(3):
        result = call_create_video(
            {
                "user_id": user_id,
                "creationId": creation_id,
                "username": username,
                "video": body.get("video") or {},
                "caption": body.get("caption", ""),
                "hashtags": body.get("hashtags") or [],
                "configCountry": config_country,
                "extra_context": extra_context,
                "cookie": cookie,
                "proxy": proxy,
                "headers_extra": headers_extra,
                "ip": ip,
                "links": body.get("links"),
            }
        )
        if result.get("status") == 1:
            return result
        time.sleep(1)
        logging.info("Retry create video result: %s", result)

    return result or {"status": 0, "message": "Unknown error"}


def build_post_video_task_metadata(body: dict[str, Any] | None = None) -> dict[str, Any]:
    body = body or {}
    cookie = body.get("cookie") if isinstance(body.get("cookie"), str) else ""
    user_id_match = re.search(r"SPC_U=(\d+)", cookie)
    return {
        "country": body.get("country", "ph"),
        "username": body.get("username", ""),
        "userId": user_id_match.group(1) if user_id_match else None,
    }


def process_post_video_task(payload: dict[str, Any]) -> dict[str, Any]:
    return call_api(payload)
