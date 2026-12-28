import json
import os
from datetime import datetime
from playwright.sync_api import sync_playwright
import docx

GROUP_NAME = "1 МНЭО 01-26"
SCHEDULE_URL = "https://mail.ru"
CHANGES_URL = "https://mail.ru"



def download_latest_docx(page, folder_url, save_name):
    page.goto(folder_url, wait_until="networkidle")
    page.wait_for_timeout(4000) # Ждём полной прогрузки интерфейса Облака
    
    # Ищем все элементы файлов .docx на странице
    files = page.locator("text=.docx").all()
    if not files:
        return None
    
    # Кликаем по последнему файлу в списке
    files[-1].click()
    page.wait_for_timeout(2500)
    
    # Нажимаем кнопку "Скачать" в открывшемся предпросмотре
    with page.expect_download() as download_info:
        page.locator("text=Скачать").first.click()
    download = download_info.value
    download.save_as(save_name)
    return save_name

def parse_docx_for_group(file_path, group):
    if not file_path or not os.path.exists(file_path):
        return ["Файл не найден"]
    
    doc = docx.Document(file_path)
    results = []
    
    # Ищем упоминание группы в таблицах документа
    for table in doc.tables:
        for row in table.rows:
            row_text = [cell.text.strip().replace('\n', ' ') for cell in row.cells]
            full_line = " | ".join(filter(None, row_text))
            if group.lower() in full_line.lower():
                results.append(full_line)
                
    return results if results else ["Записей для группы не найдено"]

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()
        
        sched_file = download_latest_docx(page, SCHEDULE_URL, "schedule.docx")
        changes_file = download_latest_docx(page, CHANGES_URL, "changes.docx")
        browser.close()

    output = {
        "updated": datetime.now().strftime("%d.%m %H:%M"),
        "group": GROUP_NAME,
        "schedule": parse_docx_for_group(sched_file, GROUP_NAME),
        "changes": parse_docx_for_group(changes_file, GROUP_NAME)
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
