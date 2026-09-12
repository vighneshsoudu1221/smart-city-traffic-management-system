import React from 'react';
import { useAuth } from '../context/AuthContext';
import { useSocket } from '../context/SocketContext';
import { LogOut, User as UserIcon, Activity } from 'lucide-react';

const Navbar = () => {
  const { user, logout } = useAuth();
  const { isConnected } = useSocket();

  return (
    <header className="h-16 bg-gray-900 border-b border-gray-800 flex items-center justify-between px-6">
      <div className="flex items-center gap-3">
        <h2 className="text-xl font-semibold text-white">Traffic Command Center</h2>
        <div className="flex items-center px-3 py-1 rounded-full bg-gray-800 border border-gray-700">
          <div className={`w-2 h-2 rounded-full mr-2 ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}></div>
          <span className="text-xs text-gray-300 font-medium">{isConnected ? 'System Live' : 'Disconnected'}</span>
        </div>
      </div>

      <div className="flex items-center gap-6">
        <div className="flex items-center gap-3 border-r border-gray-700 pr-6">
          <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center text-white font-bold">
            {user?.name.charAt(0)}
          </div>
          <div className="flex flex-col">
            <span className="text-sm font-medium text-white leading-tight">{user?.name}</span>
            <span className="text-xs text-gray-400">{user?.role}</span>
          </div>
        </div>
        
        <button 
          onClick={logout}
          className="flex items-center text-gray-400 hover:text-white transition-colors"
        >
          <LogOut className="w-5 h-5 mr-2" />
          <span className="text-sm font-medium">Logout</span>
        </button>
      </div>
    </header>
  );
};

export default Navbar;
