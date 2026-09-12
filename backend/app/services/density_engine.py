from app.models.traffic_record import CongestionLevel

class DensityEngine:
    def __init__(self, default_capacity=30):
        self.default_capacity = default_capacity

    def calculate_density(self, vehicle_count, capacity=None):
        """
        Calculates traffic density percentage based on detected vehicle count and road capacity.
        density = (vehicle_count / capacity) * 100
        """
        cap = capacity if (capacity is not None and capacity > 0) else self.default_capacity
        density = (vehicle_count / float(cap)) * 100.0
        return min(round(density, 1), 150.0)  # Cap max display at 150%

    def classify_congestion(self, density):
        """
        Classifies congestion level based on calculated density:
        0 - 30%   -> LOW
        31 - 60%  -> MODERATE
        61 - 80%  -> HIGH
        81 - 100%+ -> CRITICAL
        """
        if density <= 30.0:
            return CongestionLevel.LOW
        elif density <= 60.0:
            return CongestionLevel.MODERATE
        elif density <= 80.0:
            return CongestionLevel.HIGH
        else:
            return CongestionLevel.CRITICAL
