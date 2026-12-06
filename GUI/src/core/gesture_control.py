import math
import time
from typing import Optional


class FacialGestureEngine:
    """
    Pure landmark-based gesture detector (no camera, no MediaPipe instance, no GUI).
    Uses scale-invariant EAR (Eye Aspect Ratio) and MAR (Mouth Aspect Ratio).
    """

    def __init__(
        self,
        blink_threshold: float = 0.18,
        mar_threshold: float = 0.45,
        cooldown_s: float = 0.60,
    ):
        self.blink_threshold = blink_threshold
        self.mar_threshold = mar_threshold
        self.cooldown_s = cooldown_s
        self._last_trigger_t: float = 0.0

    @staticmethod
    def _eye_aspect_ratio(landmarks, side: str) -> float:
        if side == "left":
            upper, lower = landmarks[159], landmarks[145]
            outer, inner = landmarks[33], landmarks[133]
        else:
            upper, lower = landmarks[386], landmarks[374]
            outer, inner = landmarks[263], landmarks[362]

        v_dist = math.hypot(upper.x - lower.x, upper.y - lower.y)
        h_dist = math.hypot(outer.x - inner.x, outer.y - inner.y)
        return 1.0 if h_dist < 1e-6 else (v_dist / h_dist)

    @staticmethod
    def _mouth_aspect_ratio(landmarks) -> float:
        upper_lip, lower_lip = landmarks[13], landmarks[14]
        left_corner, right_corner = landmarks[61], landmarks[291]

        v_dist = math.hypot(upper_lip.x - lower_lip.x, upper_lip.y - lower_lip.y)
        h_dist = math.hypot(right_corner.x - left_corner.x, right_corner.y - left_corner.y)
        return 0.0 if h_dist < 1e-6 else (v_dist / h_dist)

    def detect(self, landmarks, now: Optional[float] = None) -> Optional[str]:
        """Evaluates shared MediaPipe landmarks and returns a gesture name or None."""
        t = time.monotonic() if now is None else now
        if (t - self._last_trigger_t) < self.cooldown_s:
            return None

        left_closed = self._eye_aspect_ratio(landmarks, "left") < self.blink_threshold
        right_closed = self._eye_aspect_ratio(landmarks, "right") < self.blink_threshold
        mouth_open = self._mouth_aspect_ratio(landmarks) > self.mar_threshold

        gesture = None
        if left_closed and not right_closed:
            gesture = "left_wink"
        elif right_closed and not left_closed:
            gesture = "right_wink"
        elif left_closed and right_closed:
            gesture = "both_blink"
        elif mouth_open:
            gesture = "mouth_open"

        if gesture is not None:
            self._last_trigger_t = t
        return gesture