# 📘 Jarvis Setup Guide

Complete step-by-step guide to get Jarvis AI Assistant running.

## Prerequisites Check

Before starting, ensure you have:

- [ ] Python 3.9 or higher installed
- [ ] Node.js 18+ installed (for frontend)
- [ ] Git installed
- [ ] API key for Anthropic or OpenAI
- [ ] Gmail and/or Outlook account

Check versions:
```bash
python --version  # Should be 3.9+
node --version    # Should be 18+
```

## Step 1: Initial Setup

### 1.1 Clone and Install

```bash
# Clone the repository
git clone <your-repo-url>
cd RFID_Dashboard

# Run setup wizard
python setup.py
```

The wizard will guide you through:
1. Installing dependencies
2. Choosing AI provider
3. Configuring email accounts
4. Setting up optional integrations

### 1.2 Manual Installation (Alternative)

If you prefer manual setup:

```bash
# Install Python dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use your preferred editor
```

## Step 2: AI Provider Setup

Choose ONE of the following:

### Option A: Anthropic Claude (Recommended)

1. Go to https://console.anthropic.com
2. Sign up or log in
3. Navigate to API Keys
4. Create a new API key
5. Copy the key (starts with `sk-ant-`)
6. Add to `.env`:
   ```env
   ANTHROPIC_API_KEY=sk-ant-your-key-here
   AI_PROVIDER=anthropic
   AI_MODEL=claude-3-5-sonnet-20241022
   ```

### Option B: OpenAI GPT-4

1. Go to https://platform.openai.com/api-keys
2. Sign up or log in
3. Create a new API key
4. Copy the key (starts with `sk-`)
5. Add to `.env`:
   ```env
   OPENAI_API_KEY=sk-your-key-here
   AI_PROVIDER=openai
   AI_MODEL=gpt-4-turbo
   ```

## Step 3: Email Configuration

### 3.1 Gmail Setup

**Step 1: Create Google Cloud Project**

1. Go to https://console.cloud.google.com
2. Create a new project (e.g., "Jarvis Assistant")
3. Enable these APIs:
   - Gmail API
   - Google Tasks API (if using)
   - Google Calendar API (if using)

**Step 2: Create OAuth Credentials**

1. Go to "Credentials" in left sidebar
2. Click "Create Credentials" → "OAuth client ID"
3. Choose "Web application"
4. Add authorized redirect URIs:
   ```
   http://localhost:8000/auth/gmail/callback
   ```
5. Save and copy Client ID and Client Secret

**Step 3: Configure in Jarvis**

Add to `.env`:
```env
GMAIL_ENABLED=true
GMAIL_CLIENT_ID=your-client-id.apps.googleusercontent.com
GMAIL_CLIENT_SECRET=your-client-secret
```

**Step 4: Complete OAuth Flow**

When you first start Jarvis, it will open a browser window to complete Gmail authentication. Click "Allow" to grant permissions.

### 3.2 Outlook/Microsoft 365 Setup

**Step 1: Register App in Azure**

1. Go to https://portal.azure.com
2. Navigate to "Azure Active Directory"
3. Click "App registrations" → "New registration"
4. Name: "Jarvis Assistant"
5. Redirect URI: `http://localhost:8000/auth/outlook/callback`
6. Click "Register"

**Step 2: Configure Permissions**

1. Go to "API permissions"
2. Add these permissions:
   - Microsoft Graph → Mail.Read
   - Microsoft Graph → Mail.Send
   - Microsoft Graph → Calendars.Read
3. Click "Grant admin consent"

**Step 3: Create Client Secret**

1. Go to "Certificates & secrets"
2. Click "New client secret"
3. Save the secret value (only shown once!)

**Step 4: Configure in Jarvis**

Add to `.env`:
```env
OUTLOOK_ENABLED=true
OUTLOOK_CLIENT_ID=your-application-id
OUTLOOK_CLIENT_SECRET=your-client-secret
OUTLOOK_TENANT_ID=your-tenant-id
```

### 3.3 Corporate Email Fallback Methods

If you can't get OAuth working for corporate Outlook:

#### Method 1: Email Forwarding

1. In Outlook, create a rule:
   - Settings → Rules → Add new rule
   - Condition: All emails
   - Action: Forward to `jarvis@yourgmail.com`
   - Enable the rule

2. In Jarvis `.env`:
   ```env
   FORWARD_EMAIL_ENABLED=true
   FORWARD_EMAIL_ADDRESS=jarvis@yourgmail.com
   ```

#### Method 2: Calendar ICS Feed

1. In Outlook Calendar:
   - Right-click calendar → Share → Publish to Web
   - Copy the ICS URL

