export default function Settings() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Settings</h1>

      <div className="card">
        <h2 className="text-xl font-semibold mb-4">Configuration</h2>
        <p className="text-gray-600 dark:text-gray-400">
          Settings management coming soon. For now, edit the .env file to update configuration.
        </p>
      </div>

      <div className="card">
        <h2 className="text-xl font-semibold mb-4">Email Sources</h2>
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Gmail</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Personal and business emails
              </p>
            </div>
            <button className="btn btn-secondary text-sm">Configure OAuth</button>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Outlook / Microsoft 365</p>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Corporate email with fallbacks
              </p>
            </div>
            <button className="btn btn-secondary text-sm">Configure OAuth</button>
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="text-xl font-semibold mb-4">Feature Flags</h2>
        <div className="space-y-3">
          <label className="flex items-center justify-between">
            <span>Email Auto-Draft (Personal only)</span>
            <input type="checkbox" className="h-5 w-5 text-primary-600 rounded" />
          </label>
          <label className="flex items-center justify-between">
            <span>Auto-create tasks from emails</span>
            <input type="checkbox" className="h-5 w-5 text-primary-600 rounded" defaultChecked />
          </label>
          <label className="flex items-center justify-between">
            <span>Morning briefing</span>
            <input type="checkbox" className="h-5 w-5 text-primary-600 rounded" defaultChecked />
          </label>
        </div>
      </div>
    </div>
  )
}
