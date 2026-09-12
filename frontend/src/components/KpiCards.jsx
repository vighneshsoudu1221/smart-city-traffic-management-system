import React from 'react';
import { Car, Truck, Bike, Activity, AlertTriangle, AlertCircle } from 'lucide-react';

const KpiCard = ({ title, value, icon: Icon, color, subtitle }) => {
  return (
    <div className="bg-gray-800 rounded-xl p-5 border border-gray-700 shadow-lg">
      <div className="flex justify-between items-start">
        <div>
          <p className="text-gray-400 text-sm font-medium mb-1">{title}</p>
          <h3 className="text-2xl font-bold text-white">{value}</h3>
          {subtitle && <p className="text-xs text-gray-500 mt-2">{subtitle}</p>}
        </div>
        <div className={`p-3 rounded-lg bg-gray-900 border border-gray-700`}>
          <Icon className={`w-6 h-6 ${color}`} />
        </div>
      </div>
    </div>
  );
};

const KpiCards = ({ summary }) => {
  if (!summary) return null;

  const getCongestionColor = (level) => {
    switch (level) {
      case 'CRITICAL': return 'text-red-500';
      case 'HIGH': return 'text-orange-500';
      case 'MODERATE': return 'text-yellow-500';
      default: return 'text-green-500';
    }
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
      <KpiCard 
        title="Total Vehicles (Live)" 
        value={summary.total_vehicles || 0} 
        icon={Car} 
        color="text-blue-400"
        subtitle={`Avg Density: ${summary.avg_density || 0}%`}
      />
      <KpiCard 
        title="Current Congestion" 
        value={summary.overall_congestion || 'LOW'} 
        icon={Activity} 
        color={getCongestionColor(summary.overall_congestion)}
        subtitle="Across all cameras"
      />
      <KpiCard 
        title="Active Cameras" 
        value={`${summary.online_cameras || 0} / ${summary.total_cameras || 0}`} 
        icon={Activity} 
        color="text-emerald-400"
        subtitle="System Status"
      />
      <KpiCard 
        title="Heavy Vehicles" 
        value={(summary.buses || 0) + (summary.trucks || 0)} 
        icon={Truck} 
        color="text-purple-400"
        subtitle="Buses & Trucks"
      />
    </div>
  );
};

export default KpiCards;
