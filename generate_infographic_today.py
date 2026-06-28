import os
import json

from nexisgrow_config import brand_footer_html

DEFAULT_INFOGRAPHIC = {
    "title_main": "Average Fresher Salaries",
    "title_span": "by Role (LPA)",
    "subtitle": "Realistic entry-level salary ranges for popular career paths in India.",
    "badge": "📊 SALARY DECODE",
    "date_label": "2026 Salary Report",
    "takeaway_num": "₹6 LPA",
    "takeaway_text": "is typical for skilled Data Analysts vs ₹3.5 LPA for generic entry-level roles.",
    "source": "Source: NexisGrow Career Insights | nexisgrow.com",
    "bars": [
        {"label": "Data Analyst", "value": "100%", "color": "#E30613"},
        {"label": "Software Development", "value": "83%", "color": "#2C2C2C"},
        {"label": "Digital Marketing", "value": "66%", "color": "#666666"},
        {"label": "Sales / BDE", "value": "58%", "color": "#5A5A5A"},
        {"label": "Customer Support", "value": "50%", "color": "#8A8A8A"},
    ],
}


def main():
    json_path = "./infographic_data.json"
    template_path = "./linkedin-infographic-template.html"
    output_path = "./linkedin-infographic.html"

    if not os.path.exists(json_path):
        print(f"Warning: {json_path} not found. Using NexisGrow default salary template.")
        data = DEFAULT_INFOGRAPHIC
    else:
        with open(json_path) as f:
            data = json.load(f)

    if not os.path.exists(template_path):
        print(f"Error: {template_path} not found.")
        return

    # Build the bar rows HTML
    bar_rows_html = []
    for bar in data.get("bars", []):
        row = f"""    <div class="bar-row">
      <div class="bar-info">
        <span class="bar-label">{bar.get('label')}</span>
        <span class="bar-value">{bar.get('value')}</span>
      </div>
      <div class="bar-track">
        <div class="bar-fill" style="width: {bar.get('value')}; background-color: {bar.get('color', '#5E6AD2')};"></div>
      </div>
    </div>"""
        bar_rows_html.append(row)
        
    bar_rows_combined = "\n".join(bar_rows_html)

    with open(template_path) as f:
        template = f.read()

    # Perform replacements
    html_content = template
    html_content = html_content.replace("{{BADGE}}", data.get("badge", "📊 Insights"))
    html_content = html_content.replace("{{DATE_LABEL}}", data.get("date_label", ""))
    html_content = html_content.replace("{{TITLE_MAIN}}", data.get("title_main", ""))
    html_content = html_content.replace("{{TITLE_SPAN}}", data.get("title_span", ""))
    html_content = html_content.replace("{{SUBTITLE}}", data.get("subtitle", ""))
    html_content = html_content.replace("{{BAR_ROWS}}", bar_rows_combined)
    html_content = html_content.replace("{{TAKEAWAY_NUM}}", data.get("takeaway_num", ""))
    html_content = html_content.replace("{{TAKEAWAY_TEXT}}", data.get("takeaway_text", ""))
    html_content = html_content.replace("{{SOURCE}}", data.get("source", ""))
    html_content = html_content.replace("{{BRAND_FOOTER}}", brand_footer_html(for_infographic=True))

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"Infographic HTML generated successfully at {output_path}")

if __name__ == "__main__":
    main()
