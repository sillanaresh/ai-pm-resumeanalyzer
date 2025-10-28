# 🚀 Getting Started with AI PM Resume Analyzer

## For Non-Technical Users (Web Interface)

### Step 1: Launch the Application

Open Terminal (Mac) or Command Prompt (Windows) and run:

```bash
cd path/to/aipm-resume-analyzer
./launch-web-app.sh
```

Or if you have Docker installed:

```bash
docker-compose up
```

### Step 2: Open Your Browser

Visit: **http://localhost:8080**

You'll see a beautiful interface like this:

```
╔════════════════════════════════════════════╗
║  🤖 AI PM Resume Analyzer                 ║
║  Upload a resume and get instant,         ║
║  AI-powered evaluation                    ║
╚════════════════════════════════════════════╝

     ┌─────────────────────────────┐
     │                             │
     │    📄                       │
     │                             │
     │  Drop your resume here      │
     │  or click to browse         │
     │                             │
     │  Supports PDF, DOC, DOCX    │
     │                             │
     └─────────────────────────────┘

     AI Provider: [OpenAI ▼]
     Model: [Default ▼]

     [🚀 Analyze Resume]
```

### Step 3: Configure API Keys (First Time Only)

1. Click the ⚙️ **Settings** button (top right)
2. Add at least ONE API key:
   - **OpenAI**: Get from https://platform.openai.com/api-keys
   - **Anthropic**: Get from https://console.anthropic.com/settings/keys
   - **Google**: Get from https://aistudio.google.com/app/apikey
3. Click **Save Settings**

### Step 4: Upload & Analyze

1. **Drag & drop** your resume onto the upload area
   - OR click to browse and select a file
2. Choose your preferred AI provider
3. Click **"Analyze Resume"**
4. Watch the progress bar in real-time!

```
Analyzing Resume...
████████████████████░░░░░░░░ 70%
Analyzing with OPENAI...
```

### Step 5: View Results

After 30-60 seconds, you'll see:

- **Total Score** (0-60)
- **Decision Badge** (Strong Screen, Screen, Maybe, No Screen)
- **Top 3 Strengths**
- **Top 3 Concerns**
- **6 Pillar Breakdown** with visual scores

### Step 6: Download Reports

Click any download button:
- 📄 **HTML Report** - Beautiful, printable
- 📝 **Markdown** - For documentation
- 💾 **JSON** - For data analysis

---

## For Technical Users (Command Line)

### Quick Start

```bash
# Analyze a resume
./bin/analyze resume.pdf

# Choose specific provider
./bin/analyze resume.pdf --provider anthropic

# Deep analysis (all providers)
./bin/analyze resume.pdf --deep-analysis

# Custom output location
./bin/analyze resume.pdf --output ./reports/
```

### List Available Models

```bash
./bin/analyze --list-models
```

Output:
```
📋 Available Models by Provider:

🔹 OPENAI:
  • gpt-5                              - GPT-5                      $$$
  • gpt-5-mini                         - GPT-5 Mini                 $$
  • gpt-4o                             - GPT-4o                     $

🔹 ANTHROPIC:
  • claude-sonnet-4-5-20250929         - Claude Sonnet 4.5          $$$
  • claude-haiku-4-5                   - Claude Haiku 4.5           $
  • claude-opus-4-1                    - Claude Opus 4.1            $$$$

🔹 GOOGLE:
  • gemini-2.5-pro                     - Gemini 2.5 Pro             $$$
  • gemini-2.5-flash                   - Gemini 2.5 Flash           $
```

---

## Troubleshooting

### "No API key found"

**Solution**: Configure your API keys through Settings (web) or .env file (CLI)

### "Port 8080 already in use"

**Solution**: Stop other apps using port 8080, or change the port in `webapp/backend/main.py`

### "Module not found" errors

**Solution**:
```bash
cd webapp
pip install -r requirements.txt
```

### Docker not starting

**Solution**:
```bash
# Stop and rebuild
docker-compose down
docker-compose up --build
```

### Resume upload fails

**Check**:
- File size < 10MB
- File type is PDF, DOC, DOCX, PNG, or JPG
- Internet connection is active

---

## Next Steps

### For Job Seekers

1. Analyze your own resume
2. Review the concerns and gaps
3. Build projects to address weaknesses
4. Re-analyze after improvements
5. Track your progress over time

### For Hiring Teams

1. Configure your preferred AI provider
2. Set up batch processing workflow
3. Standardize your evaluation criteria
4. Use reports in candidate discussions
5. Track hiring quality over time

---

## Need Help?

- 📖 **Web App Docs**: See `webapp/README.md`
- 🐛 **Report Issues**: https://github.com/abe238/aipm-resume-analyzer/issues
- 💬 **Questions**: Create a GitHub Discussion
- 🌐 **Framework Details**: https://aipmframework.com

---

## What's Inside

### Web Application Files

```
webapp/
├── backend/
│   └── main.py          # FastAPI server (450 lines)
├── frontend/
│   ├── templates/
│   │   └── index.html   # Upload interface
│   └── static/
│       ├── app.js       # Frontend logic
│       └── results.html # Results display
├── requirements.txt     # Dependencies
├── start.sh            # Startup script
└── README.md           # Full documentation
```

### Core Analyzer Files

```
bin/analyze              # Main CLI script (1,100 lines)
templates/
└── output_generator.py  # Report generation (1,900 lines)
```

---

## Cost Estimates

| Provider | Model | Cost per Resume |
|----------|-------|-----------------|
| Google | Gemini 2.5 Flash | $0.10 - $0.15 |
| Anthropic | Claude Haiku 4.5 | $0.15 - $0.25 |
| OpenAI | GPT-5 Mini | $0.20 - $0.30 |
| Google | Gemini 2.5 Pro | $0.25 - $0.30 |
| OpenAI | GPT-5 | $0.40 - $0.50 |
| Anthropic | Claude Sonnet 4.5 | $0.45 - $0.60 |
| Anthropic | Claude Opus 4.1 | $0.50 - $0.70 |

**Recommendation**: Use Gemini Flash or Claude Haiku for high-volume screening, then GPT-5 or Claude Sonnet for finalists.

---

**Built with ❤️ to democratize AI PM hiring standards**

Made the knowledge accessible to everyone, especially those from non-traditional backgrounds.
