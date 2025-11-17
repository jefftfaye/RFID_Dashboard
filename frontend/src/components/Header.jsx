import { BellIcon, MoonIcon, SunIcon, Bars3Icon } from '@heroicons/react/24/outline'
import { useState, useEffect } from 'react'
import axios from 'axios'

export default function Header({ darkMode, toggleDarkMode, toggleSidebar }) {
  const [systemStatus, setSystemStatus] = useState(null)
  const [notifications, setNotifications] = useState([])

  useEffect(() => {
    loadSystemStatus()
  }, [])

  const loadSystemStatus = async () => {
    try {
      const response = await axios.get('/api/status')
      setSystemStatus(response.data)
    } catch (error) {
      console.error('Failed to load system status:', error)
    }
  }

  return (
    <header className="bg-white dark:bg-gray-800 shadow-md">
      <div className="flex items-center justify-between px-6 py-4">
        <div className="flex items-center">
          <button
            onClick={toggleSidebar}
            className="text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white"
          >
            <Bars3Icon className="w-6 h-6" />
          </button>

          {systemStatus && (
            <div className="ml-6 flex items-center space-x-4">
              <StatusIndicator
                label="Email"
                status={systemStatus.email_sources?.total_sources > 0}
                confidence={systemStatus.email_sources?.overall_confidence}
              />
              <StatusIndicator
                label="Tasks"
                status={systemStatus.google_tasks}
              />
              <StatusIndicator
                label="AI"
                status={true}
                tooltip={systemStatus.ai_provider}
              />
            </div>
          )}
        </div>

        <div className="flex items-center space-x-4">
          <button
            onClick={toggleDarkMode}
            className="p-2 text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700"
            title={darkMode ? 'Light mode' : 'Dark mode'}
          >
            {darkMode ? (
              <SunIcon className="w-5 h-5" />
            ) : (
              <MoonIcon className="w-5 h-5" />
            )}
          </button>

          <button className="relative p-2 text-gray-600 dark:text-gray-300 hover:text-gray-900 dark:hover:text-white rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700">
            <BellIcon className="w-5 h-5" />
            {notifications.length > 0 && (
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full"></span>
            )}
          </button>
        </div>
      </div>
    </header>
  )
}

function StatusIndicator({ label, status, confidence, tooltip }) {
  const getColor = () => {
    if (!status) return 'bg-red-500'
    if (confidence !== undefined) {
      if (confidence >= 0.8) return 'bg-green-500'
      if (confidence >= 0.5) return 'bg-yellow-500'
      return 'bg-orange-500'
    }
    return 'bg-green-500'
  }

  return (
    <div className="flex items-center" title={tooltip}>
      <span className={`w-2 h-2 rounded-full ${getColor()} mr-2`}></span>
      <span className="text-sm text-gray-600 dark:text-gray-400">{label}</span>
      {confidence !== undefined && (
        <span className="ml-1 text-xs text-gray-500">
          ({Math.round(confidence * 100)}%)
        </span>
      )}
    </div>
  )
}
