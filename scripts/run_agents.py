import os
import re
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-3.5-flash-lite"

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

def main():
    html = read_file("index.html")
    writer_prompt = read_file(".agents/writer.md")
    editor_prompt = read_file(".agents/editor.md")
    designer_prompt = read_file(".agents/designer.md")
    marketing_prompt = read_file(".agents/marketing.md")
    business_prompt = read_file(".agents/business.md")

    # 1. Writer Agent drafts a new journal entry
    draft_res = client.models.generate_content(
        model=MODEL,
        contents=f"{writer_prompt}\n\nCurrent index.html:\n{html}\n\nReturn ONLY the new <article class=\"journal-entry\">...</article> HTML snippet."
    )
    new_article = strip_fences(draft_res.text)

    # 2. Editor Agent refines the draft for safety and accessibility
    edit_res = client.models.generate_content(
        model=MODEL,
        contents=f"{editor_prompt}\n\nReview and refine this HTML article snippet:\n{new_article}\n\nReturn ONLY the improved <article class=\"journal-entry\">...</article> HTML snippet."
    )
    reviewed_article = strip_fences(edit_res.text)

    # 3. Designer + Business + Marketing update index.html safely
    site_update_res = client.models.generate_content(
        model=MODEL,
        contents=(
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
    )
    updated_html = strip_fences(site_update_res.text)
    if "<!DOCTYPE html>" in updated_html and "</html>" in updated_html:
        write_file("index.html", updated_html)

    # 4. Generate Marketing & Business companion queues
    ops_res = client.models.generate_content(
        model=MODEL,
        contents=(
            f"{marketing_prompt}\n\n{business_prompt}\n\n"
            f"Based on this newly published article:\n{reviewed_article}\n\n"
            f"Write a concise Markdown report with two sections: '## Social & Newsletter Queue' and '## Business & Product Next Step'."
        )
    )
    with open("AGENT_GROWTH_LOG.md", "a", encoding="utf-8") as log:
        log.write("\n\n---\n\n" + strip_fences(ops_res.text))

if __name__ == "__main__":
    main()
