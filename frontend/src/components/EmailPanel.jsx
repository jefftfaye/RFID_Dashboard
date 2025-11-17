import { useState, useEffect } from 'react'
import axios from 'axios'
import { toast } from 'react-hot-toast'

export default function EmailPanel() {
  const [emails, setEmails] = useState([])
  const [filter, setFilter] = useState('all')
  const [loading, setLoading] = useState(true)
  const [selectedEmail, setSelectedEmail] = useState(null)

  useEffect(() => {
    loadEmails()
  }, [filter])

  const loadEmails = async () => {
    try {
      setLoading(true)
      let url = '/api/emails?limit=50'
      if (filter !== 'all') {
        url += `&category=${filter}`
      }
      const response = await axios.get(url)
      setEmails(response.data)
    } catch (error) {
      toast.error('Failed to load emails')
    } finally {
      setLoading(false)
    }
  }

  const draftReply = async (emailId) => {
    try {
      toast.loading('Drafting reply...')
      const response = await axios.post(`/api/emails/${emailId}/draft-reply`)
      toast.success('Reply drafted!')
      setSelectedEmail({
        ...selectedEmail,
        draft: response.data.draft,
      })
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to draft reply')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
          Emails
        </h1>
        <button
          onClick={() => {
            axios.post('/api/emails/sync')
            loadEmails()
          }}
          className="btn btn-primary"
        >
          Sync Now
        </button>
      </div>

      {/* Filters */}
      <div className="flex space-x-2 overflow-x-auto">
        {['all', 'urgent', 'rfq', 'invoice', 'meeting', 'project'].map(
          (filterOption) => (
            <button
              key={filterOption}
              onClick={() => setFilter(filterOption)}
              className={`px-4 py-2 rounded-lg font-medium whitespace-nowrap ${
                filter === filterOption
                  ? 'bg-primary-600 text-white'
                  : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300'
              }`}
            >
              {filterOption.charAt(0).toUpperCase() + filterOption.slice(1)}
            </button>
          )
        )}
      </div>

      {/* Email List */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* List */}
        <div className="lg:col-span-1 card max-h-[600px] overflow-y-auto">
          {loading ? (
            <div className="text-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto"></div>
            </div>
          ) : emails.length === 0 ? (
            <p className="text-gray-500 dark:text-gray-400 text-center py-8">
              No emails found
            </p>
          ) : (
            <div className="space-y-2">
              {emails.map((email) => (
                <div
                  key={email.id}
                  onClick={() => setSelectedEmail(email)}
                  className={`p-3 rounded-lg cursor-pointer transition-colors ${
                    selectedEmail?.id === email.id
                      ? 'bg-primary-100 dark:bg-primary-900'
                      : 'hover:bg-gray-100 dark:hover:bg-gray-700'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
                        {email.sender}
                      </p>
                      <p className="text-sm text-gray-600 dark:text-gray-400 truncate">
                        {email.subject}
                      </p>
                      <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">
                        {new Date(email.received_at).toLocaleString()}
                      </p>
                    </div>
                    <div className="flex flex-col items-end space-y-1 ml-2">
                      {email.is_urgent && (
                        <span className="badge badge-urgent">Urgent</span>
                      )}
                      {email.is_corporate && (
                        <span className="badge bg-purple-100 text-purple-800">
                          Corporate
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Detail */}
        <div className="lg:col-span-2 card">
          {selectedEmail ? (
            <div className="space-y-4">
              <div>
                <h2 className="text-2xl font-semibold text-gray-900 dark:text-white">
                  {selectedEmail.subject}
                </h2>
                <p className="text-gray-600 dark:text-gray-400">
                  From: {selectedEmail.sender}
                </p>
                <p className="text-sm text-gray-500 dark:text-gray-500">
                  {new Date(selectedEmail.received_at).toLocaleString()}
                </p>
              </div>

              <div className="flex space-x-2">
                <span className={`badge badge-${selectedEmail.is_urgent ? 'urgent' : 'normal'}`}>
                  {selectedEmail.category}
                </span>
                {selectedEmail.is_corporate && (
                  <span className="badge bg-purple-100 text-purple-800">
                    Corporate
                  </span>
                )}
              </div>

              <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
                <h3 className="font-semibold mb-2">Preview:</h3>
                <p className="text-gray-700 dark:text-gray-300 whitespace-pre-line">
                  {selectedEmail.preview}
                </p>
              </div>

              <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
                <button
                  onClick={() => draftReply(selectedEmail.id)}
                  className="btn btn-primary"
                  disabled={selectedEmail.is_corporate}
                >
                  {selectedEmail.is_corporate
                    ? 'Auto-draft disabled for corporate emails'
                    : 'Draft Reply with AI'}
                </button>
              </div>

              {selectedEmail.draft && (
                <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
                  <h3 className="font-semibold mb-2">AI-Generated Draft:</h3>
                  <div className="bg-gray-100 dark:bg-gray-700 p-4 rounded-lg">
                    <p className="text-gray-700 dark:text-gray-300 whitespace-pre-line">
                      {selectedEmail.draft}
                    </p>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-12 text-gray-500 dark:text-gray-400">
              Select an email to view details
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
