import { useState, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import axios from 'axios'
import { Toaster } from 'react-hot-toast'

import SetupWizard from './components/SetupWizard'
import Dashboard from './components/Dashboard'
import Sidebar from './components/Sidebar'
import Header from './components/Header'
import EmailPanel from './components/EmailPanel'
import ProjectBoard from './components/ProjectBoard'
import TaskList from './components/TaskList'
import HealthMetrics from './components/HealthMetrics'
import Settings from './components/Settings'

function App() {
  const [isSetupComplete, setIsSetupComplete] = useState(null)
  const [darkMode, setDarkMode] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)

  useEffect(() => {
    // Check setup status
    checkSetupStatus()

    // Check dark mode preference
    const darkModePreference = localStorage.getItem('darkMode') === 'true'
    setDarkMode(darkModePreference)
    if (darkModePreference) {
      document.documentElement.classList.add('dark')
    }
  }, [])

  const checkSetupStatus = async () => {
    try {
      const response = await axios.get('/api/setup/status')
      setIsSetupComplete(response.data.is_complete)
    } catch (error) {
      console.error('Failed to check setup status:', error)
      setIsSetupComplete(false)
    }
  }

  const toggleDarkMode = () => {
    const newMode = !darkMode
    setDarkMode(newMode)
    localStorage.setItem('darkMode', newMode)
    if (newMode) {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
  }

  // Loading state
  if (isSetupComplete === null) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">Loading Jarvis...</p>
        </div>
      </div>
    )
  }

  // Setup wizard if not complete
  if (!isSetupComplete) {
    return (
      <>
        <SetupWizard onComplete={() => setIsSetupComplete(true)} />
        <Toaster position="top-right" />
      </>
    )
  }

  // Main application
  return (
    <Router>
      <div className="flex h-screen bg-gray-50 dark:bg-gray-900">
        <Sidebar isOpen={sidebarOpen} />

        <div className="flex-1 flex flex-col overflow-hidden">
          <Header
            darkMode={darkMode}
            toggleDarkMode={toggleDarkMode}
            toggleSidebar={() => setSidebarOpen(!sidebarOpen)}
          />

          <main className="flex-1 overflow-x-hidden overflow-y-auto bg-gray-50 dark:bg-gray-900">
            <div className="container mx-auto px-6 py-8">
              <Routes>
                <Route path="/" element={<Navigate to="/dashboard" />} />
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/emails" element={<EmailPanel />} />
                <Route path="/projects" element={<ProjectBoard />} />
                <Route path="/tasks" element={<TaskList />} />
                <Route path="/health" element={<HealthMetrics />} />
                <Route path="/settings" element={<Settings />} />
              </Routes>
            </div>
          </main>
        </div>

        <Toaster position="top-right" />
      </div>
    </Router>
  )
}

export default App
