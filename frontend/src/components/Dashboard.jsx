import { useState, useEffect } from 'react'
import axios from 'axios'
import { toast } from 'react-hot-toast'
import {
  EnvelopeIcon,
  CheckCircleIcon,
  FolderIcon,
  ClockIcon,
} from '@heroicons/react/24/outline'

export default function Dashboard() {
  const [morningBrief, setMorningBrief] = useState(null)
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [recentEmails, setRecentEmails] = useState([])
  const [recentTasks, setRecentTasks] = useState([])

  useEffect(() => {
    loadDashboardData()
  }, [])

  const loadDashboardData = async () => {
    try {
      setLoading(true)

      // Load morning brief
      const briefResponse = await axios.get('/api/morning-brief')
      setMorningBrief(briefResponse.data)

      // Load recent emails
      const emailsResponse = await axios.get('/api/emails?limit=5')
      setRecentEmails(emailsResponse.data)

      // Load recent tasks
      const tasksResponse = await axios.get('/api/tasks?status=todo')
      setRecentTasks(tasksResponse.data.slice(0, 5))

    } catch (error) {
      console.error('Failed to load dashboard data:', error)
      toast.error('Failed to load dashboard data')
    } finally {
      setLoading(false)
    }
  }

  const syncEmails = async () => {
    try {
      toast.loading('Syncing emails...')
      await axios.post('/api/emails/sync')
      toast.success('Emails synced successfully')
      loadDashboardData()
    } catch (error) {
      toast.error('Failed to sync emails')
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            Good {getGreeting()}, Boss!
          </h1>
          <p className="text-gray-600 dark:text-gray-400 mt-1">
            {new Date().toLocaleDateString('en-US', {
              weekday: 'long',
              year: 'numeric',
              month: 'long',
              day: 'numeric',
            })}
          </p>
        </div>

        <button
          onClick={syncEmails}
          className="btn btn-primary"
        >
          Sync Now
        </button>
      </div>

      {/* Stats Grid */}
      {morningBrief?.stats && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <StatCard
            icon={EnvelopeIcon}
            label="New Emails"
            value={morningBrief.stats.emails}
            color="blue"
            sublabel={`${morningBrief.stats.urgent_emails} urgent`}
          />
          <StatCard
            icon={CheckCircleIcon}
            label="Pending Tasks"
            value={morningBrief.stats.tasks}
            color="green"
            sublabel={`${morningBrief.stats.high_priority_tasks} high priority`}
          />
          <StatCard
            icon={FolderIcon}
            label="Active Projects"
            value={3}
            color="purple"
          />
          <StatCard
            icon={ClockIcon}
            label="Focus Time"
            value="6h"
            color="orange"
            sublabel="Recommended today"
          />
        </div>
      )}

      {/* Morning Brief */}
      {morningBrief && (
        <div className="card">
          <h2 className="text-xl font-semibold mb-4 flex items-center">
            <span className="mr-2">☀️</span>
            Morning Brief
          </h2>
          <div className="prose dark:prose-invert max-w-none">
            <p className="whitespace-pre-line text-gray-700 dark:text-gray-300">
              {morningBrief.brief}
            </p>
          </div>
        </div>
      )}

      {/* Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Emails */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold">Recent Emails</h2>
            <a href="/emails" className="text-primary-600 hover:text-primary-700 text-sm">
              View all →
            </a>
          </div>

          <div className="space-y-3">
            {recentEmails.map((email) => (
              <div
                key={email.id}
                className="p-3 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 cursor-pointer"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
                      {email.sender}
                    </p>
                    <p className="text-sm text-gray-600 dark:text-gray-400 truncate">
                      {email.subject}
                    </p>
                  </div>
                  {email.is_urgent && (
                    <span className="badge badge-urgent ml-2">Urgent</span>
                  )}
                </div>
              </div>
            ))}

            {recentEmails.length === 0 && (
              <p className="text-gray-500 dark:text-gray-400 text-center py-4">
                No recent emails
              </p>
            )}
          </div>
        </div>

        {/* Recent Tasks */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold">Today's Tasks</h2>
            <a href="/tasks" className="text-primary-600 hover:text-primary-700 text-sm">
              View all →
            </a>
          </div>

          <div className="space-y-3">
            {recentTasks.map((task) => (
              <div
                key={task.id}
                className="p-3 border border-gray-200 dark:border-gray-700 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
              >
                <div className="flex items-center">
                  <input
                    type="checkbox"
                    className="h-4 w-4 text-primary-600 rounded"
                  />
                  <div className="ml-3 flex-1">
                    <p className="text-sm font-medium text-gray-900 dark:text-white">
                      {task.title}
                    </p>
                    {task.due_date && (
                      <p className="text-xs text-gray-500 dark:text-gray-400">
                        Due: {new Date(task.due_date).toLocaleDateString()}
                      </p>
                    )}
                  </div>
                  <PriorityBadge priority={task.priority} />
                </div>
              </div>
            ))}

            {recentTasks.length === 0 && (
              <p className="text-gray-500 dark:text-gray-400 text-center py-4">
                No tasks for today
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

function StatCard({ icon: Icon, label, value, color, sublabel }) {
  const colorClasses = {
    blue: 'bg-blue-500',
    green: 'bg-green-500',
    purple: 'bg-purple-500',
    orange: 'bg-orange-500',
  }

  return (
    <div className="card">
      <div className="flex items-center">
        <div className={`p-3 rounded-lg ${colorClasses[color]}`}>
          <Icon className="w-6 h-6 text-white" />
        </div>
        <div className="ml-4">
          <p className="text-sm text-gray-600 dark:text-gray-400">{label}</p>
          <p className="text-2xl font-semibold text-gray-900 dark:text-white">
            {value}
          </p>
          {sublabel && (
            <p className="text-xs text-gray-500 dark:text-gray-400">{sublabel}</p>
          )}
        </div>
      </div>
    </div>
  )
}

function PriorityBadge({ priority }) {
  const labels = ['Low', 'Medium', 'High', 'Urgent']
  const colors = [
    'bg-gray-100 text-gray-800',
    'bg-blue-100 text-blue-800',
    'bg-orange-100 text-orange-800',
    'bg-red-100 text-red-800',
  ]

  return (
    <span className={`badge ${colors[priority]}`}>
      {labels[priority]}
    </span>
  )
}

function getGreeting() {
  const hour = new Date().getHours()
  if (hour < 12) return 'morning'
  if (hour < 18) return 'afternoon'
  return 'evening'
}
