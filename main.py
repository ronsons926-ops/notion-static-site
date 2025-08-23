import requests
import json
import html

#示範用網址：https://www.notion.so/TMUX-226c53c8ef4880c083c0c82c8b07e1bc
import os

PAGE_ID = os.getenv("NOTION_PAGE_ID") # 把這行換成你的 Notion Page ID
API_URL = f"https://notion-api.splitbee.io/v1/page/{PAGE_ID}"

def fetch_notion_page(url):
    """向 splitbee/notion-api-worker 發 GET 請求，取得 JSON 資料"""
    resp = requests.get(url)
    resp.raise_for_status()
    return resp.json()


def render_block(block_obj):
    value = block_obj.get("value", block_obj)
    t = value.get("type", "")
    props = value.get("properties", {})
    text = ""
    if "title" in props:
        text = "".join(span[0] for span in props["title"] if span and span[0])

    if t.startswith("heading_"):
        level = t.split("_")[1]
        return f"<h{level}>{html.escape(text)}</h{level}>"
    if t in ("text", "paragraph", "sub_header"):
        return f"<p>{html.escape(text)}</p>"
    if t == "code":
        return f"<pre><code>{html.escape(text)}</code></pre>"
    if t in ("bulleted_list", "bulleted_list_item"):  # 無序清單
        return f"<ul><li>{html.escape(text)}</li></ul>"
    if t in ("numbered_list", "numbered_list_item"):  # 有序清單
        return f"<ol><li>{html.escape(text)}</li></ol>"
    if t == "to_do":
        checked = value.get("checked", False)
        box = "☑️" if checked else "⬜"
        return f"<p>{box} {html.escape(text)}</p>"
    return f"<p>{html.escape(text)}</p>" if text else ""


def render_block_and_children(block_obj, data):
    segments = []
    html_self = render_block(block_obj)
    if html_self:
        segments.append(html_self)
    # 如果有子內容 (children)，依序處理
    children_ids = block_obj.get("value", block_obj).get("content", [])
    for cid in children_ids:
        child_obj = data.get(cid)
        if child_obj:
            child_html = render_block_and_children(child_obj, data)
            if child_html:
                segments.append(child_html)
    return "\n".join(segments)


def main():
    # 1. 取得 JSON
    data = fetch_notion_page(API_URL)

    # 2. 存原始 JSON 方便除錯
    with open("raw_notion.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # 3. 找到 page wrapper block
    page_wrapper = next(
        (item for item in data.values() if item.get("value", {}).get("type") == "page"),
        None
    )
    if not page_wrapper:
        print("❌ 找不到 page block，請確認 PAGE_ID 是否正確且頁面已公開。")
        return

    # 4. 依順序遞迴渲染所有子區塊
    html_segments = []
    for bid in page_wrapper["value"].get("content", []):
        block_obj = data.get(bid)
        if not block_obj:
            continue
        segment = render_block_and_children(block_obj, data)
        if segment:
            html_segments.append(segment)

    # 5. 組成完整 HTML
    body = "\n".join(html_segments)
    page_html = f"""<!DOCTYPE html>
<html lang=\"zh-Hant\">
<head>
  <meta charset=\"utf-8\">
  <title>Notion 教材</title>
</head>
<body>
{body}
</body>
</html>"""

    # 6. 輸出
    with open("output.html", "w", encoding="utf-8") as f:
        f.write(page_html)

    print("✅ 已生成 output.html，請用瀏覽器打開預覽")

if __name__ == "__main__":
    main()
import os

PAGE_ID = os.getenv("NOTION_PAGE_ID")