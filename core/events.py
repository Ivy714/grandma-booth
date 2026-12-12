
"""
MQTT 事件發佈模組。
連線完成前暫存訊息，避免首次遊戲事件遺失。
MQTT 斷線不影響遊戲主迴圈。
"""
import json
import logging
import threading
from collections import deque

import config

log = logging.getLogger("events")

MQTT_HOST = getattr(config, "MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(getattr(config, "MQTT_PORT", 1883))
MQTT_PREFIX = getattr(config, "MQTT_PREFIX", "").strip("/")
MQTT_ENABLED = bool(getattr(config, "MQTT_ENABLED", True))

_client = None
_init_attempted = False
_connected = False
_pending = deque(maxlen=100)
_lock = threading.RLock()


def _on_connect(client, userdata, flags, reason_code, properties=None):
    global _connected

    with _lock:
        _connected = reason_code == 0

        if not _connected:
            log.warning("MQTT 連線失敗：%s", reason_code)
            return

        log.info("MQTT 連線成功")

        while _pending:
            topic, body = _pending[0]
            info = client.publish(topic, body, qos=0)

            if info.rc != 0:
                _connected = False
                break

            _pending.popleft()


def _on_disconnect(client, userdata, *args):
    global _connected

    with _lock:
        _connected = False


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

        client.on_connect = _on_connect
        client.on_disconnect = _on_disconnect

        client.reconnect_delay_set(min_delay=1, max_delay=10)
        client.connect_async(MQTT_HOST, MQTT_PORT, keepalive=30)
        client.loop_start()

        _client = client

    except Exception as exc:
        log.warning("MQTT 初始化失敗：%r", exc)
        _client = None

    return _client


def publish(topic, payload):
    """發佈或暫存 JSON 訊息，不中斷遊戲。"""

    if not MQTT_ENABLED:
        return False

    try:
        full_topic = topic.lstrip("/")

        if MQTT_PREFIX:
            full_topic = f"{MQTT_PREFIX}/{full_topic}"

        body = json.dumps(payload, ensure_ascii=False)

        with _lock:
            client = _get_client()

            if client is None:
                return False

            if _connected:
                info = client.publish(full_topic, body, qos=0)

                if info.rc == 0:
                    return True

            _pending.append((full_topic, body))
            return False

    except Exception as exc:
        log.warning("MQTT 發佈失敗（不影響遊戲）：%r", exc)
        return False
