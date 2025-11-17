import { useState, useEffect } from 'react'
import axios from 'axios'
import { toast } from 'react-hot-toast'

export default function ProjectBoard() {
  const [projects, setProjects] = useState([])

  useEffect(() => {
    loadProjects()
  }, [])

  const loadProjects = async () => {
    try {
      const response = await axios.get('/api/projects')
      setProjects(response.data)
    } catch (error) {
      toast.error('Failed to load projects')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold">Projects</h1>
        <button className="btn btn-primary">+ New Project</button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {projects.map((project) => (
          <div key={project.id} className="card">
            <h3 className="text-xl font-semibold mb-2">{project.name}</h3>
            <p className="text-gray-600 dark:text-gray-400 text-sm mb-4">
              {project.description}
            </p>

            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span>Progress</span>
                <span>{Math.round(project.progress_percentage)}%</span>
              </div>
              <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                <div
                  className="bg-primary-600 h-2 rounded-full"
                  style={{ width: `${project.progress_percentage}%` }}
                ></div>
              </div>

              {project.client_name && (
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  Client: {project.client_name}
                </p>
              )}
              {project.due_date && (
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  Due: {new Date(project.due_date).toLocaleDateString()}
                </p>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
