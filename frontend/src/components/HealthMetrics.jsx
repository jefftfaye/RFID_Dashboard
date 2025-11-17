export default function HealthMetrics() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Health & Performance</h1>

      <div className="card">
        <div className="text-center py-12">
          <p className="text-gray-500 dark:text-gray-400 mb-4">
            Whoop integration not configured
          </p>
          <p className="text-sm text-gray-600 dark:text-gray-400">
            Enable Whoop in Settings to see health metrics and smart task scheduling
          </p>
        </div>
      </div>
    </div>
  )
}
