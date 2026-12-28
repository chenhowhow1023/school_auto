#!/usr/bin/env python3
"""台北市國小社團自動報名腳本 (Wayland / Linux 專用)"""

from datetime import datetime
import os
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By


def load_env(env_path):
  """Load KEY=VALUE pairs from a .env file next to this script."""
  if not env_path.exists():
    return
  for raw_line in env_path.read_text(encoding="utf-8").splitlines():
    line = raw_line.strip()
    if not line or line.startswith("#") or "=" not in line:
      continue
    key, value = line.split("=", 1)
    key = key.strip()
    value = value.strip().strip('"').strip("'")
    if key and key not in os.environ:
      os.environ[key] = value


load_env(Path(__file__).resolve().parent / ".env")


def get_env(name, default=None, required=False):
  value = os.environ.get(name, default)
  if required and (value is None or value == ""):
    raise SystemExit(f"缺少必要設定：{name}，請在 script.py 同目錄的 .env 中設定。")
  return value


# ===== 1. 報名個人資訊與課程設定 =====
STUDENT_ID = get_env("STUDENT_ID", required=True)  # 登入帳號
PASSWORD = get_env("PASSWORD", required=True)  # 登入密碼

# 依優先順序填入目標課程關鍵字（支援模糊匹配，如 "桌球D班" 亦可匹配 "02.桌球D班"）
TARGET_COURSES = [
    course.strip()
    for course in get_env("TARGET_COURSES", "優先1,優先2,優先3,優先4").split(",")
    if course.strip()
]

# ===== 2. 設定搶課啟動時間與重試間隔 =====
TARGET_HOUR = int(get_env("TARGET_HOUR", "12"))
TARGET_MINUTE = int(get_env("TARGET_MINUTE", "0"))
TARGET_SECOND = int(get_env("TARGET_SECOND", "0"))
RETRY_INTERVAL = float(get_env("RETRY_INTERVAL", "1"))  # 每輪重試之間隔秒數

