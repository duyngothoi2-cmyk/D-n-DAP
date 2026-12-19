import asyncio
import httpx
from bs4 import BeautifulSoup
import pandas as pd
import time
import os
import re

# Các danh mục chính tại TP.HCM trên CafeLand
URL_CATEGORIES = [
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban/ban-nha-rieng-tai-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban/ban-can-ho-chung-cu-tai-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban/ban-dat-tho-cu-tai-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban/ban-nha-pho-du-an-tai-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban/ban-biet-thu-tai-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-thu-duc-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-binh-tan-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-binh-thanh-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-go-vap-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-tan-binh-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-quan-7-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-quan-12-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-binh-chanh-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-hoc-mon-tp-ho-chi-minh/",
    "https://nhadat.cafeland.vn/nha-dat-ban-tai-cu-chi-tp-ho-chi-minh/",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
}

semaphore = asyncio.Semaphore(10)

async def fetch_page(client: httpx.AsyncClient, base_url: str, page: int):
    async with semaphore:
        url = f"{base_url}page-{page}/" if page > 1 else base_url
        try:
            response = await client.get(url, headers=HEADERS, timeout=12.0)
            if response.status_code == 200:
                return response.text
        except Exception:
            pass
        return None

def parse_html_page(html_content: str):
    if not html_content:
        return []
    
    soup = BeautifulSoup(html_content, 'html.parser')
    links = soup.find_all('a', href=re.compile(r'-(\d+)\.html$'))
    
    parsed_data = []

    for a_tag in links:
        try:
            tieu_de = a_tag.get_text(strip=True)
            url = a_tag.get('href', '')
            
            if not url or len(tieu_de) < 10:
                continue
            
            if not url.startswith('http'):
                url = "https://nhadat.cafeland.vn" + url

            ma_tin_match = re.search(r'-(\d+)\.html', url)
            ma_tin = ma_tin_match.group(1) if ma_tin_match else url

            parent = a_tag.find_parent(['div', 'li', 'article'])
            parent_text = parent.get_text(" ", strip=True) if parent else tieu_de

            gia_match = re.search(r'(\d+[\.,]?\d*\s*(tỷ|triệu|tr|tỉ))', parent_text, re.IGNORECASE)
            gia = gia_match.group(1) if gia_match else "Thỏa thuận"

            dt_match = re.search(r'(\d+[\.,]?\d*\s*m²|\d+[\.,]?\d*\s*m2)', parent_text, re.IGNORECASE)
            dien_tich = dt_match.group(1) if dt_match else ""

            parsed_data.append({
                'ma_tin': ma_tin,
                'tieu_de': tieu_de,
                'loai_hinh': "Nhà đất bán",
                'gia': gia,
                'dien_tich': dien_tich,
                'so_phong_ngu': "",
                'so_tang': "",
                'huong_nha': "",
                'tinh_thanh': "TP Hồ Chí Minh",
                'quan_huyen': "",
                'phuong_xa': "",
                'tinh_trang_phap_ly': "",
                'ngay_dang': "",
                'ten_moi_gioi_san': "",
                'nguon': "nhadat.cafeland.vn",
                'khu_vuc': "TP.HCM",
                'dia_diem': "",
                'mo_ta': tieu_de,
                'nguoi_dang': "",
                'thoi_gian_dang': "",
                'so_phong': "",
                'url': url
            })
        except Exception:
            continue

    return parsed_data

async def main():
    start_time = time.time()
    TARGET_COUNT = 6000  # Chỉ tiêu đúng 6.000 dòng
    
    print(f"🚀 Bắt đầu cào dữ liệu thô CafeLand...")
    print(f"🎯 Chỉ tiêu: Đủ {TARGET_COUNT} dòng sẽ tự động dừng.\n")

    all_data = []
    
    limits = httpx.Limits(max_connections=20, max_keepalive_connections=10)
    async with httpx.AsyncClient(limits=limits, follow_redirects=True) as client:
        for base_url in URL_CATEGORIES:
            category_name = base_url.split('/')[-2]
            print(f"📌 Đang quét danh mục: [{category_name}]...")
            
            # Quét từng nhóm 5 trang
            for page_batch in range(1, 40, 5):
                tasks = [
                    fetch_page(client, base_url, p) 
                    for p in range(page_batch, page_batch + 5)
                ]
                html_pages = await asyncio.gather(*tasks)

                for html in html_pages:
                    if html:
                        items = parse_html_page(html)
                        all_data.extend(items)

                print(f"   ↳ Tiến độ: {len(all_data)} / {TARGET_COUNT} dòng...")
                
                # Đủ 6000 dòng thì ngắt ngay lập tức
                if len(all_data) >= TARGET_COUNT:
                    break
            
            if len(all_data) >= TARGET_COUNT:
                break
                
            await asyncio.sleep(0.1)

    # Chốt đúng 6000 dòng đầu tiên (nếu cào dư)
    final_data = all_data[:TARGET_COUNT]
    df = pd.DataFrame(final_data)

    # Lưu duy nhất 1 file CSV
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        current_dir = os.getcwd()

    file_path = os.path.join(current_dir, "cafeland_6000_dong.csv")
    df.to_csv(file_path, index=False, encoding="utf-8-sig")

    execution_time = time.time() - start_time

    print(f"\n==========================================")
    print(f"✅ ĐÃ HOÀN THÀNH CÀO ĐỦ DỮ LIỆU!")
    print(f"📊 Tổng số dòng thu được: {len(df)} dòng")
    print(f"⏱️ Tổng thời gian thực thi: {execution_time:.2f} giây")
    print(f"📁 File đã lưu tại: {file_path}")
    print(f"==========================================")

if __name__ == "__main__":
    asyncio.run(main())