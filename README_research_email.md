# Research Email Generator

AI-powered personalized email generation system for research collaboration outreach. Integrates OpenAlex API for publication data and LLMs (Ollama/HuggingFace) for intelligent content generation.

## Features

- Fetch recent publications via OpenAlex API
- Generate personalized emails using AI (Ollama or HuggingFace)
- Fallback to template-based generation
- Auto-save progress (resume if interrupted)
- Export results to Excel
- Multiple LLM support with automatic failover

## Tech Stack

- Python 3.11
- OpenAlex API (publication data)
- Ollama (local LLM)
- HuggingFace Inference API
- Pandas
- Requests

## Installation

1. Clone the repository:
```bash
git clone https://github.com/Shaghi-T/research-email-generator.git
cd research-email-generator
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. (Optional) Install Ollama for local AI:
```bash
# Visit ollama.ai for installation
ollama pull llama3.2:3b
```

5. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your settings
```

6. Run the tool:
```bash
python research_email_generator.py
```

## Configuration

### Environment Variables (.env)

```bash
# Contact email for API requests
CONTACT_EMAIL=your.email@example.com

# HuggingFace API keys (comma-separated for rotation)
HF_API_KEYS=hf_xxx,hf_yyy,hf_zzz
```

### Applicant Information

Edit in `research_email_generator.py`:

```python
applicant_info = {
    "name": "Your Name",
    "email": "your.email@example.com",
    "background": "Your background description...",
    "background_short": "Brief background for AI prompt"
}
```

## Input Format

Create `input_data.xlsx` with columns:
- `Name` or `name` - Researcher's full name
- `University` or `Institution` - Institution name

## Output

- `output/` folder - Individual email files (.txt)
- `results.xlsx` - Summary of all processed records

## AI Providers

### Ollama (Local - Recommended)
- Runs on your computer
- No internet required after model download
- Free and private
- Supported models: llama3.2, qwen2.5, phi3, mistral

### HuggingFace (Cloud)
- Requires API key
- Uses Qwen2.5-72B-Instruct
- Good for systems without GPU

## Project Structure

```
research-email-generator/
├── research_email_generator.py   # Main script
├── requirements.txt
├── .env.example                  # Environment template
├── .gitignore
├── README.md
└── output/                       # Generated emails
```

## How It Works

1. **Data Fetching**: Queries OpenAlex API for researcher's recent publications
2. **Content Analysis**: Extracts research areas and keywords
3. **AI Generation**: Creates personalized email using LLM
4. **Fallback**: Uses template if AI unavailable
5. **Output**: Saves individual emails and summary

## API Used

- **OpenAlex** (free, no key required): https://api.openalex.org
  - /institutions - Institution lookup
  - /authors - Author search
  - /works - Publication data

## Requirements

```
pandas>=1.5.0
requests>=2.28.0
openpyxl>=3.0.0
huggingface-hub>=0.16.0  # Optional
ollama>=0.1.0            # Optional
```

## Notes

- Respects API rate limits with built-in delays
- Progress saved automatically (can resume)
- Supports multiple HuggingFace keys for rotation

## License

MIT

## Author

Shaghayegh Tamouk
