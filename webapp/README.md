# AI PM Resume Analyzer - Web Application

Beautiful web interface for the AI PM Resume Analyzer. No command line needed!

## ✨ Features

- 🎨 **Beautiful UI** - Clean, modern interface with drag-and-drop
- 📊 **Real-time Progress** - See analysis progress in real-time
- 💾 **Multiple Formats** - Download reports in HTML, Markdown, or JSON
- ⚙️ **Easy Configuration** - Configure API keys through the web interface
- 🚀 **Fast & Responsive** - Async processing, non-blocking UI
- 🐳 **Docker Ready** - One command deployment

## 🚀 Quick Start

### Option 1: Using Startup Script (Easiest)

```bash
cd webapp
./start.sh
```

Your browser will open automatically to `http://localhost:8080`

### Option 2: Using Docker (Recommended for Production)

```bash
# From project root
docker-compose up
```

Visit `http://localhost:8080` in your browser

### Option 3: Manual Setup

```bash
cd webapp

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start server
cd backend
python main.py
```

## 📖 Usage

1. **Configure API Keys**
   - Click the ⚙️ Settings button
   - Add at least one API key (OpenAI, Anthropic, or Google)
   - Save settings

2. **Upload Resume**
   - Drag & drop a resume file, or click to browse
   - Supported formats: PDF, DOC, DOCX, PNG, JPG

3. **Analyze**
   - Choose your AI provider and model
   - Click "Analyze Resume"
   - Watch real-time progress

4. **View Results**
   - See comprehensive analysis
   - Download reports in multiple formats
   - Analyze another resume

## 🏗️ Architecture

```
webapp/
├── backend/
│   └── main.py          # FastAPI server
├── frontend/
│   ├── templates/
│   │   └── index.html   # Main upload page
│   └── static/
│       ├── app.js       # Frontend logic
│       └── results.html # Results display
├── requirements.txt     # Python dependencies
└── start.sh            # Startup script
```

## 🔧 Configuration

### API Keys

Configure through the web interface Settings panel, or manually edit `.env`:

```env
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=AIza...
DEFAULT_PROVIDER=openai
```

### Server Port

Default port is `8080`. To change:

```python
# In webapp/backend/main.py, line ~450
uvicorn.run(app, host="0.0.0.0", port=8080)  # Change port here
```

## 🐳 Docker Deployment

The application includes Docker support for easy deployment:

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Environment Variables

```yaml
# docker-compose.yml
environment:
  - OPENAI_API_KEY=sk-...
  - ANTHROPIC_API_KEY=sk-ant-...
  - GOOGLE_API_KEY=AIza...
```

## 📡 API Endpoints

### Upload Resume
```
POST /api/upload
Body: multipart/form-data with 'file' field
Returns: { file_id, filename, size, path }
```

### Start Analysis
```
POST /api/analyze?file_id=xxx&provider=openai&model=gpt-5
Returns: { job_id }
```

### Check Status
```
GET /api/status/{job_id}
Returns: { job_id, status, progress, message, result, error }
```

### Download Report
```
GET /api/download/{job_id}/{format}
Formats: html, markdown, json
Returns: File download
```

### Get/Update Settings
```
GET /api/settings
POST /api/settings
```

## 🔒 Security Notes

- API keys are stored in `.env` file (gitignored)
- File uploads limited to 10MB
- Only allowed file types: PDF, DOC, DOCX, PNG, JPG
- CORS enabled for development (restrict in production)

## 🚢 Deploying to Production

### Railway

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Deploy
railway up
```

### Render

1. Create new Web Service
2. Connect your GitHub repo
3. Build Command: `pip install -r requirements.txt && pip install -r webapp/requirements.txt`
4. Start Command: `python webapp/backend/main.py`
5. Add environment variables (API keys)

### Heroku

```bash
# Login
heroku login

# Create app
heroku create my-resume-analyzer

# Set buildpack
heroku buildpacks:set heroku/python

# Deploy
git push heroku feature/web-ui-for-non-tech-users:main

# Set config
heroku config:set OPENAI_API_KEY=sk-...
```

## 🛠️ Development

### Hot Reload

```bash
cd webapp/backend
uvicorn main:app --reload --port 8080
```

### Adding New Features

1. Backend: Add endpoints to `webapp/backend/main.py`
2. Frontend: Update `webapp/frontend/static/app.js`
3. UI: Modify `webapp/frontend/templates/index.html`

### Testing

```bash
# Test API directly
curl http://localhost:8080/health

# Test file upload
curl -X POST -F "file=@test.pdf" http://localhost:8080/api/upload
```

## 📝 TODO

- [ ] Batch upload (analyze multiple resumes)
- [ ] Resume comparison view
- [ ] Analysis history dashboard
- [ ] User authentication
- [ ] Database persistence (currently in-memory)
- [ ] Email reports
- [ ] Custom evaluation frameworks

## 🤝 Contributing

Contributions welcome! The web UI makes this tool accessible to non-technical users.

## 📄 License

MIT License - see ../LICENSE for details

---

Built with ❤️ using FastAPI, vanilla JavaScript, and beautiful CSS
