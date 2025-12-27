#!/usr/bin/env python3
"""
Research Email Generator

AI-powered email generation system using OpenAlex API for publication data
and LLMs (Ollama/HuggingFace) for personalized email content.
"""

import os
import time
import re
import requests
import pandas as pd
from datetime import datetime

# Optional imports
try:
    from huggingface_hub import InferenceClient
    HF_AVAILABLE = True
    print("HuggingFace available")
except ImportError:
    HF_AVAILABLE = False

try:
    import ollama
    OLLAMA_AVAILABLE = True
    print("Ollama available")
except ImportError:
    OLLAMA_AVAILABLE = False


# Configuration - Move sensitive data to .env file
EMAIL = os.getenv("CONTACT_EMAIL", "your.email@example.com")
BASE = "https://api.openalex.org"


class ResearchEmailGenerator:
    """AI-powered research collaboration email generator."""
    
    def __init__(self, hf_api_keys=None, use_ai=True, applicant_info=None):
        self.session = requests.Session()
        self.use_ai = use_ai and (HF_AVAILABLE or OLLAMA_AVAILABLE)
        self.applicant_info = applicant_info or self._default_applicant_info()
        
        # HuggingFace clients
        self.hf_clients = []
        if hf_api_keys and HF_AVAILABLE:
            for key in hf_api_keys:
                try:
                    self.hf_clients.append(InferenceClient(api_key=key))
                except:
                    pass
        
        # Statistics
        self.stats = {
            'total': 0,
            'papers_found': 0,
            'ai_generated': 0,
            'template_generated': 0,
            'skipped': 0
        }
        
        # Email template
        self.email_template = """Subject: Interest in Research Collaboration with Dr. {last_name}

Dear Dr. {last_name},

I hope this email finds you well. I recently came across your research and was particularly intrigued by your recent work: "{paper_title}".

{connection_paragraph}

{applicant_background}

I would be grateful for the opportunity to discuss potential collaboration. I have attached my CV for your review.

Thank you for your time and consideration.

Best regards,
{applicant_name}
Email: {applicant_email}"""

    def _default_applicant_info(self):
        """Default applicant information placeholder."""
        return {
            "name": "Your Name",
            "email": "your.email@example.com",
            "background": "With my background in [your field], I believe I could contribute meaningfully to your research program.",
            "background_short": "[Your brief background for AI prompt]"
        }

    def get_institution_id(self, university):
        """Get OpenAlex institution ID."""
        try:
            r = self.session.get(f"{BASE}/institutions", params={
                "search": university,
                "mailto": EMAIL,
                "per_page": 1
            }, timeout=30)
            
            if r.status_code == 200:
                results = r.json().get("results", [])
                if results:
                    return results[0]["id"].replace("https://openalex.org/", "")
        except:
            pass
        return None

    def get_recent_papers(self, author_name, university=None):
        """Fetch recent publications from OpenAlex API."""
        try:
            # Get institution ID
            inst_id = None
            if university:
                inst_id = self.get_institution_id(university)
            
            # Find author
            r = self.session.get(f"{BASE}/authors", params={
                "search": author_name,
                "mailto": EMAIL,
                "per_page": 5
            }, timeout=30)
            
            if r.status_code != 200:
                return None
            
            authors = r.json().get("results", [])
            if not authors:
                return None
            
            # Filter by institution
            selected_author = None
            if inst_id:
                for author in authors:
                    last_insts = author.get("last_known_institutions", [])
                    for inst in last_insts:
                        if inst_id in inst.get("id", ""):
                            selected_author = author
                            break
                    if selected_author:
                        break
            
            if not selected_author:
                selected_author = authors[0]
            
            author_id = selected_author["id"].replace("https://openalex.org/", "")
            
            # Get recent publications (2024-2025)
            filter_str = f"authorships.author.id:{author_id},publication_year:>2023"
            if inst_id:
                filter_str += f",authorships.institutions.id:{inst_id}"
            
            r = self.session.get(f"{BASE}/works", params={
                "filter": filter_str,
                "sort": "publication_year:desc",
                "per_page": 3,
                "mailto": EMAIL
            }, timeout=30)
            
            if r.status_code != 200:
                return None
            
            works = r.json().get("results", [])
            if not works:
                return None
            
            papers = []
            for work in works:
                title = work.get("title", "")
                year = work.get("publication_year", "")
                
                # Extract abstract
                abstract = ""
                if work.get("abstract_inverted_index"):
                    inv_idx = work["abstract_inverted_index"]
                    try:
                        max_pos = max(max(positions) for positions in inv_idx.values())
                        words = [""] * (max_pos + 1)
                        for word, positions in inv_idx.items():
                            for pos in positions:
                                words[pos] = word
                        abstract = " ".join(words)
                        abstract = re.sub(r'<[^>]+>', '', abstract)
                        abstract = abstract[:400]
                    except:
                        pass
                
                if title:
                    papers.append({
                        "title": title,
                        "abstract": abstract,
                        "year": year
                    })
            
            return papers if papers else None
            
        except Exception as e:
            print(f"   OpenAlex error: {e}")
            return None

    def extract_research_area(self, papers):
        """Extract research area from publication keywords."""
        keywords = {
            "memory": "memory and cognition",
            "alzheimer": "Alzheimer's disease",
            "parkinson": "Parkinson's disease",
            "stroke": "stroke and cerebral ischemia",
            "ischemia": "cerebral ischemia",
            "dopamine": "dopaminergic systems",
            "serotonin": "serotonergic systems",
            "synap": "synaptic mechanisms",
            "plasticity": "neural plasticity",
            "hippocampus": "hippocampal function",
            "amygdala": "amygdala and emotion",
            "cortex": "cortical processing",
            "prefrontal": "prefrontal cortex function",
            "fmri": "neuroimaging",
            "eeg": "electrophysiology",
            "glia": "glial biology",
            "astrocyte": "astrocyte biology",
            "microglia": "microglial function",
            "inflamm": "neuroinflammation",
            "neurodegen": "neurodegeneration",
            "neuroprotect": "neuroprotection",
            "optogenet": "optogenetics",
            "circuit": "neural circuits",
            "connect": "brain connectivity",
        }
        
        text = " ".join([p["title"].lower() + " " + p.get("abstract", "").lower() for p in papers])
        
        for key, area in keywords.items():
            if key in text:
                return area
        
        return "neuroscience research"

    def generate_connection_paragraph(self, papers, research_area):
        """Generate connection paragraph based on research area."""
        connections = {
            "memory": "Your work on memory mechanisms resonates with my interest in understanding how neural circuits encode and retrieve information.",
            "alzheimer": "Your research on Alzheimer's disease aligns with my passion for understanding neurodegenerative mechanisms.",
            "stroke": "Your work on stroke pathophysiology directly connects with my experience in cerebral ischemia research.",
            "ischemia": "Your research on ischemic injury mechanisms aligns closely with my background in neuroprotection studies.",
            "plasticity": "Your investigations into neural plasticity connect with my interest in how the brain adapts to injury.",
            "inflamm": "Your work on neuroinflammation aligns with my interest in immune-brain interactions.",
            "circuit": "Your research on neural circuits resonates with my interest in understanding brain network dynamics.",
        }
        
        for key, connection in connections.items():
            if key in research_area.lower():
                return connection
        
        return "Your research approach offers exciting opportunities that connect with my background in neuroscience."

    def generate_ai_email(self, name, papers, university):
        """Generate personalized email using AI (Ollama or HuggingFace)."""
        
        papers_text = "\n".join([
            f"- {p['title']} ({p['year']})\n  Abstract: {p.get('abstract', 'N/A')[:200]}..."
            for p in papers[:2]
        ])
        
        prompt = f"""Write a professional email to Dr. {name} at {university} expressing interest in research collaboration.

APPLICANT BACKGROUND:
{self.applicant_info.get('background_short', '')}

RESEARCHER'S RECENT WORK:
{papers_text}

REQUIREMENTS:
- 150-180 words
- Express interest in collaboration/joining their research
- Mention ONE specific aspect of their research
- Connect to applicant's background naturally
- Professional but warm tone
- NO bullet points or numbered lists
- Mention that CV is attached
- End with: "Best regards, {self.applicant_info.get('name', 'Your Name')}, Email: {self.applicant_info.get('email', '')}"

Write only the email body (no subject line):"""

        # Try Ollama first (local)
        if OLLAMA_AVAILABLE:
            models = ['llama3.2:3b', 'llama3.2', 'qwen2.5:7b', 'phi3', 'mistral']
            for model in models:
                try:
                    response = ollama.chat(
                        model=model,
                        messages=[{'role': 'user', 'content': prompt}]
                    )
                    result = response['message']['content'].strip()
                    if len(result) > 150:
                        print(f"   AI: Ollama ({model})")
                        last_name = name.split()[-1]
                        return f"Subject: Interest in Research Collaboration with Dr. {last_name}\n\n{result}"
                except:
                    continue
        
        # Try HuggingFace (cloud)
        if self.hf_clients:
            for client in self.hf_clients:
                try:
                    response = client.chat.completions.create(
                        model="Qwen/Qwen2.5-72B-Instruct",
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.7,
                        max_tokens=500
                    )
                    result = response.choices[0].message.content.strip()
                    if len(result) > 150:
                        print(f"   AI: HuggingFace")
                        last_name = name.split()[-1]
                        return f"Subject: Interest in Research Collaboration with Dr. {last_name}\n\n{result}"
                except:
                    continue
        
        return None

    def generate_template_email(self, name, papers):
        """Generate email using template."""
        
        last_name = name.split()[-1]
        
        if papers:
            paper_title = papers[0]["title"]
            research_area = self.extract_research_area(papers)
            connection = self.generate_connection_paragraph(papers, research_area)
        else:
            paper_title = "your research"
            research_area = "neuroscience"
            connection = "Your research approach offers exciting opportunities that connect with my background."
        
        return self.email_template.format(
            last_name=last_name,
            paper_title=paper_title,
            connection_paragraph=connection,
            applicant_background=self.applicant_info.get('background', ''),
            applicant_name=self.applicant_info.get('name', 'Your Name'),
            applicant_email=self.applicant_info.get('email', '')
        )

    def process_researcher(self, name, university):
        """Process a single researcher."""
        
        # Check existing file
        safe_name = "".join(c for c in name if c.isalnum() or c in ' -_').replace(' ', '_')
        filename = f"output/{safe_name}.txt"
        
        if os.path.exists(filename):
            print(f"Skipped: {name} (exists)")
            self.stats['skipped'] += 1
            return None
        
        self.stats['total'] += 1
        print(f"\n{'='*60}")
        print(f"Processing: {name} @ {university}")
        print(f"{'='*60}")
        
        # Fetch publications
        print("   Fetching publications from OpenAlex...")
        papers = self.get_recent_papers(name, university)
        
        if papers:
            self.stats['papers_found'] += 1
            print(f"   Found {len(papers)} recent papers")
            for p in papers:
                print(f"      [{p['year']}] {p['title'][:60]}...")
        else:
            print("   No recent papers found")
        
        # Generate email
        email_content = None
        
        if self.use_ai and papers:
            print("   Generating AI email...")
            email_content = self.generate_ai_email(name, papers, university)
            if email_content:
                self.stats['ai_generated'] += 1
        
        if not email_content:
            print("   Using template...")
            email_content = self.generate_template_email(name, papers)
            self.stats['template_generated'] += 1
        
        # Save
        self.save_email(name, university, email_content)
        
        return email_content

    def save_email(self, name, university, email_content):
        """Save generated email to file."""
        os.makedirs('output', exist_ok=True)
        
        safe_name = "".join(c for c in name if c.isalnum() or c in ' -_').replace(' ', '_')
        filename = f"output/{safe_name}.txt"
        
        content = f"""{'='*70}
NAME: {name}
INSTITUTION: {university}
DATE: {datetime.now().strftime('%Y-%m-%d %H:%M')}
{'='*70}

{email_content}

{'='*70}
"""
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"   Saved: {filename}")

    def process_excel(self, input_file, output_file='results.xlsx'):
        """Process Excel file with researcher list."""
        
        print(f"\n{'='*70}")
        print(f"Loading: {input_file}")
        
        df = pd.read_excel(input_file)
        print(f"Total records: {len(df)}")
        print(f"{'='*70}")
        
        results = []
        
        for idx, row in df.iterrows():
            name = row.get('name', row.get('Name', ''))
            university = row.get('University', row.get('Institution', 'Unknown'))
            
            if not name:
                continue
            
            email = self.process_researcher(name, university)
            
            results.append({
                'Name': name,
                'Institution': university,
                'Email_Generated': 'Yes' if email else 'Skipped',
            })
            
            # Auto-save every 10
            if (idx + 1) % 10 == 0:
                pd.DataFrame(results).to_excel(output_file, index=False)
                print(f"\n   Progress saved ({idx + 1}/{len(df)})")
            
            time.sleep(0.5)  # Rate limit
        
        # Final save
        pd.DataFrame(results).to_excel(output_file, index=False)
        
        self.print_stats()
        
        return results

    def print_stats(self):
        """Print processing statistics."""
        print(f"\n{'='*70}")
        print("STATISTICS")
        print(f"{'='*70}")
        print(f"   Total processed: {self.stats['total']}")
        print(f"   Papers found: {self.stats['papers_found']}")
        print(f"   AI generated: {self.stats['ai_generated']}")
        print(f"   Template used: {self.stats['template_generated']}")
        print(f"   Skipped (existing): {self.stats['skipped']}")
        print(f"{'='*70}\n")


def main():
    """Main execution function."""
    
    # Load API keys from environment variables
    hf_keys = os.getenv("HF_API_KEYS", "").split(",")
    hf_keys = [k.strip() for k in hf_keys if k.strip()]
    
    # Applicant information (customize this)
    applicant_info = {
        "name": "Your Name",
        "email": "your.email@example.com",
        "background": "With my background in [field], including experience with [techniques], I believe I could contribute meaningfully to your research program.",
        "background_short": "MS in [Field], research experience in [area], skills in [techniques]"
    }
    
    generator = ResearchEmailGenerator(
        hf_api_keys=hf_keys,
        use_ai=True,
        applicant_info=applicant_info
    )
    
    # Process Excel file
    generator.process_excel("input_data.xlsx", "results.xlsx")


if __name__ == "__main__":
    main()






































