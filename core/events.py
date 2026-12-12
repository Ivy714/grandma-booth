"""
MQTT 事件發佈模組。
對外提供 integration.py 與 docs/interface.md 約定的函式：
    publish(topic, payload)

斷線或 Mosquitto 未啟動時僅記錄警告，絕不阻塞或中斷遊戲主迴圈。
"""
import json
import logging

import config

log = logging.getLogger("events")

MQTT_HOST = getattr(config, "MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(getattr(config, "MQTT_PORT", 1883))
MQTT_PREFIX = getattr(config, "MQTT_PREFIX", "").strip("/")
MQTT_ENABLED = bool(getattr(config, "MQTT_ENABLED", True))

_client = None
_init_attempted = False


def _get_client():
    global _client, _init_attempted
    if not MQTT_ENABLED:
        return None
    if _client is not None:
        return _client
    if _init_attempted:
        return None
    _init_attempted = True
    try:
        import paho.mqtt.client as mqtt

        if hasattr(mqtt, "CallbackAPIVersion"):
            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        else:
            client = mqtt.Client()
        client.connect_async(MQTT_HOST, MQTT_PORT, keepalive=30)
        client.loop_start()
        _client = client
    except Exception as exc:
        log.warning("MQTT 初始化失敗（略過發佈，不影響遊戲）：%r", exc)
        _client = None
    return _client


def publish(topic, payload):
    """發佈 JSON 訊息至指定 MQTT 主題；失敗時回傳 False 且不拋出例外。"""
    client = _get_client()
    if client is None:
        return False
    full_topic = f"{MQTT_PREFIX}/{topic.lstrip('/')}" if MQTT_PREFIX else topic.lstrip("/")
    try:
        body = json.dumps(payload, ensure_ascii=False)
        info = client.publish(full_topic, body, qos=0)
        return info.rc == 0
    except Exception as exc:
        log.warning("MQTT 發佈 %s 失敗（不影響遊戲）：%r", full_topic, exc)
        return False