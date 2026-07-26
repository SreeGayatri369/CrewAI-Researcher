import os
import re
import html
import subprocess
from pathlib import Path

import gradio as gr


PROJECT_DIR = Path("/content/researcher")
REPORT_PATH = PROJECT_DIR / "report.md"


def clean_markdown(text: str) -> str:
    if not text:
        return "No output generated yet."

    text = html.unescape(text)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)

    def replace_link(match):
        url = match.group(1).strip()
        label = re.sub(r"<[^>]+>", "", match.group(2)).strip()
        if not label:
            label = url
        return f"{url}"

    text = re.sub(
        r'<a\s+href="([^"]+)"[^>]*>(.*?)</a>',
        replace_link,
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )

    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{4,}", "\n\n\n", text)

    return text.strip()


def read_report():
    if REPORT_PATH.exists():
        raw = REPORT_PATH.read_text(encoding="utf-8", errors="ignore")
        return clean_markdown(raw)

    return "### Running...\n\nThe final answer will appear here after the crew finishes."


def clean_raw_log(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def status_html(label: str, state: str = "idle") -> str:
    return f"""
    <div class="status-card {state}">
      <span class="status-dot"></span>
      <div>
        <div class="status-title">{label}</div>
        <div class="status-subtitle">CrewAI Research Console</div>
      </div>
    </div>
    """


def run_crew(topic):
    if not topic or not topic.strip():
        topic = "Most popular AI Agent frameworks as of now"

    topic = topic.strip()

    if REPORT_PATH.exists():
        REPORT_PATH.unlink()

    env = os.environ.copy()
    env["TOPIC"] = topic
    env["PYTHONUNBUFFERED"] = "1"
    env["FORCE_COLOR"] = "0"
    env["NO_COLOR"] = "1"
    env["COLUMNS"] = "240"

    output = "Running CrewAI...\n\n"

    yield (
        status_html("Running crew. Please wait...", "running"),
        "### Running...\n\nYour response is being generated.",
        clean_raw_log(output),
    )

    process = subprocess.Popen(
        ["bash", "-lc", "COLUMNS=240 crewai run"],
        cwd=str(PROJECT_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    for line in iter(process.stdout.readline, ""):
        output += line

        yield (
            status_html("Running crew. Please wait...", "running"),
            read_report(),
            clean_raw_log(output),
        )

    process.wait()

    final_report = read_report()

    if process.returncode == 0:
        final_status = status_html("Completed successfully", "success")
    else:
        final_status = status_html("Completed with warnings. Check developer log if needed.", "warning")

    if final_report.startswith("### Running"):
        final_report = (
            "### No final output was generated\n\n"
            "Please check the developer log below for details."
        )

    yield (
        final_status,
        final_report,
        clean_raw_log(output),
    )


custom_css = """
:root {
  --page-bg: #f4f6f8;
  --card-bg: #ffffff;
  --text-main: #172033;
  --text-muted: #667085;
  --border: #dde3ea;
  --primary: #1f4e79;
  --primary-dark: #173b5c;
  --primary-soft: #eaf2f8;
  --success: #087443;
  --warning: #b54708;
  --shadow: 0 14px 36px rgba(16, 24, 40, 0.08);
}

body {
  background: var(--page-bg) !important;
}

.gradio-container {
  max-width: 1080px !important;
  margin: auto !important;
  background: var(--page-bg) !important;
  color: var(--text-main) !important;
  font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
}

.app-header {
  margin-top: 28px;
  margin-bottom: 22px;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 22px;
  padding: 30px 34px;
  box-shadow: var(--shadow);
}

.app-eyebrow {
  color: var(--primary);
  background: var(--primary-soft);
  display: inline-block;
  padding: 7px 12px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  margin-bottom: 14px;
}

.app-title {
  margin: 0;
  font-size: 36px;
  line-height: 1.15;
  font-weight: 850;
  color: #101828;
}

.app-subtitle {
  margin-top: 12px;
  max-width: 760px;
  color: var(--text-muted);
  font-size: 16px;
  line-height: 1.6;
}

.input-card {
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 20px;
  padding: 20px;
  box-shadow: var(--shadow);
  margin-bottom: 20px;
}

.input-label {
  font-size: 14px;
  color: #344054;
  font-weight: 800;
  margin-bottom: 8px;
}

textarea {
  background: #ffffff !important;
  color: var(--text-main) !important;
  border: 1px solid #cfd7e2 !important;
  border-radius: 14px !important;
  padding: 14px !important;
  font-size: 16px !important;
  line-height: 1.55 !important;
}

textarea:focus {
  border-color: var(--primary) !important;
  box-shadow: 0 0 0 4px rgba(31, 78, 121, 0.10) !important;
}

button.primary {
  background: var(--primary) !important;
  color: #ffffff !important;
  border: none !important;
  border-radius: 14px !important;
  min-height: 50px !important;
  font-size: 16px !important;
  font-weight: 800 !important;
  box-shadow: 0 12px 24px rgba(31, 78, 121, 0.20) !important;
}

button.primary:hover {
  background: var(--primary-dark) !important;
}

.status-card {
  display: flex;
  align-items: center;
  gap: 12px;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 14px 16px;
  box-shadow: var(--shadow);
  margin-bottom: 18px;
}

.status-dot {
  width: 12px;
  height: 12px;
  border-radius: 999px;
  background: var(--text-muted);
  flex-shrink: 0;
}

.status-card.running .status-dot {
  background: var(--primary);
  box-shadow: 0 0 0 5px rgba(31, 78, 121, 0.12);
}

.status-card.success .status-dot {
  background: var(--success);
  box-shadow: 0 0 0 5px rgba(8, 116, 67, 0.12);
}

.status-card.warning .status-dot {
  background: var(--warning);
  box-shadow: 0 0 0 5px rgba(181, 71, 8, 0.12);
}

.status-title {
  font-size: 15px;
  font-weight: 800;
  color: #101828;
}

.status-subtitle {
  font-size: 13px;
  color: var(--text-muted);
  margin-top: 2px;
}

.section-title {
  font-size: 20px;
  font-weight: 850;
  color: #101828;
  margin: 26px 0 12px 0;
}

.output-card {
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 22px;
  box-shadow: var(--shadow);
  padding: 34px 42px;
  min-height: 620px;
  max-height: 820px;
  overflow-y: auto;
}

.output-card h1 {
  color: #101828 !important;
  font-size: 34px !important;
  line-height: 1.18 !important;
  margin-top: 0 !important;
  margin-bottom: 18px !important;
}

.output-card h2 {
  color: var(--primary-dark) !important;
  font-size: 25px !important;
  margin-top: 34px !important;
  padding-bottom: 9px;
  border-bottom: 1px solid var(--border);
}

.output-card h3 {
  color: #26364a !important;
  font-size: 20px !important;
  margin-top: 26px !important;
}

.output-card p,
.output-card li {
  color: #26364a !important;
  font-size: 16px !important;
  line-height: 1.75 !important;
}

.output-card a {
  color: var(--primary) !important;
  font-weight: 700;
}

.output-card table {
  display: block;
  width: 100%;
  overflow-x: auto;
  border-collapse: collapse;
  margin: 18px 0;
  font-size: 14px;
}

.output-card th {
  background: #f2f5f8;
  color: #101828;
  font-weight: 850;
}

.output-card th,
.output-card td {
  border: 1px solid #d5dde7;
  padding: 10px 12px;
  vertical-align: top;
}

.output-card code {
  background: #f2f5f8;
  border: 1px solid #e1e7ef;
  padding: 2px 6px;
  border-radius: 6px;
}

.raw-log textarea {
  background: #101828 !important;
  color: #e5e7eb !important;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace !important;
  font-size: 12px !important;
  border-radius: 14px !important;
}

.footer {
  text-align: center;
  color: var(--text-muted);
  font-size: 13px;
  margin: 28px 0 34px 0;
}

@media (max-width: 768px) {
  .app-title {
    font-size: 28px;
  }

  .app-header {
    padding: 24px;
  }

  .output-card {
    padding: 24px;
  }
}
"""


with gr.Blocks(css=custom_css, title="CrewAI Research Console") as demo:
    gr.HTML(
        """
        <div class="app-header">
          <div class="app-eyebrow">CrewAI Agent Runner</div>
          <h1 class="app-title">Research Console</h1>
          <div class="app-subtitle">
            Enter a prompt and run the CrewAI workflow. The final response is shown in a clean document view.
          </div>
        </div>
        """
    )

    with gr.Group(elem_classes="input-card"):
        gr.HTML("<div class='input-label'>Prompt</div>")
        topic = gr.Textbox(
            show_label=False,
            value="Most popular AI Agent frameworks as of now",
            lines=3,
            placeholder="Example: 10 days roadmap for getting placed in Amazon"
        )
        run_button = gr.Button("Run Crew", variant="primary")

    status = gr.HTML(
        value=status_html("Ready to run", "idle")
    )

    gr.HTML("<div class='section-title'>Output</div>")

    with gr.Group(elem_classes="output-card"):
        report_output = gr.Markdown(
            value="### Output will appear here after the crew runs."
        )

    with gr.Accordion("Developer log", open=False):
        raw_log = gr.Textbox(
            value="Developer log will appear here.",
            lines=16,
            show_label=False,
            elem_classes="raw-log"
        )

    gr.HTML("<div class='footer'>Powered by CrewAI</div>")

    run_button.click(
        fn=run_crew,
        inputs=[topic],
        outputs=[status, report_output, raw_log]
    )


if __name__ == "__main__":
    demo.queue()
    demo.launch(share=True, debug=True)
