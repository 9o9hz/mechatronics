"""Optional ROS 2 publisher layer; the collector does not depend on ROS."""

from __future__ import annotations

import math
import threading
from typing import Any, Callable


class NullRosBridge:
    active = False

    def set_context(self, cfg=None, pin_deg=None):
        pass

    def publish_line(self, line: str):
        pass

    def publish_row(self, row: dict[str, float], columns: list[str]):
        pass

    def close(self):
        pass


class RosBridge:
    active = True

    @classmethod
    def create(
        cls,
        send_command: Callable[[str], None],
        *,
        enabled: bool = True,
        fov_deg: float = 15.0,
    ) -> "RosBridge | NullRosBridge":
        if not enabled:
            return NullRosBridge()
        try:
            import rclpy  # noqa: F401
        except ImportError:
            print("ROS 2(rclpy)를 찾지 못해 ROS 없이 계속합니다.")
            return NullRosBridge()
        return cls(send_command, fov_deg=fov_deg)

    def __init__(self, send_command: Callable[[str], None], *, fov_deg: float = 15.0):
        import rclpy
        from geometry_msgs.msg import PointStamped
        from sensor_msgs.msg import Imu, JointState, Range
        from std_msgs.msg import Float64MultiArray, Int32, String

        self.rclpy = rclpy
        self.types = {
            "PointStamped": PointStamped,
            "Imu": Imu,
            "JointState": JointState,
            "Range": Range,
            "Float64MultiArray": Float64MultiArray,
            "Int32": Int32,
            "String": String,
        }
        if not rclpy.ok():
            rclpy.init(args=None)
            self._owns_context = True
        else:
            self._owns_context = False
        self.node = rclpy.create_node("scanner_collector")
        self.pub_raw = self.node.create_publisher(String, "/scanner/raw", 50)
        self.pub_event = self.node.create_publisher(String, "/scanner/event", 20)
        self.pub_row = self.node.create_publisher(Float64MultiArray, "/scanner/row", 50)
        self.pub_imu = self.node.create_publisher(Imu, "/scanner/imu", 50)
        self.pub_joint = self.node.create_publisher(JointState, "/scanner/joint", 50)
        self.pub_count = self.node.create_publisher(Int32, "/scanner/encoder_count", 50)
        self.pub_range = self.node.create_publisher(Range, "/scanner/range", 50)
        self.pub_point = self.node.create_publisher(PointStamped, "/scanner/point", 50)
        self.node.create_subscription(String, "/scanner/cmd", lambda msg: send_command(msg.data), 10)
        self.cfg: dict[str, Any] = {}
        self.pin_deg: float | None = None
        self.fov_rad = math.radians(fov_deg)
        self._thread = threading.Thread(target=rclpy.spin, args=(self.node,), daemon=True)
        self._thread.start()
        print("ROS 2 topics 활성화: /scanner/raw, /scanner/row, /scanner/imu, ...")

    def set_context(self, cfg=None, pin_deg=None):
        if cfg is not None:
            self.cfg = cfg
        if pin_deg is not None:
            self.pin_deg = float(pin_deg)

    def _stamp(self):
        return self.node.get_clock().now().to_msg()

    def publish_line(self, line: str):
        message = self.types["String"]()
        message.data = line
        self.pub_raw.publish(message)
        if line.startswith(("#CFG", "#RUN", "#ERR", "#FAULT", "#ZERO", "#IMU")):
            event = self.types["String"]()
            event.data = line
            self.pub_event.publish(event)

    @staticmethod
    def _finite(value: Any) -> bool:
        try:
            return math.isfinite(float(value))
        except (TypeError, ValueError):
            return False

    def publish_row(self, row: dict[str, float], columns: list[str]):
        stamp = self._stamp()
        values = [float(row.get(column, math.nan)) for column in columns]
        array = self.types["Float64MultiArray"]()
        # Generated ROS sequences do not expose their element class uniformly.
        from std_msgs.msg import MultiArrayDimension

        dimension = MultiArrayDimension()
        dimension.label = ",".join(columns)
        dimension.size = len(values)
        dimension.stride = len(values)
        array.layout.dim = [dimension]
        array.data = values
        self.pub_row.publish(array)

        if all(self._finite(row.get(key)) for key in ("gx", "gy", "gz", "ax", "ay", "az")):
            imu = self.types["Imu"]()
            imu.header.stamp = stamp
            imu.header.frame_id = "scanner_imu"
            imu.orientation_covariance[0] = -1.0
            imu.angular_velocity.x = math.radians(row["gx"])
            imu.angular_velocity.y = math.radians(row["gy"])
            imu.angular_velocity.z = math.radians(row["gz"])
            imu.linear_acceleration.x = row["ax"] * 9.80665
            imu.linear_acceleration.y = row["ay"] * 9.80665
            imu.linear_acceleration.z = row["az"] * 9.80665
            self.pub_imu.publish(imu)

        count = row.get("N")
        counts_per_rev = float(self.cfg.get("COUNTS_PER_REV", 2800.0))
        psi = math.nan
        if self._finite(count):
            count_message = self.types["Int32"]()
            count_message.data = int(round(count))
            self.pub_count.publish(count_message)
            psi = float(count) * 2.0 * math.pi / counts_per_rev
            joint = self.types["JointState"]()
            joint.header.stamp = stamp
            joint.name = ["scan_yaw"]
            joint.position = [psi]
            self.pub_joint.publish(joint)

        if "echo_ok" in row:
            received = row.get("echo_ok") == 1 and self._finite(row.get("distance"))
            range_message = self.types["Range"]()
            range_message.header.stamp = stamp
            range_message.header.frame_id = "scanner_sonar"
            range_message.radiation_type = self.types["Range"].ULTRASOUND
            range_message.field_of_view = self.fov_rad
            range_message.min_range = 0.02
            range_message.max_range = 4.0
            range_message.range = float(row["distance"]) / 100.0 if received else math.inf
            self.pub_range.publish(range_message)
            if received and self.pin_deg is not None and math.isfinite(psi):
                pitch = math.radians(-self.pin_deg)
                distance = float(row["distance"]) / 100.0
                point = self.types["PointStamped"]()
                point.header.stamp = stamp
                point.header.frame_id = "scanner_base"
                point.point.x = distance * math.cos(pitch) * math.cos(psi)
                point.point.y = distance * math.cos(pitch) * math.sin(psi)
                point.point.z = distance * math.sin(pitch)
                self.pub_point.publish(point)

    def close(self):
        if not self.active:
            return
        self.node.destroy_node()
        if self._owns_context and self.rclpy.ok():
            self.rclpy.shutdown()
        self._thread.join(timeout=2)

