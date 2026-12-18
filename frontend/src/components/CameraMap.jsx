import React from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';

const STATUS_COLORS = {
  PROCESSING: '#22c55e',
  ONLINE: '#22c55e',
  ERROR: '#ef4444',
  OFFLINE: '#9ca3af',
};

const CameraMap = ({ cameras = [] }) => {
  const validCameras = cameras.filter(
    (c) => Number.isFinite(Number(c.latitude)) && Number.isFinite(Number(c.longitude))
  );

  const center = validCameras.length > 0
    ? [Number(validCameras[0].latitude), Number(validCameras[0].longitude)]
    : [40.7306, -73.9866];

  return (
    <div className="bg-gray-800 rounded-xl border border-gray-700 p-5 shadow-lg">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-white">Camera Network Map</h3>
        <div className="flex items-center gap-4 text-xs text-gray-400">
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-green-500 inline-block" /> Active
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-gray-400 inline-block" /> Offline
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-red-500 inline-block" /> Error
          </span>
        </div>
      </div>

      <div className="h-[260px] w-full rounded-lg overflow-hidden border border-gray-700">
        <MapContainer center={center} zoom={11} scrollWheelZoom={false} className="h-full w-full z-0">
          <TileLayer
            attribution='&copy; OpenStreetMap contributors'
            url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          />
          {validCameras.map((cam) => {
            const color = STATUS_COLORS[cam.status] || STATUS_COLORS.OFFLINE;
            return (
              <CircleMarker
                key={cam.id}
                center={[Number(cam.latitude), Number(cam.longitude)]}
                radius={9}
                pathOptions={{ color, fillColor: color, fillOpacity: 0.75, weight: 2 }}
              >
                <Popup>
                  <div className="text-xs text-gray-900 space-y-1">
                    <p className="font-bold">{cam.name}</p>
                    <p>{cam.location}</p>
                    <p>Status: <span className="font-semibold">{cam.status}</span></p>
                    <p>Capacity: {cam.capacity} vehicles</p>
                  </div>
                </Popup>
              </CircleMarker>
            );
          })}
        </MapContainer>
      </div>
    </div>
  );
};

export default CameraMap;
