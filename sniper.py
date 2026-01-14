import tkinter as tk
from tkinter import ttk, messagebox
import threading
import webbrowser
import time
import re
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

# ==========================================
# 1. 크롤링 엔진 (번개장터 전용)
# ==========================================
class MarketSniper:
    def __init__(self):
        self.chrome_options = Options()
        self.chrome_options.add_argument("window-size=1000,800")
        self.chrome_options.add_argument("--disable-gpu")
        self.chrome_options.add_argument("--no-sandbox")
        self.chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        self.chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        
        self.service = Service(ChromeDriverManager().install())

    def fetch_bunjang(self, keyword, min_price, max_price, regions):
        url = f"https://m.bunjang.co.kr/search/products?q={keyword}"
        items = []
        driver = None
        try:
            driver = webdriver.Chrome(service=self.service, options=self.chrome_options)
            driver.get(url)
            time.sleep(3) # 로딩 대기
            
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            links = soup.select('a[href*="/products/"]')

            for a in links:
                try:
                    href = a['href']
                    link = f"https://m.bunjang.co.kr{href}"
                    texts = list(a.stripped_strings)
                    
                    if len(texts) >= 1:
                        title = texts[0]
                        if "광고" in texts or "AD" in texts: continue
                        
                        price = 0
                        region = "전국" # 기본값
                        
                        full_text = " ".join(texts)
                        price = self._parse_price(full_text)
                        
                        # 지역명 추출
                        for t in texts:
                             if any(x in t for x in ['시', '구', '동']) and self._parse_num(t)==0: 
                                 region = t
                        
                        # --- [최종 필터링 로직] ---
                        # 1. 가격 필터
                        if min_price > 0 and price < min_price: continue
                        if max_price > 0 and price > max_price: continue
                        
                        # 2. 지역 필터 (전국 포함 모드)
                        if regions:
                            is_region_match = False
                            # [핵심] 지역이 '전국'으로 되어있으면 무조건 통과! (놓치지 않기 위해)
                            if "전국" in region:
                                is_region_match = True
                            else:
                                for r_keyword in regions:
                                    if r_keyword in region or r_keyword in title:
                                        is_region_match = True
                                        break
                            
                            if not is_region_match: continue

                        items.append({'site': '번개', 'title': title, 'price': price, 'region': region, 'link': link})
                except: continue
        except Exception as e:
            print(f"[에러] {e}")
        finally:
            if driver: driver.quit()
            
        # 중복 제거
        return list({v['link']: v for v in items}.values())

    def _parse_num(self, s):
        if not s: return 0
        return int(re.sub(r'[^0-9]', '', s))

    def _parse_price(self, text):
        try:
            match = re.search(r'([0-9,]+)\s*원', text)
            if match: return self._parse_num(match.group(1))
            nums = re.findall(r'[0-9,]+', text)
            for n in nums:
                val = self._parse_num(n)
                if 1000 <= val < 100000000: return val
        except: pass
        return 0

