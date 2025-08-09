from fastapi import FastAPI, Request
from notion_client import Client
import os

NOTION_TOKEN = os.getenv("NOTION_TOKEN")
DATABASE_ID = os.getenv("DATABASE_ID")

notion = Client(auth=NOTION_TOKEN)
app = FastAPI()

def sync_progress_and_pages():
    results = notion.databases.query(database_id=DATABASE_ID)["results"]

    for page in results:
        props = page["properties"]
        title = props["项目名称"]["title"][0]["text"]["content"] if props["项目名称"]["title"] else "未命名"

        total_pages = props["总页数"]["number"] or 0
        done_pages = props["已完成页数"]["number"] or 0
        progress_ratio = props["进度"]["number"] or 0

        if total_pages > 0:
            if round(done_pages / total_pages, 2) != round(progress_ratio, 2):
                progress_ratio = round(done_pages / total_pages, 2)
        else:
            if progress_ratio > 0:
                total_pages = 100
                done_pages = int(progress_ratio * total_pages)

        calc_done_pages = int(progress_ratio * total_pages)
        if calc_done_pages != done_pages:
            done_pages = calc_done_pages

        new_status = props["状态"]["select"]["name"]
        if progress_ratio >= 1:
            new_status = "已截稿"

        notion.pages.update(
            page_id=page["id"],
            properties={
                "已完成页数": {"number": done_pages},
                "进度": {"number": progress_ratio},
                "状态": {"select": {"name": new_status}}
            }
        )

        print(f"同步：{title} → {done_pages}/{total_pages}页 ({progress_ratio*100:.0f}%) | 状态: {new_status}")


@app.post("/notion-webhook")
async def notion_webhook(request: Request):
    data = await request.json()
    print("收到 Webhook 数据：", data)
    sync_progress_and_pages()
    return {"status": "ok"}
