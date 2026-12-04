import os
import re
import time
from google import genai
from google.genai import errors

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]

def read_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def write_file(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

def strip_fences(text):
    text = text.strip()
    text = re.sub(r"^```[a-zA-Z]*\n", "", text)
    text = re.sub(r"\n```$", "", text)
    return text.strip()

def generate_resilient(prompt):
    last_err = None
    for model_name in MODELS:
        for attempt in range(1, 4):
            try:
                res = client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                return res.text
            except errors.APIError as e:
                last_err = e
                print(f"[{model_name}] Attempt {attempt} failed: {e}")
                # Pause 10s, then 20s before retrying temporary 503/429 spikes
                if attempt < 3:
                    time.sleep(10 * attempt)
    raise last_err

def main():
    html = read_file("index.html")
    writer_prompt = read_file(".agents/writer.md")
    editor_prompt = read_file(".agents/editor.md")
    designer_prompt = read_file(".agents/designer.md")
    marketing_prompt = read_file(".agents/marketing.md")
    business_prompt = read_file(".agents/business.md")

    # 1. Writer Agent drafts a new journal entry
    draft_text = generate_resilient(
        f"{writer_prompt}\n\nCurrent index.html:\n{html}\n\nReturn ONLY the new <article class=\"journal-entry\">...</article> HTML snippet."
    )
    new_article = strip_fences(draft_text)

    # 2. Editor Agent refines the draft for safety and accessibility
    edit_text = generate_resilient(
        f"{editor_prompt}\n\nReview and refine this HTML article snippet:\n{new_article}\n\nReturn ONLY the improved <article class=\"journal-entry\">...</article> HTML snippet."
    )
    reviewed_article = strip_fences(edit_text)

    # 3. Designer + Business + Marketing update index.html safely
    site_update_text = generate_resilient(
        f"You are coordinating three specialist agents on index.html:\n"
        f"DESIGNER RULES:\n{designer_prompt}\n\n"
        f"MARKETING RULES:\n{marketing_prompt}\n\n"
        f"BUSINESS RULES:\n{business_prompt}\n\n"
        f"Task: Insert this approved article into <div class=\"journal-grid\" id=\"agent-articles\">, "
        f"update SEO meta tags for the new topic, and ensure the #toolkit copy aligns cleanly without changing any placeholder href links.\n\n"
        f"Approved Article:\n{reviewed_article}\n\n"
        f"Current index.html:\n{html}\n\n"
        f"Return ONLY the complete, valid updated index.html file."
    )
    updated_html = strip_fences(site_update_text)
    if "<!DOCTYPE html>" in updated_html and "</html>" in updated_html:
        write_file("index.html", updated_html)

    # 4. Generate Marketing & Business companion queues
    ops_text = generate_resilient(
        f"{marketing_prompt}\n\n{business_prompt}\n\n"
        f"Based on this newly published article:\n{reviewed_article}\n\n"
        f"Write a concise Markdown report with two sections: '## Social & Newsletter Queue' and '## Business & Product Next Step'."
    )
    with open("AGENT_GROWTH_LOG.md", "a", encoding="utf-8") as log:
        log.write("\n\n---\n\n" + strip_fences(ops_text))

if __name__ == "__main__":
    main()
