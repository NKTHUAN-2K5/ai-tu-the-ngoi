#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EventBus đơn giản cho VisionMin.AI
"""

from typing import Callable, Dict, List, Any


class EventBus:
    def __init__(self) -> None:
        self._subscribers: Dict[str, List[Callable[[Any], None]]] = {}

    def subscribe(self, event_name: str, handler: Callable[[Any], None]) -> None:
        if event_name not in self._subscribers:
            self._subscribers[event_name] = []
        self._subscribers[event_name].append(handler)

    def publish(self, event_name: str, payload: Any = None) -> None:
        handlers = self._subscribers.get(event_name, [])
        for handler in handlers:
            try:
                handler(payload)
            except Exception as _:
                # Bỏ qua lỗi handler để không chặn các handler khác
                pass


# Sự kiện chuẩn hóa
POSTURE_BAD = "POSTURE_BAD"
FATIGUE_DETECTED = "FATIGUE_DETECTED"
CHATBOT_REPLY_READY = "CHATBOT_REPLY_READY"
# Events to coordinate chat/activity state
CHATBOT_ACTIVE = "CHATBOT_ACTIVE"
CHATBOT_INACTIVE = "CHATBOT_INACTIVE"


