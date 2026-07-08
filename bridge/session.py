"""HALO 会话管理

管理每个眼镜设备的对话历史和上下文。
"""

import time
from collections import OrderedDict
from dataclasses import dataclass, field
from threading import Lock
from typing import Optional


@dataclass
class Session:
    """单个 HALO 会话"""
    session_id: str
    created_at: float = field(default_factory=time.time)
    last_active: float = field(default_factory=time.time)
    history: list[dict] = field(default_factory=list)  # [{"role": "...", "content": "..."}]
    max_history: int = 20

    def add_message(self, role: str, content: str):
        self.history.append({"role": role, "content": content})
        if len(self.history) > self.max_history:
            # 保留 system prompt（如果有的话），裁剪最早的对话
            cut = self.history[1:] if self.history[0].get("role") == "system" else self.history
            self.history = [self.history[0]] + cut[-(self.max_history - 1):] if self.history[0].get("role") == "system" else cut[-self.max_history:]
        self.last_active = time.time()

    def get_messages(self) -> list[dict]:
        """获取当前对话历史"""
        return list(self.history)

    def clear(self):
        """清除历史（保留 system prompt）"""
        sys_msg = self.history[0] if self.history and self.history[0].get("role") == "system" else None
        self.history = [sys_msg] if sys_msg else []


class SessionManager:
    """会话管理器（线程安全）"""

    def __init__(self, max_sessions: int = 1000, session_ttl: int = 3600):
        self._sessions: OrderedDict[str, Session] = OrderedDict()
        self._lock = Lock()
        self._max_sessions = max_sessions
        self._session_ttl = session_ttl

    def get_or_create(self, session_id: str, max_history: int = 20) -> Session:
        with self._lock:
            self._evict_expired()
            if session_id not in self._sessions:
                if len(self._sessions) >= self._max_sessions:
                    self._sessions.popitem(last=False)
                self._sessions[session_id] = Session(session_id=session_id, max_history=max_history)
            return self._sessions[session_id]

    def delete(self, session_id: str):
        with self._lock:
            self._sessions.pop(session_id, None)

    def _evict_expired(self):
        now = time.time()
        expired = [sid for sid, s in self._sessions.items() if now - s.last_active > self._session_ttl]
        for sid in expired:
            del self._sessions[sid]
