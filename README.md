# school_auto
自動搶社團
## 安裝與執行說明
Only Debian based distros will work
### 1. 初次安裝環境
在終端機切換至專案目錄，並執行安裝腳本（會自動在同目錄下建立 `./venv` 並安裝依賴）：

```bash
git clone https://github.com/chenhowhow1023/school_auto.git
cd school_auto
chmod +x install.sh run.sh
./install.sh
```
## 腳本設定

在執行前，請先在 `script.py` 同目錄建立 `.env`（可從範本複製）並填入個人資訊與報名目標：

```bash
cp .env.example .env
```

`.env` 範例：

```env
STUDENT_ID=YOUR_STUDENT_ID
PASSWORD=YOUR_PASSWORD

# 依優先順序填入目標課程關鍵字，使用逗號分隔（支援模糊匹配，如 "桌球D班" 亦可匹配 "02.桌球D班"）
TARGET_COURSES=優先1,優先2,優先3,優先4

# 搶課啟動時間（24 小時制）
TARGET_HOUR=12
TARGET_MINUTE=0
TARGET_SECOND=0

# 每輪重試之間的間隔秒數（會一直重複直到全部課程報名成功）
RETRY_INTERVAL=1
```

到達啟動時間後，腳本會反覆掃描所有分頁，重複搶課直到 `TARGET_COURSES` 中的每一門課都報名成功為止。

`.env` 含有個人帳密，已由 `.gitignore` 排除，請勿提交。

## 執行

```bash
./run.sh
```
Scripted by Gemini Tested by Me
