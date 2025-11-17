import { useState } from 'react'
import axios from 'axios'
import { toast } from 'react-hot-toast'

export default function SetupWizard({ onComplete }) {
  const [step, setStep] = useState(1)
  const [config, setConfig] = useState({
    ai_provider: 'anthropic',
    ai_api_key: '',
    gmail_enabled: false,
    outlook_enabled: false,
    google_tasks_enabled: false,
  })
  const [testing, setTesting] = useState(false)

  const handleNext = () => {
    if (step === 1 && !config.ai_api_key) {
      toast.error('Please enter an API key')
      return
    }
    setStep(step + 1)
  }

  const handleComplete = async () => {
    try {
      setTesting(true)
      toast.loading('Testing configuration...')

      const response = await axios.post('/api/setup/configure', config)

      if (response.data.success) {
        toast.success('Setup complete! Reloading...')
        setTimeout(() => {
          window.location.reload()
        }, 1500)
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Setup failed')
    } finally {
      setTesting(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-500 to-primary-700 flex items-center justify-center p-4">
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-2xl max-w-2xl w-full p-8">
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-900 dark:text-white mb-2">
            🤖 Welcome to Jarvis
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Let's set up your AI assistant
          </p>
        </div>

        {/* Progress bar */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-2">
            {[1, 2, 3].map((s) => (
              <div
                key={s}
                className={`flex-1 h-2 rounded-full mx-1 ${
                  s <= step ? 'bg-primary-600' : 'bg-gray-300'
                }`}
              ></div>
            ))}
          </div>
          <div className="text-center text-sm text-gray-600 dark:text-gray-400">
            Step {step} of 3
          </div>
        </div>

        {/* Step 1: AI Provider */}
        {step === 1 && (
          <div className="space-y-6">
            <h2 className="text-2xl font-semibold text-gray-900 dark:text-white">
              Choose Your AI Provider
            </h2>

            <div className="space-y-4">
              <label className="flex items-center p-4 border-2 border-gray-300 dark:border-gray-600 rounded-lg cursor-pointer hover:border-primary-500">
                <input
                  type="radio"
                  name="ai_provider"
                  value="anthropic"
                  checked={config.ai_provider === 'anthropic'}
                  onChange={(e) =>
                    setConfig({ ...config, ai_provider: e.target.value })
                  }
                  className="h-4 w-4 text-primary-600"
                />
                <div className="ml-4">
                  <p className="font-medium text-gray-900 dark:text-white">
                    Anthropic Claude (Recommended)
                  </p>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    More natural conversations and better email drafting
                  </p>
                </div>
              </label>

              <label className="flex items-center p-4 border-2 border-gray-300 dark:border-gray-600 rounded-lg cursor-pointer hover:border-primary-500">
                <input
                  type="radio"
                  name="ai_provider"
                  value="openai"
                  checked={config.ai_provider === 'openai'}
                  onChange={(e) =>
                    setConfig({ ...config, ai_provider: e.target.value })
                  }
                  className="h-4 w-4 text-primary-600"
                />
                <div className="ml-4">
                  <p className="font-medium text-gray-900 dark:text-white">
                    OpenAI GPT-4
                  </p>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Powerful and versatile AI model
                  </p>
                </div>
              </label>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                API Key
              </label>
              <input
                type="password"
                value={config.ai_api_key}
                onChange={(e) =>
                  setConfig({ ...config, ai_api_key: e.target.value })
                }
                placeholder={
                  config.ai_provider === 'anthropic'
                    ? 'sk-ant-...'
                    : 'sk-...'
                }
                className="input"
              />
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                Get your key from{' '}
                {config.ai_provider === 'anthropic' ? (
                  <a
                    href="https://console.anthropic.com"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-primary-600 hover:underline"
                  >
                    Anthropic Console
                  </a>
                ) : (
                  <a
                    href="https://platform.openai.com/api-keys"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-primary-600 hover:underline"
                  >
                    OpenAI Platform
                  </a>
                )}
              </p>
            </div>
          </div>
        )}

        {/* Step 2: Email Configuration */}
        {step === 2 && (
          <div className="space-y-6">
            <h2 className="text-2xl font-semibold text-gray-900 dark:text-white">
              Connect Email Accounts
            </h2>
            <p className="text-gray-600 dark:text-gray-400">
              You can skip this and configure later in Settings
            </p>

            <div className="space-y-4">
              <label className="flex items-center p-4 border-2 border-gray-300 dark:border-gray-600 rounded-lg">
                <input
                  type="checkbox"
                  checked={config.gmail_enabled}
                  onChange={(e) =>
                    setConfig({ ...config, gmail_enabled: e.target.checked })
                  }
                  className="h-4 w-4 text-primary-600 rounded"
                />
                <div className="ml-4">
                  <p className="font-medium text-gray-900 dark:text-white">
                    Gmail
                  </p>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Personal and business emails
                  </p>
                </div>
              </label>

              <label className="flex items-center p-4 border-2 border-gray-300 dark:border-gray-600 rounded-lg">
                <input
                  type="checkbox"
                  checked={config.outlook_enabled}
                  onChange={(e) =>
                    setConfig({ ...config, outlook_enabled: e.target.checked })
                  }
                  className="h-4 w-4 text-primary-600 rounded"
                />
                <div className="ml-4">
                  <p className="font-medium text-gray-900 dark:text-white">
                    Outlook / Microsoft 365
                  </p>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Corporate email with fallback support
                  </p>
                </div>
              </label>
            </div>

            <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
              <p className="text-sm text-blue-800 dark:text-blue-300">
                <strong>Note:</strong> OAuth configuration will be completed in the
                Settings page after initial setup.
              </p>
            </div>
          </div>
        )}

        {/* Step 3: Optional Features */}
        {step === 3 && (
          <div className="space-y-6">
            <h2 className="text-2xl font-semibold text-gray-900 dark:text-white">
              Optional Features
            </h2>

            <div className="space-y-4">
              <label className="flex items-center p-4 border-2 border-gray-300 dark:border-gray-600 rounded-lg">
                <input
                  type="checkbox"
                  checked={config.google_tasks_enabled}
                  onChange={(e) =>
                    setConfig({
                      ...config,
                      google_tasks_enabled: e.target.checked,
                    })
                  }
                  className="h-4 w-4 text-primary-600 rounded"
                />
                <div className="ml-4">
                  <p className="font-medium text-gray-900 dark:text-white">
                    Google Tasks Integration
                  </p>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Sync tasks with Google Tasks
                  </p>
                </div>
              </label>

              <label className="flex items-center p-4 border-2 border-gray-300 dark:border-gray-600 rounded-lg">
                <input
                  type="checkbox"
                  checked={config.whoop_enabled}
                  onChange={(e) =>
                    setConfig({ ...config, whoop_enabled: e.target.checked })
                  }
                  className="h-4 w-4 text-primary-600 rounded"
                />
                <div className="ml-4">
                  <p className="font-medium text-gray-900 dark:text-white">
                    Whoop Health Tracking
                  </p>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Smart task scheduling based on recovery
                  </p>
                </div>
              </label>
            </div>

            <div className="bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-4">
              <p className="text-sm text-green-800 dark:text-green-300">
                All features can be configured later in Settings!
              </p>
            </div>
          </div>
        )}

        {/* Buttons */}
        <div className="flex justify-between mt-8">
          {step > 1 && (
            <button
              onClick={() => setStep(step - 1)}
              className="btn btn-secondary"
              disabled={testing}
            >
              Back
            </button>
          )}

          <div className="ml-auto">
            {step < 3 ? (
              <button onClick={handleNext} className="btn btn-primary">
                Next
              </button>
            ) : (
              <button
                onClick={handleComplete}
                className="btn btn-primary"
                disabled={testing}
              >
                {testing ? 'Testing...' : 'Complete Setup'}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
