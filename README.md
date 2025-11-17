# 🤖 Jarvis AI Assistant

A comprehensive personal AI assistant system with a modern web dashboard that integrates multiple services and provides intelligent automation for business owners managing both corporate and personal work.

## ✨ Features

### 🧠 AI-Powered Intelligence
- **Multi-AI Support**: Choose between Anthropic Claude or OpenAI GPT-4
- **Email Classification**: Automatically categorizes emails (urgent, invoices, RFQs, meetings, etc.)
- **Smart Drafting**: AI-generated email responses for personal emails
- **Morning Briefings**: Daily AI-generated summaries of emails, tasks, and priorities

### 📧 Unified Email Management
- **Multi-Source Support**: Gmail, Outlook/Microsoft 365, and email forwarding fallbacks
- **Corporate Email Fallbacks**:
  - OAuth2 integration
  - Email forwarding rules
  - Calendar ICS feeds for meeting invites
  - Browser extension support (coming soon)
- **Smart Filtering**: AI-based categorization and prioritization
- **Confidence Tracking**: Shows data completeness for each email source

### ✅ Task & Project Management
- **Google Tasks Sync**: Bidirectional synchronization with Google Tasks
- **Project Tracking**: Visual progress indicators and client management
- **Smart Scheduling**: Health-based task scheduling with Whoop integration
- **Auto-Task Creation**: Automatically creates tasks from email action items

### 💪 Health Integration (Optional)
- **Whoop Integration**: Recovery scores, HRV, sleep tracking
- **Smart Scheduling**: Schedule intensive tasks during high-recovery periods
- **Performance Optimization**: Break reminders and workload recommendations

### 🔄 Intelligent Automation
- **Morning Briefs**: Daily email, task, and calendar summaries
- **Invoice Detection**: Auto-detects and queues invoices for review
- **RFQ Handling**: Automatically creates quote tasks from requests
- **Urgent Alerts**: Real-time notifications via Slack, Discord, or Teams

### 🎨 Modern Dashboard
- **React + Tailwind CSS**: Beautiful, responsive interface
- **Dark Mode**: Full dark mode support
- **Real-time Updates**: WebSocket-based live notifications
- **Mobile Responsive**: Works on all devices

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or higher
- Node.js 18+ (for frontend)
- API keys for AI provider (Anthropic or OpenAI)

### Installation

1. **Clone the repository**
```bash
git clone <your-repo-url>
cd RFID_Dashboard
```

2. **Run the setup wizard**
```bash
python setup.py
```

This will:
- Install Python dependencies
- Guide you through configuration
- Set up API keys and credentials
- Test all connections

3. **Start the backend**
```bash
# Development
python backend/main.py

# Or with uvicorn
uvicorn backend.main:app --reload
```

4. **Start the frontend** (in a new terminal)
```bash
cd frontend
npm install
npm run dev
```

5. **Access the dashboard**
Open http://localhost:3000 in your browser

## 🐳 Docker Deployment

For production deployment using Docker:

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

Access the application at http://localhost:3000

## 🔧 Configuration

### Environment Variables

Create a `.env` file based on `.env.example`:

```env
# AI Configuration
ANTHROPIC_API_KEY=your_key_here
AI_PROVIDER=anthropic

# Email
GMAIL_ENABLED=true
GMAIL_CLIENT_ID=your_gmail_client_id
GMAIL_CLIENT_SECRET=your_gmail_client_secret

# For corporate email fallback
FORWARD_EMAIL_ENABLED=true
FORWARD_EMAIL_ADDRESS=jarvis@yourdomain.com

# Features
ENABLE_TASK_AUTO_CREATE=true
ENABLE_MORNING_BRIEF=true
```

### Email Setup

#### Gmail
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project
3. Enable Gmail API
4. Create OAuth 2.0 credentials
5. Add authorized redirect URIs
6. Copy Client ID and Secret to `.env`

