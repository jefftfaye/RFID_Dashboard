import { useState, useEffect } from 'react'
import axios from 'axios'
import { toast } from 'react-hot-toast'

export default function TaskList() {
  const [tasks, setTasks] = useState([])
  const [filter, setFilter] = useState('todo')

  useEffect(() => {
    loadTasks()
  }, [filter])

  const loadTasks = async () => {
    try {
      const response = await axios.get(`/api/tasks?status=${filter}`)
      setTasks(response.data)
    } catch (error) {
      toast.error('Failed to load tasks')
    }
  }

  const updateStatus = async (taskId, newStatus) => {
    try {
      await axios.patch(`/api/tasks/${taskId}/status?new_status=${newStatus}`)
      toast.success('Task updated')
      loadTasks()
    } catch (error) {
      toast.error('Failed to update task')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Tasks</h1>
        <button className="btn btn-primary">+ New Task</button>
      </div>

      <div className="flex space-x-2">
        {['todo', 'in_progress', 'completed'].map((status) => (
          <button
            key={status}
            onClick={() => setFilter(status)}
            className={`px-4 py-2 rounded-lg ${
              filter === status ? 'bg-primary-600 text-white' : 'btn-secondary'
            }`}
          >
            {status.replace('_', ' ')}
          </button>
        ))}
      </div>

      <div className="space-y-3">
        {tasks.map((task) => (
          <div key={task.id} className="card flex items-center">
            <input
              type="checkbox"
              checked={task.status === 'completed'}
              onChange={(e) =>
                updateStatus(task.id, e.target.checked ? 'completed' : 'todo')
              }
              className="h-5 w-5 text-primary-600 rounded"
            />
            <div className="ml-4 flex-1">
              <h3 className="font-medium">{task.title}</h3>
              {task.description && (
                <p className="text-sm text-gray-600">{task.description}</p>
              )}
            </div>
            <div className="flex space-x-2">
              {task.priority >= 2 && <span className="badge badge-urgent">High</span>}
              {task.due_date && (
                <span className="text-sm text-gray-500">
                  {new Date(task.due_date).toLocaleDateString()}
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