2. In Jarvis `.env`:
   ```env
   GOOGLE_CALENDAR_ENABLED=true
   GOOGLE_CALENDAR_ICS_URL=https://outlook.office365.com/owa/calendar/...
   ```

This gets meeting invites even without full email access!

## Step 4: Optional Integrations

### 4.1 Google Tasks

If you want task synchronization:

1. Use the same OAuth credentials from Gmail setup
2. In `.env`:
   ```env
   GOOGLE_TASKS_ENABLED=true
   GOOGLE_TASKS_CLIENT_ID=same-as-gmail
   GOOGLE_TASKS_CLIENT_SECRET=same-as-gmail
   ```

### 4.2 Slack Notifications

1. Go to https://api.slack.com/apps
2. Create a new app
3. Enable "Incoming Webhooks"
4. Create a webhook for your channel
5. Copy the webhook URL
6. Add to `.env`:
   ```env
   SLACK_ENABLED=true
   SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
   ```

### 4.3 Discord Notifications

1. Go to your Discord server
2. Server Settings → Integrations → Webhooks
3. Create a webhook
4. Copy the webhook URL
5. Add to `.env`:
   ```env
   DISCORD_ENABLED=true
   DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/YOUR/WEBHOOK
   ```

### 4.4 Whoop Health Tracking

Note: Whoop doesn't have an official API yet. This is a placeholder for future implementation.

```env
WHOOP_ENABLED=false
```

When available, you'll add credentials here.

## Step 5: Start Jarvis

### Development Mode

**Terminal 1: Backend**
```bash
python backend/main.py
# Or: uvicorn backend.main:app --reload
```

**Terminal 2: Frontend**
```bash
cd frontend
npm install
npm run dev
```

Access dashboard at: http://localhost:3000

### Production Mode (Docker)

```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

Access dashboard at: http://localhost:3000

### Linux Service (systemd)

1. Edit `jarvis.service`:
   ```ini
   User=yourusername
   WorkingDirectory=/home/yourusername/RFID_Dashboard
   Environment="PATH=/home/yourusername/venv/bin"
   ExecStart=/home/yourusername/venv/bin/python backend/main.py
   ```

2. Install service:
   ```bash
   sudo cp jarvis.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable jarvis
   sudo systemctl start jarvis
   ```

3. Check status:
   ```bash
   sudo systemctl status jarvis
   ```

## Step 6: First Run

### 6.1 Complete Web Setup

1. Open http://localhost:3000
2. If `.env` is incomplete, setup wizard will appear
3. Follow the wizard steps
4. Test AI connection
5. Complete OAuth flows for email

### 6.2 Verify Email Sources

1. Go to Dashboard
2. Check the header for source status indicators
3. Click "Sync Now" to fetch emails
4. Verify emails appear with correct categories

### 6.3 Test Features

**Test Email Classification:**
1. Go to Emails tab
2. Click "Sync Now"
3. Check that emails are categorized
4. Try drafting a reply (personal emails only)

**Test Task Management:**
1. Go to Tasks tab
2. Create a test task
3. If Google Tasks enabled, check sync

**Test Morning Brief:**
1. Go to Dashboard
2. View the morning brief section
3. Should show summary of emails and tasks

## Troubleshooting

### Issue: "No email sources available"

**Solution:**
1. Check `.env` has correct credentials
2. Complete OAuth flow (browser should open)
3. Check logs: `tail -f logs/jarvis.log`

### Issue: "AI classification failed"

**Solution:**
1. Verify API key in `.env`
2. Check you have API credits
3. Test API key manually

### Issue: "Database locked"

**Solution:**
```bash
# Stop all instances
pkill -f "python backend/main.py"

# Remove database
rm data/jarvis.db

# Restart
python backend/main.py
```

### Issue: Frontend won't connect

**Solution:**
1. Ensure backend is running: http://localhost:8000/api/health
2. Check frontend proxy in `vite.config.js`
3. Try: `npm run dev -- --force`

## Next Steps

Once everything is running:

1. **Customize Filters**: Create custom email filters in Settings
2. **Set Up Projects**: Create your first project
3. **Enable Automations**: Turn on morning briefs and auto-task creation
4. **Configure Notifications**: Add Slack/Discord webhooks
5. **Schedule Tasks**: Let Jarvis optimize your day

## Getting Help

- Check logs: `logs/jarvis.log`
- API docs: http://localhost:8000/docs
- Review configuration: Check `.env` file
- Test endpoints: http://localhost:8000/api/health

---

**Congratulations! Your AI assistant is ready to help manage your work!** 🎉