#### Outlook/Microsoft 365
1. Register app in [Azure AD](https://portal.azure.com)
2. Add Microsoft Graph API permissions
3. Create client secret
4. Copy Application ID, Tenant ID, and Secret to `.env`

#### Corporate Email Fallbacks

If OAuth doesn't work for corporate email:

**Option 1: Email Forwarding**
1. Set up auto-forwarding rules in Outlook
2. Forward to a monitored Gmail account
3. Enable `FORWARD_EMAIL_ENABLED` in config

**Option 2: Calendar ICS**
1. Publish your Outlook calendar as ICS
2. Add URL to `GOOGLE_CALENDAR_ICS_URL`
3. Gets meeting invites automatically

**Option 3: Browser Extension** (Coming Soon)
- Chrome extension to capture Outlook emails
- Works with Outlook Web Access

## 📊 Dashboard Features

### Main Dashboard
- Daily stats (emails, tasks, projects)
- Morning briefing with AI insights
- Recent emails and tasks
- Health metrics (if Whoop enabled)

### Email Panel
- Unified inbox from all sources
- Filter by category (urgent, RFQ, invoice, etc.)
- AI-generated reply drafting
- Email-to-task conversion

### Projects
- Kanban board view
- Progress tracking
- Client management
- Budget and time tracking

### Tasks
- Drag-and-drop prioritization
- Google Tasks sync
- Smart scheduling based on health
- Bulk operations

## 🔌 Integrations

### Currently Supported
- ✅ Anthropic Claude / OpenAI GPT-4
- ✅ Gmail
- ✅ Outlook/Microsoft 365
- ✅ Google Tasks
- ✅ Google Calendar (ICS)
- ✅ Slack webhooks
- ✅ Discord webhooks
- ✅ Microsoft Teams webhooks

### Coming Soon
- ⏳ QuickBooks integration
- ⏳ Official Whoop API (when available)
- ⏳ Browser extension for Outlook
- ⏳ Mobile app data bridges

## 🏗️ Architecture

```
jarvis-system/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── setup_wizard.py      # Interactive setup
│   ├── email_manager.py     # Multi-source email handling
│   ├── task_manager.py      # Task & project management
│   ├── automation_engine.py # Background automation
│   ├── ai_brain.py          # AI integration
│   ├── whoop_integration.py # Health tracking
│   └── database/
│       └── models.py        # SQLAlchemy models
├── frontend/
│   └── src/
│       ├── App.jsx          # Main React app
│       └── components/      # React components
├── config/
│   └── settings.py          # Configuration management
├── .env                     # Environment variables
└── docker-compose.yml       # Docker deployment
```

## 🔐 Security

- **Encrypted Credentials**: All API keys stored encrypted
- **OAuth2**: Preferred authentication method
- **Rate Limiting**: Built-in API rate limiting
- **Audit Logs**: All automated actions logged
- **Data Separation**: Corporate and personal data handled separately
- **Read-only Corporate**: Corporate emails kept read-only by default

## 🛠️ Development

### Running Tests
```bash
pytest
```

### Code Formatting
```bash
black backend/
```

### Type Checking
```bash
mypy backend/
```

## 📝 API Documentation

Once running, access API documentation at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🐛 Troubleshooting

### Email sync not working
- Check API credentials in `.env`
- Verify OAuth tokens are valid
- Check logs in `logs/jarvis.log`

### AI responses failing
- Verify API key is correct
- Check API quota/credits
- Review logs for detailed errors

### Database errors
- Delete `data/jarvis.db` to reset
- Run migrations if schema changed

### Frontend not connecting to backend
- Ensure backend is running on port 8000
- Check CORS settings
- Verify proxy configuration in `vite.config.js`

## 🤝 Contributing

This is a personal project, but suggestions are welcome! Please open an issue to discuss proposed changes.

## 📄 License

MIT License - feel free to use and modify for your own needs.

## 🙏 Acknowledgments

- Built with FastAPI, React, and Tailwind CSS
- AI powered by Anthropic Claude and OpenAI
- Icons by Heroicons

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review logs in `logs/jarvis.log`
3. Open an issue on GitHub

## 🗺️ Roadmap

- [ ] Mobile app (React Native)
- [ ] Voice commands
- [ ] Calendar integration improvements
- [ ] QuickBooks invoicing automation
- [ ] Custom plugin system
- [ ] Multi-user support
- [ ] Advanced reporting
- [ ] Browser extensions for corporate email
- [ ] OCR for email screenshots

---

**Made with ❤️ for busy entrepreneurs who need a smart assistant**
