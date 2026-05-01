# simulation/drone_sim.py
"""
Drone Telemetry Simulator
Generates realistic flight telemetry data for the monitoring platform.
"""

import math
import random
import time
import threading
from datetime import datetime, timezone


class DroneSimulator:
    """Simulates drone flight telemetry with realistic behavior patterns."""

    # Waypoints defining a circular patrol route (lat, lon)
    WAYPOINTS = [
        (17.3850, 78.4867),   # Hyderabad center
        (17.3900, 78.4920),
        (17.3950, 78.4870),
        (17.3920, 78.4800),
        (17.3870, 78.4780),
        (17.3830, 78.4830),
    ]

    def __init__(self):
        self._lock = threading.Lock()
        self._running = False
        self._thread = None
        self.reset()

    def reset(self):
        """Reset all telemetry to initial state."""
        with self._lock:
            self.altitude = 0.0          # meters (0-500)
            self.speed = 0.0             # km/h (0-120)
            self.battery = 100.0         # percent (0-100)
            self.heading = 0.0           # degrees (0-360)
            self.latitude = 17.3850      # starting lat
            self.longitude = 78.4867     # starting lon
            self.mission_status = "Idle"
            self.signal_strength = 100.0 # percent
            self.temperature = 25.0      # celsius
            self.wind_speed = 5.0        # km/h
            self._mission_time = 0       # seconds since mission start
            self._waypoint_index = 0
            self._target_altitude = 0.0
            self._target_speed = 0.0
            self._tick_count = 0
            self._history = []

    def start_mission(self):
        """Begin a new drone mission."""
        with self._lock:
            if self.mission_status == "Active":
                return {"status": "already_active", "message": "Mission is already in progress"}
            self.mission_status = "Active"
            self._mission_time = 0
            self._target_altitude = random.uniform(100, 350)
            self._target_speed = random.uniform(40, 80)
            self._waypoint_index = 0
            if self.battery <= 5.0:
                self.battery = 100.0
            return {"status": "started", "message": "Mission started successfully"}

    def stop_mission(self):
        """Stop the current mission."""
        with self._lock:
            if self.mission_status == "Idle":
                return {"status": "already_idle", "message": "No active mission to stop"}
            self.mission_status = "Idle"
            self._target_altitude = 0.0
            self._target_speed = 0.0
            return {"status": "stopped", "message": "Mission stopped successfully"}

    def update(self):
        """Advance the simulation by one tick (1 second)."""
        with self._lock:
            self._tick_count += 1

            if self.mission_status == "Active":
                self._mission_time += 1
                self._update_active_mission()
            elif self.mission_status == "Returning":
                self._update_return_to_base()
            else:
                self._update_idle()

            # Record history point
            telemetry = self._build_telemetry_unlocked()
            self._history.append(telemetry)
            if len(self._history) > 120:
                self._history = self._history[-120:]

    def _update_active_mission(self):
        """Update telemetry during active mission."""
        # Altitude — approach target with slight oscillation
        alt_diff = self._target_altitude - self.altitude
        self.altitude += alt_diff * 0.08 + random.uniform(-2, 2)
        self.altitude = max(0, min(500, self.altitude))

        # Speed — approach target speed
        spd_diff = self._target_speed - self.speed
        self.speed += spd_diff * 0.1 + random.uniform(-1.5, 1.5)
        self.speed = max(0, min(120, self.speed))

        # Battery drain — faster at high altitude and speed
        drain_rate = 0.08 + (self.altitude / 500) * 0.04 + (self.speed / 120) * 0.03
        self.battery -= drain_rate
        self.battery = max(0, self.battery)

        # Low battery handling
        if self.battery <= 15.0 and self.battery > 5.0:
            self.mission_status = "Low Battery"
            self._target_altitude = max(50, self._target_altitude * 0.7)
            self._target_speed = max(20, self._target_speed * 0.6)
        elif self.battery <= 5.0:
            self.mission_status = "Returning"
            self._target_altitude = 30.0
            self._target_speed = 20.0

        # Navigate between waypoints
        self._navigate_waypoints()

        # Heading — gradual turn toward next waypoint
        target_wp = self.WAYPOINTS[self._waypoint_index]
        target_heading = self._bearing_to(target_wp[0], target_wp[1])
        heading_diff = (target_heading - self.heading + 540) % 360 - 180
        self.heading += heading_diff * 0.1 + random.uniform(-2, 2)
        self.heading = self.heading % 360

        # Signal strength — slight variation
        self.signal_strength = max(60, min(100, 95 + random.uniform(-5, 5)))

        # Temperature — increases with flight time
        self.temperature = 25 + (self._mission_time / 300) * 8 + random.uniform(-0.5, 0.5)
        self.temperature = min(45, self.temperature)

        # Wind speed — random variation
        self.wind_speed = max(0, min(30, self.wind_speed + random.uniform(-1, 1)))

        # Change target parameters occasionally
        if self._tick_count % 30 == 0:
            self._target_altitude = random.uniform(80, 400)
            self._target_speed = random.uniform(30, 90)

    def _update_return_to_base(self):
        """Return drone to starting position when battery critical."""
        # Descend
        self.altitude = max(0, self.altitude - 5)
        self.speed = max(0, self.speed - 2)
        self.battery -= 0.05
        self.battery = max(0, self.battery)

        # Navigate back to start
        start = self.WAYPOINTS[0]
        dist = self._distance_to(start[0], start[1])
        if dist < 0.001 or self.altitude <= 0:
            self.mission_status = "Idle"
            self.altitude = 0
            self.speed = 0
            self.latitude = start[0]
            self.longitude = start[1]
        else:
            bearing = self._bearing_to(start[0], start[1])
            self.heading = bearing
            move_factor = min(0.0002, dist * 0.1)
            self.latitude += move_factor * math.cos(math.radians(bearing))
            self.longitude += move_factor * math.sin(math.radians(bearing))

    def _update_idle(self):
        """Maintain idle state — drone on ground."""
        self.altitude = max(0, self.altitude - 3) if self.altitude > 0 else 0
        self.speed = max(0, self.speed - 5) if self.speed > 0 else 0
        self.signal_strength = min(100, self.signal_strength + 0.5)
        self.temperature = max(25, self.temperature - 0.1)

    def _navigate_waypoints(self):
        """Move toward current waypoint, advance when close enough."""
        target = self.WAYPOINTS[self._waypoint_index]
        dist = self._distance_to(target[0], target[1])

        if dist < 0.0005:
            self._waypoint_index = (self._waypoint_index + 1) % len(self.WAYPOINTS)
            target = self.WAYPOINTS[self._waypoint_index]

        # Move toward target
        bearing = self._bearing_to(target[0], target[1])
        move_speed = (self.speed / 120) * 0.0003
        self.latitude += move_speed * math.cos(math.radians(bearing))
        self.longitude += move_speed * math.sin(math.radians(bearing))

    def _bearing_to(self, lat, lon):
        """Calculate bearing from current position to target."""
        d_lon = lon - self.longitude
        d_lat = lat - self.latitude
        angle = math.degrees(math.atan2(d_lon, d_lat))
        return angle % 360

    def _distance_to(self, lat, lon):
        """Simple Euclidean distance (sufficient for simulation)."""
        return math.sqrt((lat - self.latitude) ** 2 + (lon - self.longitude) ** 2)

    def get_telemetry(self):
        """Get current telemetry snapshot."""
        with self._lock:
            return self._build_telemetry_unlocked()

    def _build_telemetry_unlocked(self):
        """Build telemetry dict (must hold lock)."""
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "altitude": round(self.altitude, 2),
            "speed": round(self.speed, 2),
            "battery": round(self.battery, 2),
            "heading": round(self.heading, 2),
            "latitude": round(self.latitude, 6),
            "longitude": round(self.longitude, 6),
            "mission_status": self.mission_status,
            "signal_strength": round(self.signal_strength, 2),
            "temperature": round(self.temperature, 2),
            "wind_speed": round(self.wind_speed, 2),
            "mission_time": self._mission_time,
        }

    def get_history(self, points=60):
        """Get historical telemetry data."""
        with self._lock:
            return self._history[-points:]

    def start_background_loop(self, interval=1.0):
        """Start the simulation loop in a background thread."""
        if self._thread and self._thread.is_alive():
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, args=(interval,), daemon=True)
        self._thread.start()

    def stop_background_loop(self):
        """Stop the background simulation loop."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)

    def _loop(self, interval):
        """Background loop that calls update() at fixed intervals."""
        while self._running:
            self.update()
            time.sleep(interval)
