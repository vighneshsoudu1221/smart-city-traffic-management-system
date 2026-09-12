import math
from collections import OrderedDict

class VehicleTracker:
    def __init__(self, max_disappeared=25, max_distance=60):
        self.next_object_id = 1
        self.objects = OrderedDict()       # object_id -> (centroid_x, centroid_y)
        self.object_classes = OrderedDict() # object_id -> class_name
        self.disappeared = OrderedDict()   # object_id -> count of frames disappeared
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance
        self.total_unique_vehicles = 0
        self.vehicle_counts_by_type = {
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0,
            "bicycle": 0
        }

    def register(self, centroid, class_name):
        self.objects[self.next_object_id] = centroid
        self.object_classes[self.next_object_id] = class_name
        self.disappeared[self.next_object_id] = 0

        self.total_unique_vehicles += 1
        if class_name in self.vehicle_counts_by_type:
            self.vehicle_counts_by_type[class_name] += 1
        
        assigned_id = self.next_object_id
        self.next_object_id += 1
        return assigned_id

    def deregister(self, object_id):
        del self.objects[object_id]
        del self.object_classes[object_id]
        del self.disappeared[object_id]

    def reset(self):
        self.next_object_id = 1
        self.objects.clear()
        self.object_classes.clear()
        self.disappeared.clear()
        self.total_unique_vehicles = 0
        self.vehicle_counts_by_type = {k: 0 for k in self.vehicle_counts_by_type}

    def update(self, detections):
        """
        Updates object tracker with current frame detections.
        detections: list of dicts with 'bbox' [x1, y1, x2, y2] and 'class_name'
        Returns list of dicts updated with 'tracking_id'.
        """
        if len(detections) == 0:
            for object_id in list(self.disappeared.keys()):
                self.disappeared[object_id] += 1
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id)
            return []

        input_centroids = []
        input_classes = []
        for det in detections:
            bbox = det["bbox"]
            cx = int((bbox[0] + bbox[2]) / 2.0)
            cy = int((bbox[1] + bbox[3]) / 2.0)
            input_centroids.append((cx, cy))
            input_classes.append(det["class_name"])

        if len(self.objects) == 0:
            for i in range(len(input_centroids)):
                det_id = self.register(input_centroids[i], input_classes[i])
                detections[i]["tracking_id"] = det_id
        else:
            object_ids = list(self.objects.keys())
            object_centroids = list(self.objects.values())

            # Distance matrix between current tracked objects and new detection centroids
            distances = []
            for oc in object_centroids:
                row = []
                for ic in input_centroids:
                    dist = math.hypot(oc[0] - ic[0], oc[1] - ic[1])
                    row.append(dist)
                distances.append(row)

            # Match greedily based on smallest distance
            used_rows = set()
            used_cols = set()

            # Flatten and sort by distance
            flat_indices = []
            for r in range(len(object_ids)):
                for c in range(len(input_centroids)):
                    flat_indices.append((distances[r][c], r, c))
            flat_indices.sort(key=lambda x: x[0])

            for dist, r, c in flat_indices:
                if r in used_rows or c in used_cols:
                    continue

                if dist > self.max_distance:
                    continue

                object_id = object_ids[r]
                self.objects[object_id] = input_centroids[c]
                self.object_classes[object_id] = input_classes[c]
                self.disappeared[object_id] = 0
                detections[c]["tracking_id"] = object_id

                used_rows.add(r)
                used_cols.add(c)

            # Unmatched existing objects
            unused_rows = set(range(len(object_ids))).difference(used_rows)
            for r in unused_rows:
                object_id = object_ids[r]
                self.disappeared[object_id] += 1
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id)

            # Unmatched new detection centroids -> register as new unique vehicles
            unused_cols = set(range(len(input_centroids))).difference(used_cols)
            for c in unused_cols:
                det_id = self.register(input_centroids[c], input_classes[c])
                detections[c]["tracking_id"] = det_id

        return detections