# ==========================================
# 2. GUI (최종 디자인)
# ==========================================
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Wake 중고 통합 대시보드 V28 (Final)")
        self.root.geometry("950x650")
        self.root.configure(bg="#f0f2f5")
        
        self.sniper = MarketSniper()
        
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", rowheight=30, font=("맑은 고딕", 10))
        style.configure("Treeview.Heading", font=("맑은 고딕", 11, "bold"), background="#4a90e2", foreground="white")
        
        # 입력 패널
        frame_input = tk.Frame(root, bg="white", bd=1, relief="solid")
        frame_input.pack(pady=15, padx=20, fill='x', ipady=5)
        
        tk.Label(frame_input, text="검색어", bg="white", font=("bold", 10)).grid(row=0, column=0, padx=10, pady=10)
        self.entry_keyword = tk.Entry(frame_input, width=25, bg="#f9f9f9", relief="solid", bd=1)
        self.entry_keyword.grid(row=0, column=1, padx=5)
        
        tk.Label(frame_input, text="최소가격", bg="white").grid(row=0, column=2, padx=5)
        self.entry_min = tk.Entry(frame_input, width=10, justify="right")
        self.entry_min.insert(0, "0")
        self.entry_min.grid(row=0, column=3)
        
        tk.Label(frame_input, text="~ 최대가격", bg="white").grid(row=0, column=4, padx=5)
        self.entry_max = tk.Entry(frame_input, width=10, justify="right")
        self.entry_max.insert(0, "1000000")
        self.entry_max.grid(row=0, column=5)
        
        tk.Label(frame_input, text="지역(선택)", bg="white").grid(row=0, column=6, padx=5)
        self.entry_region = tk.Entry(frame_input, width=15)
        self.entry_region.grid(row=0, column=7)
        tk.Label(frame_input, text="(예: 강남)", bg="white", fg="gray", font=("", 8)).grid(row=0, column=8)

        # 번개장터 버튼
        frame_action = tk.Frame(root, bg="#f0f2f5")
        frame_action.pack(pady=5, fill='x', padx=20)
        
        self.btn_search = tk.Button(frame_action, text="⚡ 번개장터 스캔 (전국포함)", command=self.start_scan, 
                                    bg="#D81159", fg="white", font=("맑은 고딕", 12, "bold"), relief="flat", padx=20, pady=5)
        self.btn_search.pack(side='left')
        
        self.lbl_status = tk.Label(frame_action, text="대기 중...", bg="#f0f2f5", fg="#555")
        self.lbl_status.pack(side='left', padx=15)

        # 바로가기 버튼
        frame_links = tk.Frame(root, bg="#f0f2f5")
        frame_links.pack(pady=5, fill='x', padx=20)
        
        tk.Label(frame_links, text="다른 사이트 바로가기:", bg="#f0f2f5", font=("bold", 10)).pack(side='left')
        
        btn_dang = tk.Button(frame_links, text="🥕 당근마켓 검색", command=lambda: self.open_link("dang"), bg="#FF8A3D", fg="white", font=("bold", 10))
        btn_dang.pack(side='left', padx=10)
        
        btn_joong = tk.Button(frame_links, text="🟩 중고나라 검색", command=lambda: self.open_link("joong"), bg="#00C73C", fg="white", font=("bold", 10))
        btn_joong.pack(side='left', padx=5)

        # 리스트
        frame_list = tk.Frame(root)
        frame_list.pack(fill='both', expand=True, padx=20, pady=10)
        
        columns = ("site", "title", "price", "region")
        self.tree = ttk.Treeview(frame_list, columns=columns, show="headings")
        self.tree.heading("site", text="사이트")
        self.tree.heading("title", text="상품명")
        self.tree.heading("price", text="가격")
        self.tree.heading("region", text="지역")
        
        self.tree.column("site", width=60, anchor="center")
        self.tree.column("title", width=500)
        self.tree.column("price", width=120, anchor="e") 
        self.tree.column("region", width=150, anchor="center")
        
        scrollbar = ttk.Scrollbar(frame_list, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill='both', expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.tree.bind("<Double-1>", self.on_double_click)
        self.current_items = []

    def open_link(self, site):
        keyword = self.entry_keyword.get()
        if not keyword:
            messagebox.showwarning("알림", "검색어를 먼저 입력해주세요.")
            return
        
        if site == "dang":
            url = f"https://www.daangn.com/search/{keyword}"
        else:
            url = f"https://web.joongna.com/search?keyword={keyword}"
        webbrowser.open(url)

    def start_scan(self):
        keyword = self.entry_keyword.get()
        if not keyword:
            messagebox.showwarning("경고", "검색어를 입력하세요!")
            return
        
        self.btn_search.config(text="수집 중... (화면 뜨면 대기)", state="disabled", bg="gray")
        self.lbl_status.config(text="데이터 수집 중입니다...")
        
        t = threading.Thread(target=self.run_logic)
        t.start()
        
    def run_logic(self):
        try:
            min_p = int(self.entry_min.get())
            max_p = int(self.entry_max.get())
            region_text = self.entry_region.get().strip()
            regions = [r.strip() for r in region_text.split(',')] if region_text else []
            
            results = self.sniper.fetch_bunjang(self.entry_keyword.get(), min_p, max_p, regions)
            
            self.current_items = results
            self.root.after(0, lambda: self.update_list(results))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("에러", str(e)))
        finally:
            self.root.after(0, lambda: self.btn_search.config(text="⚡ 번개장터 스캔 (전국포함)", state="normal", bg="#D81159"))

    def update_list(self, items):
        for i in self.tree.get_children():
            self.tree.delete(i)
            
        if items:
            self.lbl_status.config(text=f"검색 완료! 총 {len(items)}개의 매물을 찾았습니다.")
            for idx, item in enumerate(items):
                display_price = f"{item['price']:,}원" if item['price'] > 0 else "가격확인"
                self.tree.insert("", "end", iid=idx, values=(item['site'], item['title'], display_price, item['region']))
        else:
            self.lbl_status.config(text="검색 결과가 없습니다.")
            messagebox.showinfo("결과", "조건에 맞는 매물을 찾지 못했습니다.")

    def on_double_click(self, event):
        if not self.tree.selection(): return
        item_id = self.tree.selection()[0]
        link = self.current_items[int(item_id)]['link']
        webbrowser.open(link)

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()