# ===== 3. 設定 Chrome 瀏覽器 (針對 GNOME Wayland / Headless 最佳化) =====
chrome_options = Options()
# ===== Wayland / Linux 專用無頭模式參數 =====
chrome_options.add_argument("--headless=new")
chrome_options.add_argument("--ozone-platform=headless")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--window-size=1920,1080")
chrome_options.add_argument(
    "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML,"
    " like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

driver = webdriver.Chrome(options=chrome_options)


def ensure_frame_context():
  """確保切換到正確的 Frame 框架環境."""
  if len(driver.window_handles) > 1:
    driver.switch_to.window(driver.window_handles[-1])

  frames = driver.find_elements(By.TAG_NAME, "frame") + driver.find_elements(
      By.TAG_NAME, "iframe"
  )
  if len(frames) > 0:
    try:
      driver.switch_to.frame("mainFrame")
    except Exception:
      driver.switch_to.frame(0)


def check_and_handle_warning():
  """處理資格不符或已報名的警告頁面 (input#back)."""
  if "join_class_judge_warning.asp" in driver.current_url:
    print("偵測到警告頁面！點擊 input#back 返回...")
    for _ in range(5):
      try:
        back_btns = driver.find_elements(By.CSS_SELECTOR, "input#back")
        if back_btns:
          driver.execute_script("arguments[0].click();", back_btns[0])
          time.sleep(1)
          ensure_frame_context()
          return True
      except Exception:
        pass
      time.sleep(0.5)
  return False


def try_enroll(course_keyword, base_url, tabs):
  """掃描所有分頁並嘗試報名單一課程，成功則回傳 True。"""
  print(f"\n[掃描中] 正在尋找目標課程：【{course_keyword}】...")
  for tab in tabs:
    driver.get(f"{base_url}{tab}")
    ensure_frame_context()

    # 智慧定位：尋找包含該課程名稱、且可點擊的「報名」按鈕
    smart_xpath = (
        "//tr[td//a[contains(text(),"
        f" '{course_keyword}')]]//input[@value='報名' and not(@disabled)]"
    )
    buttons = driver.find_elements(By.XPATH, smart_xpath)

    if buttons:
      print(f"在 {tab} 找到『{course_keyword}』！立即點擊報名！")
      driver.execute_script("arguments[0].click();", buttons[0])

      try:
        time.sleep(0.5)
        alert = driver.switch_to.alert
        print(f"提示訊息：{alert.text}")
        alert.accept()
      except Exception:
        pass

      # 檢查是否彈出資格不符/重複報名警告
      if check_and_handle_warning():
        print(f"『{course_keyword}』無法報名（可能額滿、時間衝突或已報名），稍後重試。")
        return False

      print(f"🎉 『{course_keyword}』報名成功！")
      return True

  print(f"『{course_keyword}』目前找不到可報名按鈕，稍後重試。")
  return False


try:
  # =========================================================
  # 階段 1：預備（進行登入，靜止不點擊任何報名按鈕）
  # =========================================================
  print("[預備] 正在前往登入頁面...")
  driver.get("https://register.shps.tp.edu.tw/login_stu.asp")

  username_input = None
  password_input = None
  for _ in range(15):
    try:
      u_el = driver.find_elements(
          By.XPATH, "//span[contains(text(),'帳號')]/following::input[1]"
      )
      p_el = driver.find_elements(
          By.XPATH, "//span[contains(text(),'密碼')]/following::input[1]"
      )
      if u_el and p_el:
        username_input = u_el[0]
        password_input = p_el[0]
        break
    except Exception:
      pass
    time.sleep(1)

  if username_input and password_input:
    username_input.clear()
    username_input.send_keys(STUDENT_ID)
    password_input.clear()
    password_input.send_keys(PASSWORD)
    print("帳號密碼已填寫完成。")

  # 點擊登入按鈕
  for _ in range(10):
    try:
      btn = driver.find_elements(By.CSS_SELECTOR, "input#kt_login1")
      if btn:
        driver.execute_script("arguments[0].click();", btn[0])
        print("已成功點擊登入！")
        break
    except Exception:
      pass
    time.sleep(1)

  time.sleep(1)
  try:
    alert = driver.switch_to.alert
    alert.accept()
  except Exception:
    pass

  print(
      f">> 登入準備完畢，進入倒數等待階段 (目標時間 {TARGET_HOUR:02d}:{TARGET_MINUTE:02d}:{TARGET_SECOND:02d})..."
  )

  # =========================================================
  # 階段 2：精確倒數計時，等待至目標時間
  # =========================================================
  while True:
    now = datetime.now()
    if (
        now.hour > TARGET_HOUR
        or (now.hour == TARGET_HOUR and now.minute > TARGET_MINUTE)
        or (
            now.hour == TARGET_HOUR
            and now.minute == TARGET_MINUTE
            and now.second >= TARGET_SECOND
        )
    ):
      print(
          f"\n[時間到達 {now.strftime('%H:%M:%S')}] 開放時間已到，立即開始搶課！"
      )
      break

    print(
        f"當前時間: {now.strftime('%H:%M:%S')} - 靜止等待中...",
        end="\r",
    )
    time.sleep(0.1)  # 0.1 秒高頻輪詢

  # =========================================================
  # 階段 3：時間到達，執行掃描與報名 (#tab1 ~ #tab6)
  # =========================================================
  base_url = "https://register.shps.tp.edu.tw/class_list_3.asp"
  tabs = [f"#tab{i}" for i in range(1, 7)]

  success_courses = []  # 記錄所有成功報名的課程
  remaining = list(TARGET_COURSES)  # 尚未搶到的課程
  round_no = 0

  # 反覆掃描，直到所有目標課程都報名成功為止
  while remaining:
    round_no += 1
    print(f"\n[第 {round_no} 輪] 待搶課程：{', '.join(remaining)}")

    for course_keyword in list(remaining):
      try:
        enrolled = try_enroll(course_keyword, base_url, tabs)
      except Exception as exc:
        print(f"『{course_keyword}』掃描發生錯誤：{exc}，稍後重試。")
        enrolled = False

      if enrolled:
        success_courses.append(course_keyword)
        remaining.remove(course_keyword)
        print(f"✅ 已完成，尚餘 {len(remaining)} 門待搶。")

    if remaining:
      print(f"尚有 {len(remaining)} 門未搶到，{RETRY_INTERVAL} 秒後再試...")
      time.sleep(RETRY_INTERVAL)

  # 最終結果輸出
  print("\n" + "=" * 40)
  if success_courses:
    print(f"【搶課完成】成功報名的課程：{', '.join(success_courses)}")
  else:
    print("【搶課完成】未成功報名任何新課程。")
  print("=" * 40)

finally:
  driver.quit()
